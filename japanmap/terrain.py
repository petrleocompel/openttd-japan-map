"""Reproducible Japan terrain heightmap renderer from Copernicus DEM GLO-90.

Produces OpenTTD-compatible square ``uint8`` heightmaps (``0`` = water/ocean,
``1..255`` = Japanese land elevation, north up) for any projected bounding box
covering Japan, including Tokyo Bay and the full 47-prefecture Japan frame.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

import numpy as np
import rasterio
from PIL import Image
from pyproj import CRS, Transformer
from rasterio.features import rasterize
from rasterio.io import MemoryFile
from rasterio.transform import from_bounds
from rasterio.vrt import WarpedVRT
from rasterio.warp import Resampling, transform_geom
from rasterio.windows import Window
from scipy.ndimage import binary_dilation

# ---------------------------------------------------------------------------
# Constants & pinned public source endpoints
# ---------------------------------------------------------------------------

COPERNICUS_GLO90_BASE_URL = "https://copernicus-dem-90m.s3.eu-central-1.amazonaws.com"
COPERNICUS_GLO90_TILELIST_URL = f"{COPERNICUS_GLO90_BASE_URL}/tileList.txt"
GEOBOUNDARIES_JPN_ADM0_URL = (
    "https://www.geoboundaries.org/data/snapshots/"
    "64c2d8ecd0fe8481558ab931dbeeb8a5f74353ee79406e3b10576d22fb4e03ed/"
    "gbOpen/JPN/ADM0/geoBoundaries-JPN-ADM0_simplified.geojson"
)

USER_AGENT = "openttd-japan-map"

# Physical elevation scaling: 0 m -> gray 1, 3776 m (Mt. Fuji) -> gray 255.
# With OpenTTD heightmap_height=48 (height = 1 + (gray - 1) * 48 // 255),
# 0..~81 m maps to flat tile height 1 (Kanto, Nobi, Osaka, Sendai, Sapporo plains)
# while mountains rise proportionally up to height 48 at Mt. Fuji.
REF_MAX_ELEV_M = 3776.0

# Minimum area fraction of non-ocean pixels (Copernicus WBM != 1) required for
# a target pixel to become land. 0.5 preserves narrow straits (e.g. Kanmon).
LAND_FRAC_THRESHOLD = 0.5

# Metric safety buffer around the de-facto Japan administrative polygon so that
# 1:10m/simplified vector generalization never clips coastal piers, breakwaters,
# or reclaimed islands (Odaiba, Haneda, Kansai Airport). Kept strictly below the
# ~3.7 km Goyomai Channel gap to Habomai / Russian-administered Kuril Islands.
JAPAN_MASK_BUFFER_M = 1500.0

# Approximate native ground spacing (meters) of Copernicus DEM GLO-90 at mid-Japan.
GLO90_NATIVE_RES_M = 90.0

# Tiled block size for bounded memory usage (e.g. 16K = 8x8 blocks of 2048x2048).
DEFAULT_BLOCK_SIZE = 2048

# Repository data directory containing pinned manifests and checksums.
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DEFAULT_CHECKSUMS_PATH = DATA_DIR / "dem_checksums.json"
DEFAULT_SOURCES_PATH = DATA_DIR / "dem_sources.json"

# Standard target profiles referenced by PLAN.md and tests.
TOKYO_PROFILE: dict[str, Any] = {
    "name": "tokyo_512",
    "size": 512,
    "crs": "EPSG:32654",
    "bounds": (345000.0, 3880000.0, 445000.0, 3980000.0),
}
JAPAN_4K_PROFILE: dict[str, Any] = {
    "name": "jp_4k",
    "size": 4096,
    "crs": "+proj=aeqd +lat_0=34.8 +lon_0=134 +datum=WGS84 +units=m +no_defs",
    "bounds": (-1250000.0, -1250000.0, 1250000.0, 1250000.0),
}


# ---------------------------------------------------------------------------
# Integrity, caching, and download helpers
# ---------------------------------------------------------------------------


def sha256_file(path: Path) -> str:
    """Return the hex SHA-256 digest of ``path``."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def load_checksums(path: Path = DEFAULT_CHECKSUMS_PATH) -> dict[str, dict[str, Any]]:
    """Load pinned file checksums (relative cache path -> {sha256, bytes})."""
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return dict(data.get("files", {}))


