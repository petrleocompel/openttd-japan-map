import numpy as np
import pytest
from pyproj import Transformer

from japanmap.maps import BAY_CITIES, PROFILES, import_coord, place, read_towns, site
from japanmap.scenario import parse, validate


def test_census():
    rows = read_towns()
    assert len(rows) == len({t["name"] for t in rows}) == 1718
    assert {t["id"][:2] for t in rows if t["capital"]} == {f"{i:02}" for i in range(1, 48)}
    assert sum(t["population"] for t in rows) == 126146099
    assert all(t["name"].isascii() and 0 < len(t["name"]) < 32 for t in rows)
    assert BAY_CITIES | {"Naha", "Yonaguni"} <= {t["name"] for t in rows}


@pytest.mark.parametrize("profile", PROFILES.values())
def test_editor_coordinates(profile):
    size = profile.size
    for pos in (13, size // 2, size - 14):
        assert int(np.float32(import_coord(pos, size)) * np.float32(size - 1)) == pos
    assert profile.pixel(profile.bounds[0], profile.bounds[3]) == (0, 0)


def test_tokyo_axis_order_and_reproducibility():
    profile = PROFILES["tokyo"]
    heights = np.ones((512, 512), dtype=np.uint8)
    rows = read_towns()
    towns, log = place(heights.copy(), profile, rows)
    assert (towns, log) == place(heights.copy(), profile, list(reversed(rows)))
    found = {t["name"]: t for t in towns}
    assert found["Tokyo"]["x"] < found["Yokohama"]["x"]
    assert found["Tokyo"]["y"] < found["Chiba"]["y"]
    assert found["Tokyo"]["population"] > found["Chiba"]["population"]
    assert any(t["status"] == "no room" for t in log)


def test_cannot_move_across_strait():
    terrain = np.ones((64, 64), dtype=np.uint8)
    terrain[:, 30:32] = 0
    assert site(terrain, 32, 28, [(32, 25)], 10, 5) is None
    with pytest.raises(ValueError, match="across water"):
        validate(
            [{"name": "Port", "x": import_coord(32, 64), "y": import_coord(28, 64)}],
            {"Port": {"x": 32, "y": 32, "population": 10}},
            64,
            terrain,
        )


def test_reject_bad_import():
    with pytest.raises(ValueError, match="Town mismatch"):
        validate([{"name": "Tokyo"}], {}, 512, None)
    with pytest.raises(ValueError, match="Incorrect map"):
        parse("JAPAN_MAP 256 256 20 1950 0 editor", 512, "editor")
    with pytest.raises(ValueError, match="Unexpected game"):
        parse("JAPAN_MAP 512 512 20 1950 0 game", 512, "game")


def test_small_island_dry_site():
    profile = PROFILES["1k"]
    p = next(t for t in read_towns() if t["id"] == "13361")
    tr = Transformer.from_crs(4326, profile.crs, always_xy=True)
    y, x = profile.pixel(*tr.transform(p["lon"], p["lat"]))
    heights = np.zeros((1024, 1024), dtype=np.uint8)
    heights[y - 1 : y + 3, x : x + 3] = 28
    coast = heights == 0
    towns, _ = place(heights, profile, [p])
    assert len(towns) == 1
    assert heights[y, x] == 1
    assert np.array_equal(heights == 0, coast)


@pytest.mark.parametrize("ccw", [False, True])
def test_rotation_matches_editor_and_water(ccw):
    from japanmap.maps import game_tile, image_tile
    from japanmap.scenario import config

    p = PROFILES["4k"]
    r, c = 2005, 2325  # Otsu
    x, y = (np.float32(import_coord(i, p.size)) for i in (r, c))
    target = (1 - y, x) if ccw else (x, y)
    tile = tuple(int(pos * (p.size - 1)) for pos in target)
    assert tile == game_tile(r, c, p.size, ccw)
    assert image_tile(*tile, p.size, ccw) == (r, c)
    assert f"heightmap_rotation = {0 if ccw else 1}" in config(p, 20, False, ccw)
    terrain = np.zeros((p.size, p.size), dtype=np.uint8)
    terrain[r, c] = 1
    actual = {"Otsu": {"x": tile[0], "y": tile[1], "population": 100}}
    validate([{"name": "Otsu", "x": x, "y": y}], actual, p.size, terrain, ccw)
    with pytest.raises(ValueError, match="Displaced"):
        validate([{"name": "Otsu", "x": x, "y": y}], actual, p.size, terrain, not ccw)


def test_small_village_and_otsu_are_eligible():
    rows = read_towns()
    village = next(t for t in rows if t["name"] == "Hinoemata")
    assert village["population"] < 1000
    otsu = next(t for t in rows if t["name"] == "Otsu")
    assert otsu["capital"] and otsu["name_ja"] == "大津市"
    towns, _ = place(np.ones((1024, 1024), dtype=np.uint8), PROFILES["1k"], [otsu, village])
    assert {t["name"] for t in towns} == {"Otsu", "Hinoemata"}


def test_newgrfs_must_match_requested_variant():
    plain = "JAPAN_MAP 512 512 40 1950 1 game\n"
    active = plain + "JAPAN_GRF a/jpland.grf\nJAPAN_GRF b/jptrees.grf\nJAPAN_GRF c/jpbuild.grf"
    assert parse(active, 512, "game", japan=True)["newgrfs"] == ["jpland.grf", "jptrees.grf", "jpbuild.grf"]
    for report, japan in ((plain, True), (active, False), (active.split("JAPAN_GRF c")[0], True)):
        with pytest.raises(ValueError, match="active NewGRFs"):
            parse(report, 512, "game", japan=japan)
