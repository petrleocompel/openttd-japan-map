"""Tests for reproducible Japan DEM terrain heightmap generation."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pytest
import rasterio
from PIL import Image
from pyproj import Transformer
from pyproj.exceptions import CRSError
from rasterio.transform import from_bounds
from scipy.ndimage import label

from japanmap import terrain

REPO_ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = REPO_ROOT / ".cache" / "dem"
SOURCES_PATH = REPO_ROOT / "data" / "dem_sources.json"
CHECKSUMS_PATH = REPO_ROOT / "data" / "dem_checksums.json"

TOKYO_CRS = "EPSG:32654"
TOKYO_BOUNDS = (345000.0, 3880000.0, 445000.0, 3980000.0)
JP_CRS = "+proj=aeqd +lat_0=34.8 +lon_0=134 +datum=WGS84 +units=m +no_defs"
JP_BOUNDS = (-1250000.0, -1250000.0, 1250000.0, 1250000.0)

PREFECTURAL_CAPITALS: list[tuple[str, float, float]] = [
    ("Sapporo", 141.3545, 43.0618),
    ("Aomori", 140.7406, 40.8244),
    ("Morioka", 141.1527, 39.7036),
    ("Sendai", 140.8694, 38.2682),
    ("Akita", 140.1024, 39.7186),
    ("Yamagata", 140.3633, 38.2404),
    ("Fukushima", 140.4676, 37.7503),
    ("Mito", 140.4468, 36.3418),
    ("Utsunomiya", 139.8836, 36.5658),
    ("Maebashi", 139.0608, 36.3911),
    ("Saitama", 139.6489, 35.8569),
    ("Chiba", 140.1233, 35.6074),
    ("Tokyo", 139.6917, 35.6895),
    ("Yokohama", 139.6380, 35.4437),
    ("Niigata", 139.0364, 37.9162),
    ("Toyama", 137.2113, 36.6953),
    ("Kanazawa", 136.6256, 36.5947),
    ("Fukui", 136.2219, 36.0652),
    ("Kofu", 138.5684, 35.6642),
    ("Nagano", 138.1811, 36.6513),
    ("Gifu", 136.7223, 35.3912),
    ("Shizuoka", 138.3831, 34.9769),
    ("Nagoya", 136.9066, 35.1815),
    ("Tsu", 136.5086, 34.7303),
    ("Otsu", 135.8686, 35.0045),
    ("Kyoto", 135.7681, 35.0116),
    ("Osaka", 135.5023, 34.6937),
    ("Kobe", 135.1955, 34.6901),
    ("Nara", 135.8048, 34.6851),
    ("Wakayama", 135.1675, 34.2260),
    ("Tottori", 134.2383, 35.5036),
    ("Matsue", 133.0505, 35.4723),
    ("Okayama", 133.9344, 34.6618),
    ("Hiroshima", 132.4553, 34.3853),
    ("Yamaguchi", 131.4714, 34.1858),
    ("Tokushima", 134.5593, 34.0658),
    ("Takamatsu", 134.0466, 34.3428),
    ("Matsuyama", 132.7657, 33.8416),
    ("Kochi", 133.5311, 33.5597),
    ("Fukuoka", 130.4017, 33.5902),
    ("Saga", 130.2988, 33.2494),
    ("Nagasaki", 129.8737, 32.7448),
    ("Kumamoto", 130.7417, 32.7898),
    ("Oita", 131.6126, 33.2382),
    ("Miyazaki", 131.4239, 31.9111),
    ("Kagoshima", 130.5581, 31.5602),
    ("Naha", 127.6792, 26.2124),
]


def _lonlat_to_rc(
    size: int,
    crs: str,
    bounds: tuple[float, float, float, float],
    lon: float,
    lat: float,
) -> tuple[int, int]:
    tr = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
    x, y = tr.transform(lon, lat)
    west, south, east, north = bounds
    col = int((x - west) / (east - west) * size)
    row = int((north - y) / (north - south) * size)
    assert 0 <= row < size and 0 <= col < size, f"Point ({lon}, {lat}) outside bounds: rc=({row}, {col})"
    return row, col


def _openttd_tile_height(gray: int, max_height: int = 48) -> int:
    if gray == 0:
        return 0
    return 1 + (gray - 1) * max_height // 255


# ---------------------------------------------------------------------------
# Pure unit tests (offline, no external data required)
# ---------------------------------------------------------------------------


def test_input_validation(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        terrain.render(0, TOKYO_CRS, TOKYO_BOUNDS, tmp_path)
    with pytest.raises(ValueError):
        terrain.render(-16, TOKYO_CRS, TOKYO_BOUNDS, tmp_path)
    with pytest.raises(ValueError):
        terrain.render(64, TOKYO_CRS, (10.0, 0.0, 5.0, 10.0), tmp_path)
    with pytest.raises(ValueError):
        terrain.render(64, TOKYO_CRS, (0.0, 10.0, 10.0, 5.0), tmp_path)
    with pytest.raises(ValueError):
        terrain.render(64, TOKYO_CRS, (0.0, 0.0, float("nan"), 10.0), tmp_path)
    with pytest.raises(CRSError):
        terrain.render(64, "NOT_A_VALID_CRS_12345", TOKYO_BOUNDS, tmp_path)


def test_elevation_to_uint8_mapping() -> None:
    elev = np.array([[-5.0, 0.0, 50.0, 3776.0, 5000.0]], dtype=np.float32)
    land_frac = np.array([[1.0, 1.0, 0.49, 1.0, 1.0]], dtype=np.float32)
    jp_mask = np.array([[True, True, True, True, False]], dtype=bool)

    got = terrain.elevation_to_uint8(elev, land_frac, jp_mask)
    assert got.dtype == np.uint8
    # Negative elevation on land -> 1 (reclaimed polder stays land)
    assert got[0, 0] == 1
    # 0 m on land -> 1
    assert got[0, 1] == 1
    # Below land fraction threshold -> 0 (water)
    assert got[0, 2] == 0
    # Mt. Fuji summit -> 255
    assert got[0, 3] == 255
    # Foreign land (jp_mask=False) -> 0 even at 5000 m
    assert got[0, 4] == 0


def test_kuril_exclusion_predicate() -> None:
    # Hokkaido mainland / Nemuro must NOT be excluded.
    nemuro = [[[145.55, 43.30], [145.80, 43.38], [145.55, 43.35], [145.55, 43.30]]]
    shiretoko = [[[145.20, 44.20], [145.32, 44.33], [145.15, 44.30], [145.20, 44.20]]]
    assert not terrain._is_excluded_kuril_polygon(nemuro)
    assert not terrain._is_excluded_kuril_polygon(shiretoko)

    # Kunashiri, Etorofu, Shikotan, Habomai MUST be excluded.
    kunashiri = [[[145.50, 43.80], [146.40, 44.40], [145.80, 44.20], [145.50, 43.80]]]
    etorofu = [[[147.00, 44.60], [148.50, 45.40], [147.50, 45.10], [147.00, 44.60]]]
    shikotan = [[[146.60, 43.72], [146.90, 43.88], [146.70, 43.85], [146.60, 43.72]]]
    habomai = [[[146.02, 43.40], [146.10, 43.45], [146.05, 43.44], [146.02, 43.40]]]
    assert terrain._is_excluded_kuril_polygon(kunashiri)
    assert terrain._is_excluded_kuril_polygon(etorofu)
    assert terrain._is_excluded_kuril_polygon(shikotan)
    assert terrain._is_excluded_kuril_polygon(habomai)


def test_checksum_verification_catches_corruption(tmp_path: Path, monkeypatch) -> None:
    def offline(*args):
        raise OSError("offline")

    monkeypatch.setattr(terrain, "_download_atomic", offline)
    rel = "sample.bin"
    payload = b"copernicus-dem-test-payload"
    target = tmp_path / rel
    target.write_bytes(payload)

    good_sha = hashlib.sha256(payload).hexdigest()
    checksums = {rel: {"bytes": len(payload), "sha256": good_sha}}
    assert terrain.ensure_cached_file("http://127.0.0.1:1/unreachable", tmp_path, rel, checksums) == target

    # Corrupt file and verify it fails cleanly when re-download is unavailable.
    target.write_bytes(b"corrupted-bytes-of-same-len")
    with pytest.raises(ValueError, match="Checksum mismatch"):
        terrain.ensure_cached_file("http://127.0.0.1:1/unreachable", tmp_path, rel, checksums)


def test_save_png_roundtrip(tmp_path: Path) -> None:
    arr = np.arange(64 * 64, dtype=np.uint16).reshape(64, 64) % 256
    arr = arr.astype(np.uint8)
    out = terrain.save_png(arr, tmp_path / "hm.png")
    with Image.open(out) as img:
        assert img.mode == "L"
        assert img.size == (64, 64)
        np.testing.assert_array_equal(np.asarray(img), arr)


def test_offline_synthetic_render_north_up_and_foreign_mask(tmp_path: Path) -> None:
    """End-to-end offline render on synthetic DEM + WBM + boundary GeoJSON."""
    cache = tmp_path / "cache"
    tiles_dir = cache / "copernicus-dem-90m" / "tiles"
    bnd_dir = cache / "boundaries"
    tiles_dir.mkdir(parents=True)
    bnd_dir.mkdir(parents=True)

    tile_name = "Copernicus_DSM_COG_30_N35_00_E139_00_DEM"
    stem = tile_name[:-4]
    (cache / "copernicus-dem-90m" / "tileList.txt").write_text(tile_name + "\n", encoding="utf-8")

    # Synthetic 1x1 deg tile at 35..36 N, 139..140 E:
    # - Northern half (lat 35.5..36.0) is higher (2000 m) than southern half (200 m).
    # - Western half (lon 139.0..139.5) is inside Japan mask; eastern half is foreign!
    # - Narrow horizontal ocean strip across middle (lat 35.45..35.55) has WBM=1.
    h, w = 100, 100
    tf = from_bounds(139.0, 35.0, 140.0, 36.0, w, h)
    dem = np.full((h, w), 200.0, dtype=np.float32)
    dem[:45, :] = 2000.0  # North is higher
    wbm = np.zeros((h, w), dtype=np.uint8)
    wbm[45:55, :] = 1  # Ocean strait in the middle
    dem[45:55, :] = 0.0

    profile = {
        "driver": "GTiff",
        "height": h,
        "width": w,
        "count": 1,
        "crs": "EPSG:4326",
        "transform": tf,
    }
    with rasterio.open(tiles_dir / f"{tile_name}.tif", "w", dtype="float32", **profile) as ds:
        ds.write(dem, 1)
    with rasterio.open(tiles_dir / f"{stem}_WBM.tif", "w", dtype="uint8", **profile) as ds:
        ds.write(wbm, 1)

    # Japan boundary covers only west half [139.05 .. 139.45, 35.05 .. 35.95].
    geojson = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"shapeISO": "JPN"},
                "geometry": {
                    "type": "MultiPolygon",
                    "coordinates": [
                        [
                            [
                                [139.05, 35.05],
                                [139.45, 35.05],
                                [139.45, 35.95],
                                [139.05, 35.95],
                                [139.05, 35.05],
                            ]
                        ]
                    ],
                },
            }
        ],
    }
    (bnd_dir / "geoBoundaries-JPN-ADM0_simplified.geojson").write_text(
        json.dumps(geojson), encoding="utf-8"
    )

    # Render in UTM Zone 54N covering the tile interior (no checksum file -> offline synthetic).
    bounds = (325000.0, 3885000.0, 405000.0, 3975000.0)
    hm = terrain._render_impl(
        size=64,
        crs=TOKYO_CRS,
        bounds=bounds,
        cache=cache,
        block_size=32,
        checksums_path=tmp_path / "no_checksums.json",
        buffer_m=0.0,
    )
    assert hm.shape == (64, 64)
    assert hm.dtype == np.uint8

    # West-north (Japan high mountain) > West-south (Japan lowland) > 0
    wn = int(hm[10, 10])
    ws = int(hm[54, 10])
    assert wn > ws > 0, f"Expected north ({wn}) > south ({ws}) > 0 (north-up check)"

    # Middle ocean strip must be 0
    assert hm[32, 10] == 0

    # East side (foreign landmass outside Japan polygon) must be 0
    assert hm[10, 56] == 0
    assert hm[54, 56] == 0


# ---------------------------------------------------------------------------
# Manifest & pinned checksum tests
# ---------------------------------------------------------------------------


def test_manifests_and_cached_checksums() -> None:
    assert SOURCES_PATH.exists()
    assert CHECKSUMS_PATH.exists()

    sources = json.loads(SOURCES_PATH.read_text(encoding="utf-8"))
    checksums = json.loads(CHECKSUMS_PATH.read_text(encoding="utf-8"))

    assert len(sources["sources"]) == 2
    assert checksums["file_count"] == len(checksums["files"])
    assert checksums["file_count"] >= 242
    assert checksums["total_bytes"] < 2_000_000_000  # Under 2 GB budget

    # Verify every file present in .cache/dem matches its pinned size & SHA-256.
    if CACHE_DIR.exists():
        for rel, meta in checksums["files"].items():
            p = CACHE_DIR / rel
            if p.exists():
                assert p.stat().st_size == meta["bytes"], f"Size mismatch for {rel}"
                assert terrain.sha256_file(p) == meta["sha256"], f"SHA-256 mismatch for {rel}"


# ---------------------------------------------------------------------------
# Real Copernicus DEM GLO-90 verification: Tokyo Bay 512 & Full Japan 4K
# ---------------------------------------------------------------------------


@pytest.mark.skipif(not CACHE_DIR.exists(), reason="DEM cache (.cache/dem) not present")
def test_tokyo_512_real_dem() -> None:
    inland = np.zeros((512, 512), dtype=bool)
    hm = terrain.render(512, TOKYO_CRS, TOKYO_BOUNDS, CACHE_DIR, inland=inland)

    assert hm.shape == (512, 512)
    assert hm.dtype == np.uint8

    # Reproducibility & seam-free tiled rendering (both heightmap and inland mask).
    inland_tiled = np.zeros((512, 512), dtype=bool)
    hm_tiled = terrain._render_impl(
        size=512,
        crs=TOKYO_CRS,
        bounds=TOKYO_BOUNDS,
        cache=CACHE_DIR,
        block_size=128,
        inland=inland_tiled,
    )
    np.testing.assert_array_equal(hm, hm_tiled)
    np.testing.assert_array_equal(inland, inland_tiled)

    # Pinned deterministic hash from data/dem_sources.json.
    expected_sha = json.loads(SOURCES_PATH.read_text(encoding="utf-8"))["verified_profiles"]["tokyo_512"][
        "array_sha256"
    ]
    assert hashlib.sha256(hm.tobytes()).hexdigest() == expected_sha

    # Major Tokyo Bay cities & reclaimed land must be land on flat plain (height 1 at max_height=48).
    for name, lon, lat in [
        ("Tokyo Station", 139.7671, 35.6812),
        ("Yokohama", 139.6380, 35.4437),
        ("Kawasaki", 139.7036, 35.5309),
        ("Chiba", 140.1233, 35.6074),
        ("Haneda Airport", 139.7798, 35.5494),
        ("Odaiba", 139.7753, 35.6272),
    ]:
        r, c = _lonlat_to_rc(512, TOKYO_CRS, TOKYO_BOUNDS, lon, lat)
        val = int(hm[r, c])
        assert val >= 1, f"{name} should be land, got 0"
        assert _openttd_tile_height(val, 48) == 1, (
            f"{name} should be on flat plain (height 1), got gray={val}"
        )

    # Open water bodies must be 0.
    for name, lon, lat in [
        ("Tokyo Bay center", 139.85, 35.50),
        ("Uraga Channel", 139.76, 35.22),
        ("Sagami Bay", 139.40, 35.25),
    ]:
        r, c = _lonlat_to_rc(512, TOKYO_CRS, TOKYO_BOUNDS, lon, lat)
        assert hm[r, c] == 0, f"{name} should be water (0), got {hm[r, c]}"

    # Inland water mask detected rivers/lakes without carving them to sea level 0.
    assert int(inland.sum()) > 500
    assert np.all(hm[inland] > 0)


@pytest.mark.skipif(not CACHE_DIR.exists(), reason="DEM cache (.cache/dem) not present")
def test_japan_4k_real_dem() -> None:
    hm = terrain.render(4096, JP_CRS, JP_BOUNDS, CACHE_DIR)

    assert hm.shape == (4096, 4096)
    assert hm.dtype == np.uint8

    # Pinned deterministic hash from data/dem_sources.json.
    expected_sha = json.loads(SOURCES_PATH.read_text(encoding="utf-8"))["verified_profiles"]["jp_4k"][
        "array_sha256"
    ]
    assert hashlib.sha256(hm.tobytes()).hexdigest() == expected_sha

    # All 47 prefectural capitals must sit on land.
    on_water = []
    for name, lon, lat in PREFECTURAL_CAPITALS:
        r, c = _lonlat_to_rc(4096, JP_CRS, JP_BOUNDS, lon, lat)
        if hm[r, c] == 0:
            on_water.append(name)
    assert on_water == [], f"Prefectural capitals fell on water: {on_water}"

    # Major alluvial plains sit at tile height 1 (for max_height=48).
    for name, lon, lat in [
        ("Tokyo", 139.7671, 35.6812),
        ("Osaka", 135.5023, 34.6937),
        ("Nagoya", 136.9066, 35.1815),
        ("Sapporo", 141.3545, 43.0618),
        ("Fukuoka", 130.4017, 33.5902),
        ("Niigata", 139.0364, 37.9162),
    ]:
        r, c = _lonlat_to_rc(4096, JP_CRS, JP_BOUNDS, lon, lat)
        assert _openttd_tile_height(int(hm[r, c]), 48) == 1, (
            f"{name} should be flat height 1, got gray={hm[r, c]}"
        )

    # Mt. Fuji summit near top of uint8 range (height 47-48 at max_height=48).
    r_fuji, c_fuji = _lonlat_to_rc(4096, JP_CRS, JP_BOUNDS, 138.7274, 35.3606)
    fuji_peak = int(hm[r_fuji - 2 : r_fuji + 3, c_fuji - 2 : c_fuji + 3].max())
    assert fuji_peak >= 240, f"Mt. Fuji peak too low: {fuji_peak}"

    # Remote Japanese islands preserved.
    for name, lon, lat in [
        ("Yonaguni", 122.9900, 24.4600),
        ("Ishigaki", 124.1600, 24.3400),
        ("Naha (Okinawa)", 127.6792, 26.2124),
        ("Tsushima", 129.2900, 34.4200),
        ("Sado", 138.3700, 38.0200),
    ]:
        r, c = _lonlat_to_rc(4096, JP_CRS, JP_BOUNDS, lon, lat)
        assert hm[r, c] >= 1, f"Japanese island {name} missing"

    # Lake Biwa stays elevated land in the PNG (not dug down to sea level 0).
    r_biwa, c_biwa = _lonlat_to_rc(4096, JP_CRS, JP_BOUNDS, 136.0800, 35.2500)
    assert hm[r_biwa, c_biwa] >= 5

    # Major straits remain open sea water.
    for name, lon, lat in [
        ("Tsugaru Strait", 140.65, 41.35),
        ("Kanmon Strait", 130.960, 33.962),
        ("Akashi Strait", 135.020, 34.618),
        ("Naruto Strait", 134.651, 34.238),
        ("Uraga Channel", 139.76, 35.22),
    ]:
        r, c = _lonlat_to_rc(4096, JP_CRS, JP_BOUNDS, lon, lat)
        assert hm[r, c] == 0, f"{name} bridged with land: gray={hm[r, c]}"

    # Main Japanese islands are separated into distinct 4-connected components.
    labeled, _ = label(hm > 0)
    island_comps = {
        name: int(labeled[_lonlat_to_rc(4096, JP_CRS, JP_BOUNDS, lon, lat)])
        for name, lon, lat in [
            ("Honshu", 139.7671, 35.6812),
            ("Hokkaido", 141.3545, 43.0618),
            ("Kyushu", 130.4017, 33.5902),
            ("Shikoku", 134.0466, 34.3428),
            ("Awaji", 134.86, 34.37),
            ("Okinawa", 127.6792, 26.2124),
        ]
    }
    assert all(cid > 0 for cid in island_comps.values())
    assert len(set(island_comps.values())) == len(island_comps), f"Islands merged: {island_comps}"

    # Foreign landmass completely removed.
    for name, lon, lat in [
        ("Busan (South Korea)", 129.0756, 35.1796),
        ("Seoul (South Korea)", 126.9780, 37.5665),
        ("Jeju (South Korea)", 126.5312, 33.4996),
        ("Vladivostok (Russia)", 131.8855, 43.1155),
        ("Shanghai (China)", 121.4737, 31.2304),
        ("Kunashiri (Kurils)", 145.8500, 44.0300),
        ("Etorofu (Kurils)", 147.8800, 45.0300),
        ("Shikotan (Kurils)", 146.7500, 43.8000),
    ]:
        r, c = _lonlat_to_rc(4096, JP_CRS, JP_BOUNDS, lon, lat)
        patch = hm[max(0, r - 3) : min(4096, r + 4), max(0, c - 3) : min(4096, c + 4)]
        assert int(patch.max()) == 0, f"Foreign landmass leaked at {name}: max={patch.max()}"

    # Outer 1-pixel frame is pure ocean (clean for OpenTTD freeform_edges=false).
    assert int(hm[0, :].max()) == 0
    assert int(hm[-1, :].max()) == 0
    assert int(hm[:, 0].max()) == 0
    assert int(hm[:, -1].max()) == 0

    # Seam-free check across block sizes on JP 4K.
    hm_1024 = terrain._render_impl(
        size=4096, crs=JP_CRS, bounds=JP_BOUNDS, cache=CACHE_DIR, block_size=1024
    )
    np.testing.assert_array_equal(hm, hm_1024)