def _download_atomic(url: str, dst: Path, retries: int = 5, timeout: int = 60) -> None:
    """Download ``url`` atomically into ``dst`` with exponential backoff retries."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    last_err: Exception | None = None
    for attempt in range(retries):
        tmp = dst.with_name(f".{dst.name}.tmp.{os.getpid()}.{attempt}")
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as resp, tmp.open("wb") as out:
                while chunk := resp.read(1 << 18):
                    out.write(chunk)
            tmp.replace(dst)
            return
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            if tmp.exists():
                tmp.unlink(missing_ok=True)
            if attempt + 1 < retries:
                time.sleep(0.5 * (2**attempt))
    raise RuntimeError(f"Failed to download {url} after {retries} attempts: {last_err}") from last_err


def ensure_cached_file(
    url: str,
    cache: Path,
    rel_path: str,
    checksums: dict[str, dict[str, Any]],
    verify: bool = True,
) -> Path:
    """Ensure ``cache / rel_path`` exists and matches its pinned SHA-256 (if listed)."""
    dst = cache / rel_path
    expected = checksums.get(rel_path)
    if verify and checksums and expected is None:
        raise ValueError(f"Unpinned input: {rel_path}")

    if dst.exists():
        if not verify or expected is None:
            return dst
        if dst.stat().st_size == expected["bytes"] and sha256_file(dst) == expected["sha256"]:
            return dst
        # Corrupted or stale cache entry: try refreshing from source.
        try:
            _download_atomic(url, dst)
        except Exception as exc:
            raise ValueError(
                f"Checksum mismatch for cached file {dst} (expected {expected['sha256']}) "
                f"and re-download failed: {exc}"
            ) from exc
    else:
        _download_atomic(url, dst)

    if verify and expected is not None:
        actual_size = dst.stat().st_size
        actual_sha = sha256_file(dst)
        if actual_size != expected["bytes"] or actual_sha != expected["sha256"]:
            raise ValueError(
                f"Integrity check failed for {rel_path}: "
                f"got size={actual_size} sha256={actual_sha}, "
                f"expected size={expected['bytes']} sha256={expected['sha256']}"
            )
    return dst


# ---------------------------------------------------------------------------
# Japan landmass mask (excluding foreign territory)
# ---------------------------------------------------------------------------


def _is_excluded_kuril_polygon(poly_coords: list[list[list[float]]]) -> bool:
    """Return True for Russian-administered Southern Kuril / Northern Territories polygons.

    geoBoundaries JPN ADM0 follows Japanese administrative claims and includes
    Habomai, Shikotan, Kunashiri, and Etorofu. Those islands are not covered by
    the Japanese e-Stat census and lie east of Nemuro Strait / Goyomai Channel.
    """
    ring = np.asarray(poly_coords[0], dtype=np.float64)
    c_lon = float(ring[:, 0].mean())
    c_lat = float(ring[:, 1].mean())
    if c_lat < 43.25:
        return False
    if c_lon > 145.85:
        return True
    # Dividing line through Goyomai Channel (145.84, 43.35) -> Nemuro Strait (145.36, 44.35).
    t = (c_lat - 43.35) / (44.35 - 43.35)
    thresh_lon = 145.84 - t * (145.84 - 145.36)
    return c_lat > 43.35 and c_lon > thresh_lon


def load_japan_geometry(
    cache: Path,
    checksums: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Load the de-facto Japan MultiPolygon geometry in EPSG:4326."""
    rel = "boundaries/geoBoundaries-JPN-ADM0_simplified.geojson"
    bnd_path = ensure_cached_file(GEOBOUNDARIES_JPN_ADM0_URL, cache, rel, checksums)
    gj = json.loads(bnd_path.read_text(encoding="utf-8"))
    geom = gj["features"][0]["geometry"]
    if geom["type"] == "Polygon":
        polys = [geom["coordinates"]]
    elif geom["type"] == "MultiPolygon":
        polys = geom["coordinates"]
    else:
        raise ValueError(f"Unsupported boundary geometry type: {geom['type']}")

    kept = [p for p in polys if not _is_excluded_kuril_polygon(p)]
    return {"type": "MultiPolygon", "coordinates": kept}


