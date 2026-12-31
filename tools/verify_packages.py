"""Check the five release archives as downloaded from the matrix and write SHA256SUMS."""

import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

DIST = Path(__file__).resolve().parents[1] / "dist"


def verify(path, size, engine):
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
        towns = {t["name"] for t in json.loads(archive.read("towns.json"))}
        placement = json.loads(archive.read("placement.json"))
        selected = {t["name"] for t in placement if t["status"] == "placed"}
        if report["engine"] != engine or not towns or selected != towns:
            raise ValueError(f"{path}: incorrect engine or town list")
        for stage, companies in [("editor", 0), ("reloaded", 1)]:
            info = report[stage]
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
        path = DIST / f"japan-{k}k-{engine}.zip"
        checks.append(f"{verify(path, k * 1024, engine)}  {path.name}\n")
    (DIST / "SHA256SUMS").write_text("".join(checks))


if __name__ == "__main__":
    main()
