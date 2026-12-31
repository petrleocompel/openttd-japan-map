"""Check the release archives as downloaded from the matrix and write SHA256SUMS."""

import csv
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile

DIST = Path(__file__).resolve().parents[1] / "dist"


def verify(path, size, engine, *, ccw=False, japan=False):
    with ZipFile(path) as archive:
        if broken := archive.testzip():
            raise ValueError(f"{path}: broken ZIP member {broken}")
        for member in [
            path.stem + ".scn",
            "heightmap.png",
            "inland.png",
            "preview.png",
            "README.txt",
            "towns.md",
            "terrain.md",
            "dem_sources.json",
            "dem_checksums.json",
        ]:
            if archive.getinfo(member).file_size == 0:
                raise ValueError(f"{path}: empty {member}")
        report = json.loads(archive.read("verification.json"))
        if report["rotation"] != ("ccw" if ccw else "cw"):
            raise ValueError(f"{path}: wrong rotation")
        expected = ["jpland.grf", "jptrees.grf", "jpbuild.grf"] if japan else []
        if any(name.endswith((".tar", ".grf")) for name in archive.namelist()):
            raise ValueError(f"{path}: NewGRF files must be obtained through the game")
        towns = {t["name"] for t in json.loads(archive.read("towns.json"))}
        placement = json.loads(archive.read("placement.json"))
        selected = {t["name"] for t in placement if t["status"] == "placed"}
        if report["engine"] != engine or not towns or selected != towns:
            raise ValueError(f"{path}: incorrect engine or town list")
        index = csv.DictReader(io.StringIO(archive.read("town-index.csv").decode("utf-8-sig")))
        coords = {row["name"]: (int(row["x"]), int(row["y"])) for row in index}
        if coords.keys() != towns or (size >= 1024 and "Otsu" not in towns):
            raise ValueError(f"{path}: incomplete town index")
        for stage, companies in [("editor", 0), ("reloaded", 1)]:
            info = report[stage]
            if info["newgrfs"] != expected:
                raise ValueError(f"{path}: wrong NewGRFs in {stage}")
            if any(coords[name] != (t["x"], t["y"]) for name, t in info["towns"].items()):
                raise ValueError(f"{path}: incorrect town coordinates in {stage}")
            if (info["width"], info["height"], info["companies"], info["year"]) != (
                size,
                size,
                companies,
                1950,
            ):
                raise ValueError(f"{path}: unexpected {stage} settings")
            if info["towns"].keys() != towns or not info["industries"]:
                raise ValueError(f"{path}: missing towns or industries in {stage}")
        if not report["editor"]["inland_tiles"]:
            raise ValueError(f"{path}: inland water missing")
    print(f"{path.name}: {len(towns)} towns, {info['industries']} industries")
    with path.open("rb") as fp:
        return hashlib.file_digest(fp, "sha256").hexdigest()


def main():
    checks = []
    for k in (1, 2, 4, 8, 16):
        engine = "vanilla" if k <= 4 else "jgr"
        for rotation in ("", "-ccw"):
            for graphics in ("", "-japan-set"):
                path = DIST / f"japan-{k}k-{engine}{rotation}{graphics}.zip"
                digest = verify(path, k * 1024, engine, ccw=bool(rotation), japan=bool(graphics))
                checks.append(f"{digest}  {path.name}\n")
    (DIST / "SHA256SUMS").write_text("".join(checks))


if __name__ == "__main__":
    main()