def _make_disk_structure(radius_px: int) -> np.ndarray:
    """Return a boolean circular structuring element of the given pixel radius."""
    if radius_px <= 0:
        return np.ones((1, 1), dtype=bool)
    yy, xx = np.ogrid[-radius_px : radius_px + 1, -radius_px : radius_px + 1]
    return (xx * xx + yy * yy) <= (radius_px * radius_px)


def _rasterize_buffered_mask_block(
    japan_geom_target: dict[str, Any],
    west: float,
    south: float,
    east: float,
    north: float,
    size: int,
    row0: int,
    row1: int,
    col0: int,
    col1: int,
    buffer_m: float,
) -> np.ndarray:
    """Rasterize and dilate the Japan mask for an output block without edge seams."""
    px_x = (east - west) / size
    px_y = (north - south) / size
    px_m = 0.5 * (px_x + px_y)
    pad_px = math.ceil(buffer_m / px_m) if buffer_m > 0.0 else 0

    bh = row1 - row0
    bw = col1 - col0
    ph = bh + 2 * pad_px
    pw = bw + 2 * pad_px

    p_west = west + (col0 - pad_px) * px_x
    p_east = west + (col1 + pad_px) * px_x
    p_north = north - (row0 - pad_px) * px_y
    p_south = north - (row1 + pad_px) * px_y
    pad_tf = from_bounds(p_west, p_south, p_east, p_north, pw, ph)

    mask = rasterize(
        [(japan_geom_target, 1)],
        out_shape=(ph, pw),
        transform=pad_tf,
        fill=0,
        all_touched=True,
        dtype=np.uint8,
    ).astype(bool)

    if pad_px > 0 and mask.any():
        mask = binary_dilation(mask, structure=_make_disk_structure(pad_px))

    if pad_px > 0:
        return mask[pad_px : pad_px + bh, pad_px : pad_px + bw]
    return mask


# ---------------------------------------------------------------------------
# Tile discovery, download, and seamless VRT assembly
# ---------------------------------------------------------------------------


def _bbox_in_wgs84(
    crs: str, bounds: tuple[float, float, float, float]
) -> tuple[float, float, float, float]:
    """Compute a conservative EPSG:4326 bounding box for a projected rectangle."""
    west, south, east, north = bounds
    tr = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
    # Sample both edges and interior grid so curved projections (e.g. AEQD) are exact.
    xs = np.linspace(west, east, 65)
    ys = np.linspace(south, north, 65)
    xx, yy = np.meshgrid(xs, ys)
    lons, lats = tr.transform(xx.ravel(), yy.ravel())
    return float(lons.min()), float(lats.min()), float(lons.max()), float(lats.max())


