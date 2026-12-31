"""Common projection, terrain preparation and OpenTTD town import."""

import csv
from dataclasses import dataclass
from math import hypot, sqrt
from pathlib import Path

import numpy as np
from pyproj import Transformer
from scipy.ndimage import label

ROOT = Path(__file__).resolve().parents[1]
JAPAN = "+proj=aeqd +lat_0=34.8 +lon_0=134 +datum=WGS84 +units=m +no_defs"
# Municipalities that keep remote islands and the two ends of Hokkaido playable.
PORT_IDS = frozenset(
    [
        "01214",
        "01223",
        "01517",
        "01518",
        "13361",
        "13401",
        "13421",
        "15224",
        "32528",
        "42209",
        "42210",
        "42211",
        "46213",
        "46222",
        "46505",
        "47207",
        "47214",
        "47361",
        "47382",
    ]
)
BAY_CITIES = {"Tokyo", "Yokohama", "Kawasaki", "Chiba"}


@dataclass(frozen=True)
class Profile:
    size: int
    height: int
    spacing: int
    crs: str = JAPAN
    bounds: tuple = (-1250000, -1250000, 1250000, 1250000)

    @property
    def metres(self):
        return (self.bounds[2] - self.bounds[0]) / self.size

    def pixel(self, east, north):
        return int((self.bounds[3] - north) // self.metres), int((east - self.bounds[0]) // self.metres)


PROFILES = {
    "tokyo": Profile(512, 32, 16, "EPSG:32654", (345000, 3880000, 445000, 3980000)),
    "1k": Profile(1024, 18, 14),
    "2k": Profile(2048, 30, 14),
    "4k": Profile(4096, 48, 13),
    "8k": Profile(8192, 72, 12),
    "16k": Profile(16384, 96, 11),
}


def read_towns():
    with (ROOT / "data/towns.csv").open(encoding="utf-8-sig", newline="") as fp:
        rows = list(csv.DictReader(fp))
    for row in rows:
        row["capital"] = bool(int(row["capital"]))
        row["population"] = int(row["population"])
        for key in ("lat", "lon"):
            row[key] = float(row[key])
    if sum(t["capital"] for t in rows) != 47 or len({t["id"] for t in rows}) != len(rows):
        raise ValueError("Expected 47 capitals and unique IDs")
    return rows


def import_coord(pixel, size):
    # The engine rotates the normalized town coordinates with the heightmap.
    return round((pixel + 0.5) / (size - 1), 9)


def site(terrain, row, col, used, spacing, radius):
    """Choose a dry level site on the local landmass. OpenTTD uses Manhattan distance."""
    size = len(terrain)
    margin = radius + 3
    if not (margin <= row < size - margin and margin <= col < size - margin):
        return None
    local = terrain[row - margin : row + margin + 1, col - margin : col + margin + 1]
    islands, count = label(local > 0)
    if not count:
        return None
    yy, xx = np.indices(local.shape) - margin
    d2 = yy**2 + xx**2
    nearest = np.argmin(np.where(islands, d2, 100000))
    land = islands == islands.flat[nearest]
    # Four corner heights are needed for a single flat OpenTTD tile.
    usable = land[:-1, :-1] & land[1:, :-1] & land[:-1, 1:] & land[1:, 1:]
    valid = np.argwhere(usable & (d2[:-1, :-1] <= radius**2))
    nearby = [(y, x) for y, x in used if abs(row - y) + abs(col - x) < spacing + 2 * radius]
    for i, j in sorted(valid.tolist(), key=lambda p: d2[tuple(p)]):
        y, x = row + i - margin, col + j - margin
        if min(y, x, size - 1 - y, size - 1 - x) < 13:
            continue
        if any(abs(y - a) + abs(x - b) < spacing for a, b in nearby):
            continue
        if land[i - 1 : i + 3, j - 1 : j + 3].sum() < 10:
            continue
        return y, x
    return None


def grade(terrain, y, x, height):
    """Keep the foundation level even after the engine's two-pass slope correction."""
    block = terrain[y - 1 : y + 3, x - 1 : x + 3]
    gray = int(np.median(block[block > 0]))
    level = 1 + (gray - 1) * height // 255
    if level > 1:
        # A vertex of height h limits each other vertex to h + Manhattan distance.
        # Apply the tightest bound to the four corners, without raising water.
        r = min(level, y, x, len(terrain) - 2 - y, len(terrain) - 2 - x)
        patch = terrain[y - r : y + 2 + r, x - r : x + 2 + r].astype(np.int32)
        levels = np.where(patch, 1 + (patch - 1) * height // 255, 0)
        axis = np.arange(-r, r + 2)
        d = np.maximum(-axis, axis - 1)
        limit = int((levels + d[:, None] + d[None, :]).min())
        if limit < level:
            gray = 1 + ((limit - 1) * 255 + height - 1) // height
    block[block > 0] = gray


def game_tile(row, col, size, ccw):
    # The heightmap samples are corners. Reversing a tile swaps its two corners.
    return (size - 2 - col, row) if ccw else (row, col)


def image_tile(x, y, size, ccw):
    return (y, size - 2 - x) if ccw else (x, y)


def place(terrain, profile, rows):
    if terrain.shape != (profile.size, profile.size) or terrain.dtype != np.uint8:
        raise ValueError("Expected an 8-bit square heightmap matching the profile")
    transform = Transformer.from_crs("EPSG:4326", profile.crs, always_xy=True)
    bay = profile == PROFILES["tokyo"]
    used, names, towns, log = [], set(), [], []

    def priority(t):
        return t["name"] in BAY_CITIES if bay else t["capital"]

    for t in sorted(
        rows, key=lambda t: (not priority(t), t["id"] not in PORT_IDS, -t["population"], t["id"])
    ):
        row, col = profile.pixel(*transform.transform(t["lon"], t["lat"]))
        name, pop = t["name"], t["population"]
        record = {"id": t["id"], "name": name, "source": [row, col]}
        log.append(record)
        if not (0 <= row < profile.size and 0 <= col < profile.size):
            record["status"] = "outside"
            continue
        if name in names:
            name = f"{name} ({t['id']})"
        if len(name) >= 32 or not name or name in names:
            raise ValueError(f"Bad town name: {name}")
        point = site(
            terrain,
            row,
            col,
            used,
            10 if priority(t) else profile.spacing,
            8 if priority(t) else max(3, int(650 / profile.metres)),
        )
        if point is None:
            record["status"] = "no room"
            continue
        y, x = point
        grade(terrain, y, x, profile.height)
        used.append(point)
        names.add(name)
        scale = min(1.0, sqrt(profile.size / 4096)) if not bay else 1.0
        target = round(max(120, min(14000, sqrt(pop) * 5) * scale))
        towns.append(
            {
                "name": name,
                "population": target,
                "city": t["capital"] or pop >= 300000,
                "x": import_coord(y, profile.size),
                "y": import_coord(x, profile.size),
            }
        )
        record.update(
            status="placed",
            name=name,
            target=[y, x],
            distance_m=round(hypot(row - y, col - x) * profile.metres),
        )
    required = BAY_CITIES if bay else {t["name"] for t in rows if t["capital"]}
    if missing := required - names:
        raise ValueError(f"Missing required towns: {sorted(missing)}")
    return towns, log
