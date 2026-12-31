"""Build a playable Japan map from the pinned input data."""

import argparse
import json
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
from PIL import Image

from .maps import PROFILES, ROOT, place, read_towns
from .preview import preview
from .scenario import export


def build(key, engine, terrain, rows, out, inland):
    profile = PROFILES[key]
    stem = f"japan-{key}-{engine}"
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        folder = Path(tmp)
        towns, log = place(terrain, profile, rows)
        print(f"{stem}: exporting {len(towns)} towns", flush=True)
        for file, value in [("towns", towns), ("placement", log)]:
            (folder / f"{file}.json").write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
        Image.fromarray(terrain).save(folder / "heightmap.png")
        for t in towns:
            y, x = (int(t[k] * (profile.size - 1)) for k in ("x", "y"))
            inland[y - 1 : y + 2, x - 1 : x + 2] = False
        # The editor reserves the outermost tile ring as void.
        inland[[0, -1], :] = False
        inland[:, [0, -1]] = False
        Image.fromarray(inland).save(folder / "inland.png")
        info = export(folder, engine, profile, terrain, towns, inland)
        (folder / "Japan.scn").rename(folder / (stem + ".scn"))
        terrain[inland] = 0
        preview(terrain, profile, towns, info).save(folder / "preview.png")
        game = "OpenTTD 16.0" if engine == "vanilla" else "JGRPP 0.74.0"
        (folder / "README.txt").write_text(f"""Japan / {key.upper()} / {game}

Copy {stem}.scn to the scenario directory, then choose Play Scenario.
Start year 1950, temperate climate, modern settlement data. No NewGRF required.
To edit from scratch, import heightmap.png in the scenario editor at
{profile.size} x {profile.size}, maximum height {profile.height}, clockwise rotation,
no random rivers, minimum town distance 10 and Better Roads. Use Found town >
Load from file to load towns.json. Industries, trees and inland water are in the scenario.
inland.png shows candidate river and lake tiles before slope filtering.
See placement.json for selection and verification.json for actual populations.
Data sources and credits are in terrain.md and towns.md.
""")
        target = out / (stem + ".zip")
        with ZipFile(folder / "bundle.tmp", "w", compression=ZIP_DEFLATED) as package:
            for file in sorted(folder.glob("*")):
                if file.suffix != ".tmp":
                    package.write(file, file.name)
            for doc in ("towns.md", "terrain.md", "dem_sources.json", "dem_checksums.json"):
                package.write(ROOT / "data" / doc, doc)
        (folder / "bundle.tmp").replace(target)
        print(f"{target}: {info['industries']} industries, stock save and reload OK", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=PROFILES)
    parser.add_argument("--engine", choices=["vanilla", "jgr", "both"])
    parser.add_argument("--out", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    p = PROFILES[args.profile]
    engine = args.engine or ("jgr" if p.size > 4096 else "vanilla")
    if p.size > 4096 and engine != "jgr":
        parser.error("Maps larger than 4096 require JGRPP")
    from .terrain import render

    rows = read_towns()
    inland = np.zeros((p.size, p.size), dtype=bool)
    terrain = render(p.size, p.crs, p.bounds, ROOT / ".cache/dem", inland=inland)
    args.out.mkdir(exist_ok=True, parents=True)
    for name in ["vanilla", "jgr"] if engine == "both" else [engine]:
        build(
            args.profile,
            name,
            terrain.copy() if engine == "both" else terrain,
            rows,
            args.out.resolve(),
            inland,
        )


if __name__ == "__main__":
    main()