def select_tiles(
    crs: str,
    bounds: tuple[float, float, float, float],
    japan_geom_wgs84: dict[str, Any],
    available_tiles: set[str],
) -> list[str]:
    """Return sorted Copernicus DEM GLO-90 tile names overlapping both bounds and Japan."""
    west_ll, south_ll, east_ll, north_ll = _bbox_in_wgs84(crs, bounds)

    # Expand slightly to guarantee coverage of coastal buffer and resampling kernels.
    lon_min = max(-180, math.floor(west_ll - 0.1))
    lon_max = min(179, math.floor(east_ll + 0.1))
    lat_min = max(-90, math.floor(south_ll - 0.1))
    lat_max = min(89, math.floor(north_ll + 0.1))
    if lon_min > lon_max or lat_min > lat_max:
        return []

    # Rasterize the Japan polygon at 0.1 deg resolution over the candidate degree range.
    scale = 10
    grid_w = (lon_max - lon_min + 1) * scale
    grid_h = (lat_max - lat_min + 1) * scale
    grid_tf = from_bounds(lon_min, lat_min, lon_max + 1, lat_max + 1, grid_w, grid_h)
    jp_mask = rasterize(
        [(japan_geom_wgs84, 1)],
        out_shape=(grid_h, grid_w),
        transform=grid_tf,
        fill=0,
        all_touched=True,
        dtype=np.uint8,
    )

    tr_to_target = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
    w_m, s_m, e_m, n_m = bounds
    margin_m = max(JAPAN_MASK_BUFFER_M, 5000.0)

    selected: list[str] = []
    for lat in range(lat_min, lat_max + 1):
        for lon in range(lon_min, lon_max + 1):
            r0 = max(0, (lat_max + 1 - (lat + 1)) * scale - 1)
            r1 = min(grid_h, (lat_max + 1 - lat) * scale + 1)
            c0 = max(0, (lon - lon_min) * scale - 1)
            c1 = min(grid_w, (lon + 1 - lon_min) * scale + 1)
            if not jp_mask[r0:r1, c0:c1].any():
                continue

            # Verify this 1x1 deg tile intersects the projected target rectangle.
            tx, ty = np.meshgrid(np.linspace(lon, lon + 1, 5), np.linspace(lat, lat + 1, 5))
            px, py = tr_to_target.transform(tx.ravel(), ty.ravel())
            if (
                px.max() < w_m - margin_m
                or px.min() > e_m + margin_m
                or py.max() < s_m - margin_m
                or py.min() > n_m + margin_m
            ):
                continue

            ns = "N" if lat >= 0 else "S"
            ew = "E" if lon >= 0 else "W"
            tile_name = f"Copernicus_DSM_COG_30_{ns}{abs(lat):02d}_00_{ew}{abs(lon):03d}_00_DEM"
            if tile_name in available_tiles:
                selected.append(tile_name)

    return sorted(selected)


def ensure_tiles(
    tile_names: list[str],
    cache: Path,
    checksums: dict[str, dict[str, Any]],
    max_workers: int = 6,
) -> tuple[list[Path], list[Path]]:
    """Download and verify DEM and WBM GeoTIFFs for ``tile_names``."""
    if not tile_names:
        return [], []

    tasks: list[tuple[str, str]] = []
    for name in tile_names:
        stem = name[:-4]  # strip trailing _DEM
        base = f"{COPERNICUS_GLO90_BASE_URL}/{name}"
        tasks.append((f"{base}/{name}.tif", f"copernicus-dem-90m/tiles/{name}.tif"))
        tasks.append((f"{base}/AUXFILES/{stem}_WBM.tif", f"copernicus-dem-90m/tiles/{stem}_WBM.tif"))

    def _fetch(item: tuple[str, str]) -> Path:
        url, rel = item
        return ensure_cached_file(url, cache, rel, checksums)

    if len(tasks) <= 4 or max_workers <= 1:
        paths = [_fetch(item) for item in tasks]
    else:
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            paths = list(pool.map(_fetch, tasks))

    dem_paths = paths[0::2]
    wbm_paths = paths[1::2]
    return dem_paths, wbm_paths


