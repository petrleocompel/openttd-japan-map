"""Export via the editor, then verify a full round trip through an unmodified game."""

import json
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from scipy.ndimage import label

from .maps import ROOT


def config(profile, industries, autosave):
    bits = profile.size.bit_length() - 1
    return f"""[game_creation]
map_x = {bits}
map_y = {bits}
heightmap_height = {profile.height}
heightmap_rotation = 1
starting_year = 1950
amount_of_rivers = 0
custom_industry_number = {industries}

[difficulty]
industry_density = 6

[economy]
town_min_distance = 10
town_layout = 1

[gui]
autosave_on_exit = {str(autosave).lower()}
"""


def parse(stdout, size, mode):
    info, towns, water = None, {}, 0
    for line in stdout.splitlines():
        if line.startswith("JAPAN_WATER "):
            water = int(line.split()[1])
        if line.startswith("JAPAN_MAP "):
            _, width, height, industries, year, companies, state = line.split()
            info = {
                "width": int(width),
                "height": int(height),
                "industries": int(industries),
                "year": int(year),
                "companies": int(companies),
                "state": state,
            }
        elif line.startswith("JAPAN_TOWN "):
            _, x, y, pop, name = line.split(maxsplit=4)
            if name in towns:
                raise ValueError(f"Duplicate town {name}")
            towns[name] = {"x": int(x), "y": int(y), "population": int(pop)}
    if not info or (info["width"], info["height"], info["state"]) != (size, size, mode):
        raise ValueError(f"Incorrect map or load failure: {info}, {stdout[-400:]}")
    if info["year"] != 1950 or not info["industries"] or info["companies"] != int(mode == "game"):
        raise ValueError(f"Unexpected game state: {info}")
    if mode == "editor":
        info["inland_tiles"] = water
    return dict(**info, towns=towns)


def validate(towns, actual, size, heightmap):
    wanted = {t["name"] for t in towns}
    if wanted != actual.keys():
        raise ValueError(f"Town mismatch: {sorted(wanted ^ actual.keys())}")
    for town in towns:
        name = town["name"]
        meta = actual[name]
        r, c = meta["x"], meta["y"]
        target = [int(town[k] * (size - 1)) for k in ("x", "y")]
        if not heightmap[r, c] or max(abs(r - target[0]), abs(c - target[1])) > 4:
            raise ValueError(f"Displaced town: {name} {target} -> {(r, c)}")
        if [r, c] != target:
            # Even a short move may cross a strait.
            local = heightmap[r - 6 : r + 7, c - 6 : c + 7]
            land, _ = label(local != 0)
            if land[6, 6] != land[6 + target[0] - r, 6 + target[1] - c]:
                raise ValueError(f"Town moved across water: {name}")
        if not meta["population"]:
            raise ValueError(f"Empty town: {name}")


def export(folder: Path, engine, profile, heightmap, towns, inland=None):
    binary = ROOT / ".cache/engines" / f"{engine}-build"
    if not (binary / "stock").exists():
        raise FileNotFoundError(f"Run python tools/engine.py {engine} first")
    scenario = folder / "Japan.scn"
    industries = max(15, min(6000, round(np.count_nonzero(heightmap) / 1700)))
    with tempfile.TemporaryDirectory(prefix="japan-") as tmp:
        work = Path(tmp)
        cfg = work / "openttd.cfg"
        water_file = work / "inland.txt"
        with water_file.open("w") as stream:
            if inland is not None:
                np.savetxt(stream, np.argwhere(inland), fmt="%d")

        def run(file, *, edit=False, stock=False):
            cfg.write_text(config(profile, industries, stock))
            args = [
                binary / ("stock" if stock else "openttd"),
                "-c",
                cfg,
                "-X",
                "-x",
                "-s",
                "null",
                "-m",
                "null",
                "-v",
                "null:ticks=160" if stock else "null:ticks=20",
            ]
            env = {k: v for k, v in os.environ.items() if not k.startswith("JAPAN_")}
            if not stock:
                env["JAPAN_REPORT"] = "1"
            if edit:
                args.extend(["-G", "2020", "-t", "1950", "-e"])
                env.update(
                    JAPAN_WATER=str(water_file),
                    JAPAN_TOWNS=str(folder / "towns.json"),
                    JAPAN_SAVE=str(scenario),
                )
            result = subprocess.run(
                [*args, "-g", file],
                cwd=work,
                env=env,
                text=True,
                check=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=3600,
            )
            if result.returncode:
                raise RuntimeError(
                    f"{engine} exited {result.returncode} reading {file}: {result.stdout[-1500:]}"
                )
            if not stock:
                return parse(result.stdout, profile.size, "editor" if edit else "game")

        initial = run(folder / "heightmap.png", edit=True)
        validate(towns, initial["towns"], profile.size, heightmap)
        run(scenario, stock=True)
        saved = work / "save/autosave/exit.sav"
        if not saved.is_file():
            raise RuntimeError(f"{engine} did not create an exit save")
        loaded = run(saved)
        validate(towns, loaded["towns"], profile.size, heightmap)
        for name, info in loaded["towns"].items():
            if any(info[k] != initial["towns"][name][k] for k in ("x", "y")):
                raise ValueError(f"Moved on reload: {name}")
        report = {
            "engine": engine,
            "editor": initial,
            "reloaded": loaded,
            "save_bytes": saved.stat().st_size,
        }
        (folder / "verification.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
        return initial