def _build_mosaic_vrt(paths: list[Path], lut: str | None = None) -> bytes:
    """Build an in-memory GDAL VRT mosaicking ``paths`` onto a common EPSG:4326 grid.

    Uncovered regions (open ocean tiles) default to 0.0. When ``lut`` is
    provided (e.g. ``"0:1,1:0,2:1,3:1"`` for Copernicus WBM), each tile is
    mapped through a ``ComplexSource`` lookup table into a ``Float32`` band.
    """
    metas: list[tuple[Path, int, int, float, float, float, float, float, float]] = []
    for p in paths:
        rp = p.resolve()
        with rasterio.open(rp) as ds:
            tf = ds.transform
            metas.append(
                (
                    rp,
                    ds.width,
                    ds.height,
                    ds.bounds.left,
                    ds.bounds.bottom,
                    ds.bounds.right,
                    ds.bounds.top,
                    float(tf.a),
                    float(abs(tf.e)),
                )
            )

    min_x = min(m[3] for m in metas)
    min_y = min(m[4] for m in metas)
    max_x = max(m[5] for m in metas)
    max_y = max(m[6] for m in metas)
    res_x = min(m[7] for m in metas)
    res_y = min(m[8] for m in metas)

    vrt_w = round((max_x - min_x) / res_x)
    vrt_h = round((max_y - min_y) / res_y)

    sources_xml: list[str] = []
    for rp, w, h, left, bottom, right, top, _, _ in metas:
        x_off = round((left - min_x) / res_x)
        y_off = round((max_y - top) / res_y)
        dst_w = round((right - left) / res_x)
        dst_h = round((top - bottom) / res_y)
        escaped = xml_escape(str(rp))
        if lut is None:
            sources_xml.append(
                f"    <SimpleSource>\n"
                f'      <SourceFilename relativeToVRT="0">{escaped}</SourceFilename>\n'
                f"      <SourceBand>1</SourceBand>\n"
                f'      <SrcRect xOff="0" yOff="0" xSize="{w}" ySize="{h}"/>\n'
                f'      <DstRect xOff="{x_off}" yOff="{y_off}" xSize="{dst_w}" ySize="{dst_h}"/>\n'
                f"    </SimpleSource>"
            )
        else:
            sources_xml.append(
                f"    <ComplexSource>\n"
                f'      <SourceFilename relativeToVRT="0">{escaped}</SourceFilename>\n'
                f"      <SourceBand>1</SourceBand>\n"
                f'      <SrcRect xOff="0" yOff="0" xSize="{w}" ySize="{h}"/>\n'
                f'      <DstRect xOff="{x_off}" yOff="{y_off}" xSize="{dst_w}" ySize="{dst_h}"/>\n'
                f"      <LUT>{lut}</LUT>\n"
                f"    </ComplexSource>"
            )

    xml = (
        f'<VRTDataset rasterXSize="{vrt_w}" rasterYSize="{vrt_h}">\n'
        f"  <SRS>EPSG:4326</SRS>\n"
        f"  <GeoTransform>{min_x:.17g}, {res_x:.17g}, 0.0, {max_y:.17g}, 0.0, {-res_y:.17g}</GeoTransform>\n"
        f'  <VRTRasterBand dataType="Float32" band="1">\n'
        + "\n".join(sources_xml)
        + "\n  </VRTRasterBand>\n"
        "</VRTDataset>\n"
    )
    return xml.encode("utf-8")


# ---------------------------------------------------------------------------
# Elevation quantization & rendering
# ---------------------------------------------------------------------------


def elevation_to_uint8(
    elev_m: np.ndarray,
    land_frac: np.ndarray,
    japan_mask: np.ndarray,
    *,
    ref_max_elev_m: float = REF_MAX_ELEV_M,
    land_frac_threshold: float = LAND_FRAC_THRESHOLD,
) -> np.ndarray:
    """Convert elevation (m), land fraction [0..1], and Japan mask to uint8 heightmap.

    Returns ``0`` for water or foreign landmass and ``1..255`` for Japanese land.
    """
    is_land = japan_mask & (land_frac >= land_frac_threshold)
    out = np.zeros(elev_m.shape, dtype=np.uint8)
    if np.any(is_land):
        clamped = np.clip(np.maximum(elev_m[is_land], 0.0) / ref_max_elev_m, 0.0, 1.0)
        out[is_land] = np.rint(1.0 + 254.0 * clamped).astype(np.uint8)
    return out


def render(
    size: int,
    crs: str,
    bounds: tuple[float, float, float, float],
    cache: Path,
    *,
    inland: np.ndarray | None = None,
) -> np.ndarray:
    """Render a square uint8 OpenTTD heightmap for Japan from Copernicus DEM GLO-90.

    Parameters
    ----------
    size:
        Output width and height in pixels (e.g. 512, 1024, 2048, 4096, 8192, 16384).
    crs:
        Target projected CRS string (e.g. ``'EPSG:32654'`` or PROJ string).
    bounds:
        Target bounding box ``(west, south, east, north)`` in meters in ``crs``.
    cache:
        Directory for caching downloaded Copernicus DEM tiles and boundary files.

    Returns
    -------
    numpy.ndarray
        ``(size, size)`` ``uint8`` array, north up, ``0`` = water, ``1..255`` = land.
    """
    return _render_impl(size=size, crs=crs, bounds=bounds, cache=Path(cache), inland=inland)


def _render_impl(
    *,
    size: int,
    crs: str,
    bounds: tuple[float, float, float, float],
    cache: Path,
    inland: np.ndarray | None = None,
    block_size: int = DEFAULT_BLOCK_SIZE,
    checksums_path: Path = DEFAULT_CHECKSUMS_PATH,
    buffer_m: float = JAPAN_MASK_BUFFER_M,
) -> np.ndarray:
    """Internal rendering implementation with configurable tiling for tests."""
    if not isinstance(size, (int, np.integer)) or int(size) < 1:
        raise ValueError(f"size must be a positive integer, got {size!r}")
    size = int(size)

    if len(bounds) != 4:
        raise ValueError(f"bounds must be a 4-tuple (west, south, east, north), got {bounds!r}")
    west, south, east, north = (float(v) for v in bounds)
    if not all(math.isfinite(v) for v in (west, south, east, north)):
        raise ValueError(f"bounds must be finite numbers, got {bounds!r}")
    if not (west < east and south < north):
        raise ValueError(f"bounds must satisfy west < east and south < north, got {bounds!r}")

    # Validate CRS early.
    target_crs = CRS.from_user_input(crs)
    crs_str = target_crs.to_wkt()

    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    checksums = load_checksums(checksums_path)
    if checksums_path == DEFAULT_CHECKSUMS_PATH and not checksums:
        raise ValueError("Missing or empty terrain checksum manifest")
    if inland is not None:
        if inland.shape != (size, size) or inland.dtype != np.bool_:
            raise ValueError("Expected a boolean water mask matching the requested size")
        inland.fill(False)

    # 1. Ensure tile list & de-facto Japan boundary polygon.
    tilelist_path = ensure_cached_file(
        COPERNICUS_GLO90_TILELIST_URL,
        cache,
        "copernicus-dem-90m/tileList.txt",
        checksums,
    )
    available_tiles = set(tilelist_path.read_text(encoding="utf-8").splitlines())
    japan_geom_wgs84 = load_japan_geometry(cache, checksums)

    # 2. Select and cache only the Copernicus DEM tiles intersecting both bounds and Japan.
    tile_names = select_tiles(crs_str, (west, south, east, north), japan_geom_wgs84, available_tiles)
    out = np.zeros((size, size), dtype=np.uint8)
    if not tile_names:
        return out

    dem_paths, wbm_paths = ensure_tiles(tile_names, cache, checksums)

    # 3. Project the Japan polygon once to the target CRS.
    japan_geom_target = transform_geom("EPSG:4326", crs_str, japan_geom_wgs84)

    # 4. Choose area-averaged downsampling vs bilinear upsampling based on target spacing.
    px_x = (east - west) / size
    px_y = (north - south) / size
    px_m = 0.5 * (px_x + px_y)
    resampling = Resampling.average if px_m >= GLO90_NATIVE_RES_M else Resampling.bilinear

    # 5. Reproject seamlessly block-by-block through unified WarpedVRT views so
    #    block-tiled execution is bit-for-bit identical to single-pass rendering.
    dem_vrt_bytes = _build_mosaic_vrt(dem_paths, lut=None)
    # WBM classes: 0=land -> 1, 1=ocean -> 0, 2=lake -> 1, 3=river -> 1; uncovered -> 0.
    land_vrt_bytes = _build_mosaic_vrt(wbm_paths, lut="0:1,1:0,2:1,3:1")
    full_tf = from_bounds(west, south, east, north, size, size)

    with (
        MemoryFile(dem_vrt_bytes, ext=".vrt") as dem_mf,
        MemoryFile(land_vrt_bytes, ext=".vrt") as land_mf,
        dem_mf.open() as dem_ds,
        land_mf.open() as land_ds,
        WarpedVRT(
            dem_ds,
            crs=crs_str,
            transform=full_tf,
            width=size,
            height=size,
            resampling=resampling,
            src_nodata=None,
            nodata=None,
        ) as dem_wvrt,
        WarpedVRT(
            land_ds,
            crs=crs_str,
            transform=full_tf,
            width=size,
            height=size,
            resampling=resampling,
            src_nodata=None,
            nodata=None,
        ) as land_wvrt,
    ):
        water_mf = None
        water_ds = None
        water_wvrt = None
        try:
            if inland is not None:
                water_vrt_bytes = _build_mosaic_vrt(wbm_paths, lut="0:0,1:0,2:1,3:1")
                water_mf = MemoryFile(water_vrt_bytes, ext=".vrt")
                water_ds = water_mf.open()
                water_wvrt = WarpedVRT(
                    water_ds,
                    crs=crs_str,
                    transform=full_tf,
                    width=size,
                    height=size,
                    resampling=resampling,
                    src_nodata=None,
                    nodata=None,
                )

            for row0 in range(0, size, block_size):
                row1 = min(size, row0 + block_size)
                bh = row1 - row0

                for col0 in range(0, size, block_size):
                    col1 = min(size, col0 + block_size)
                    bw = col1 - col0

                    jp_mask = _rasterize_buffered_mask_block(
                        japan_geom_target,
                        west,
                        south,
                        east,
                        north,
                        size,
                        row0,
                        row1,
                        col0,
                        col1,
                        buffer_m,
                    )
                    if not jp_mask.any():
                        continue

                    win = Window(col0, row0, bw, bh)
                    elev_block = dem_wvrt.read(1, window=win)
                    land_block = land_wvrt.read(1, window=win)

                    tile = elevation_to_uint8(elev_block, land_block, jp_mask)
                    out[row0:row1, col0:col1] = tile
                    if inland is not None and water_wvrt is not None:
                        # WBM lake and river coverage. Preserve their elevation in the PNG.
                        water = water_wvrt.read(1, window=win)
                        inland[row0:row1, col0:col1] = (water >= 0.4) & (tile > 0)
        finally:
            if water_wvrt is not None:
                water_wvrt.close()
            if water_ds is not None:
                water_ds.close()
            if water_mf is not None:
                water_mf.close()

    return out


def save_png(heightmap: np.ndarray, path: Path) -> Path:
    """Save a 2-D uint8 heightmap array as an 8-bit grayscale PNG."""
    if heightmap.ndim != 2 or heightmap.dtype != np.uint8:
        raise ValueError(f"Expected 2-D uint8 array, got shape={heightmap.shape} dtype={heightmap.dtype}")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(heightmap, mode="L").save(path, format="PNG", optimize=True)
    return path


def _main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Render Japan / Tokyo Bay OpenTTD heightmap.")
    parser.add_argument("--profile", choices=["tokyo", "jp4k"], required=True)
    parser.add_argument("--size", type=int, default=None, help="Override output pixel size")
    parser.add_argument("--cache", type=Path, default=Path(".cache/dem"))
    parser.add_argument("--out", type=Path, required=True, help="Output PNG path")
    args = parser.parse_args()

    prof = TOKYO_PROFILE if args.profile == "tokyo" else JAPAN_4K_PROFILE
    size = args.size or int(prof["size"])
    hm = render(size=size, crs=str(prof["crs"]), bounds=tuple(prof["bounds"]), cache=args.cache)
    save_png(hm, args.out)
    land_pct = 100.0 * float((hm > 0).mean())
    print(
        f"Rendered {args.profile} ({size}x{size}) -> {args.out} "
        f"(land={land_pct:.2f}%, max={int(hm.max())}, sha256={hashlib.sha256(hm.tobytes()).hexdigest()[:16]})"
    )


if __name__ == "__main__":
    _main()
