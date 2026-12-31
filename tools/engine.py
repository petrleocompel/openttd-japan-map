"""Build pristine readers and a headless scenario exporter. No game install is changed."""

import argparse
import hashlib
import shutil
import subprocess
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache/engines"
SOURCES = {
    "vanilla": (
        "OpenTTD/OpenTTD",
        "16.0",
        "99f0832d6f748a9e3cb1a47b0dbfc5f643e37bf50e5fa74316c88d4cad305f0b",
    ),
    "jgr": (
        "JGRennison/OpenTTD-patches",
        "jgrpp-0.74.0",
        "36267806e2942c8488275a0ddec09f53f4dd7ba366604e8fb16a10426da99017",
    ),
}
GFX = "https://cdn.openttd.org/opengfx-releases/8.0/opengfx-8.0-all.zip"
GFX_SHA = "43a0c1dabf39cb865394f3a6cc36d4da5c10ecfaaf55652043104806810903be"


def fetch(url, name, sha):
    dest = CACHE / name
    if not dest.exists():
        tmp = dest.with_suffix(".part")
        subprocess.run(["curl", "-fsSL", "--retry", "4", url, "-o", tmp], check=True)
        tmp.replace(dest)
    with dest.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != sha:
            raise ValueError(f"Unexpected checksum for {dest}")
    return dest


def replace_once(text, anchor, code):
    if text.count(anchor) != 1:
        raise ValueError(f"Unexpected upstream code around {anchor}")
    return text.replace(anchor, code + anchor)


def patch(src):
    # The command-line editor skips the new-game NewGRF reset on heightmap import.
    main = src / "src/openttd.cpp"
    main.write_text(
        replace_once(
            main.read_text(),
            "\t\t\tGenerateWorld(GWM_HEIGHTMAP,",
            "\t\t\tResetGRFConfig(true);\n",
        )
    )
    world = src / "src/genworld.cpp"
    driver = src / "src/video/null_v.cpp"
    world.write_text(
        replace_once(
            replace_once(
                world.read_text(), '#include "safeguards.h"', '#include "water_map.h"\n#include <fstream>\n'
            ),
            "\t\t/* These are probably pointless",
            """
        if (GenWorldInfo::mode == GWM_HEIGHTMAP && _game_mode == GameMode::Editor) {
            if (const char *towns = std::getenv("JAPAN_TOWNS")) {
                if (!landscape_generated) throw std::runtime_error("heightmap failed");
                if (const char *water = std::getenv("JAPAN_WATER")) {
                    std::ifstream input(water);
                    if (!input) throw std::runtime_error("missing inland water");
                    uint x, y, count = 0;
                    while (input >> x >> y) {
                        if (x >= Map::MaxX() || y >= Map::MaxY()) throw std::runtime_error("bad water tile");
                        const TileIndex t = TileXY(x, y);
                        if (!IsTileType(t, TileType::Clear) || !IsTileFlat(t)) continue;
                        MakeRiver(t, Random());
                        count++;
                    }
                    fmt::print("JAPAN_WATER {}\\n", count);
                }
                _file_to_saveload.name = towns;
                LoadTownData();
                {
                    AutoRestoreBackup mode(_game_mode, GameMode::Normal);
                    GenerateIndustries();
                }
                GenerateObjects();
                GenerateTrees();
            }
        }
""",
        )
    )
    code = replace_once(
        driver.read_text(),
        '#include "../safeguards.h"',
        """
#include "../town.h"
#include "../newgrf_config.h"
#include "../industry.h"
#include "../openttd.h"
#include "../company_base.h"
""",
    )
    if src.name == "jgr":
        code = '#include "../stdafx.h"\n#include "../date_func.h"\n' + code
        year = "CalTime::CurYear().base()"
    else:
        year = "TimerGameCalendar::year.base()"
    # Inspect the live world after the normal engine loop, before shutdown.
    driver.write_text(
        replace_once(
            code,
            "\t/* If requested, make a save",
            """
    if (std::getenv("JAPAN_REPORT")) {
        fmt::print("JAPAN_MAP {} {} {} {} {} {}\\n", Map::SizeX(), Map::SizeY(),
                Industry::GetNumItems(), JAPAN_YEAR, Company::GetNumItems(), _game_mode == GameMode::Editor ? "editor" : "game");
        for (const auto &grf : _grfconfig) {
            if (grf->status != GRFStatus::Activated) throw std::runtime_error("inactive NewGRF");
            fmt::print("JAPAN_GRF {}\\n", grf->filename);
        }
        for (const Town *t : Town::Iterate()) {
            fmt::print("JAPAN_TOWN {} {} {} {}\\n", TileX(t->xy), TileY(t->xy), t->cache.population, std::string_view(t->name));
        }
        if (const char *file = std::getenv("JAPAN_SAVE")) {
            if (SaveOrLoad(file, SaveLoadOperation::Save, DetailedFileType::GameFile, Subdirectory::None, false) != SaveLoadResult::Ok) {
                throw std::runtime_error("save failed");
            }
        }
    }
""".replace("JAPAN_YEAR", year),
        )
    )


def build(name, jobs):
    repo, tag, digest = SOURCES[name]
    CACHE.mkdir(parents=True, exist_ok=True)
    archive = fetch(f"https://codeload.github.com/{repo}/tar.gz/refs/tags/{tag}", name + ".tar.gz", digest)
    gfx = fetch(GFX, "opengfx.zip", GFX_SHA)
    src, out = CACHE / name, CACHE / f"{name}-build"
    with tarfile.open(archive) as tar:
        prefix = tar.getnames()[0].split("/")[0]
        if not (src / "CMakeLists.txt").exists():
            tar.extractall(CACHE, filter="data")
            (CACHE / prefix).rename(src)
        else:
            for leaf in ("src/openttd.cpp", "src/genworld.cpp", "src/video/null_v.cpp"):
                (src / leaf).write_bytes(tar.extractfile(f"{prefix}/{leaf}").read())
    subprocess.run(
        [
            "cmake",
            "-S",
            src,
            "-B",
            out,
            "-G",
            "Ninja",
            "-DCMAKE_BUILD_TYPE=Release",
            "-DOPTION_DEDICATED=ON",
            "-DOPTION_USE_ASSERTS=OFF",
        ],
        check=True,
    )
    with zipfile.ZipFile(gfx) as z:
        z.extract("opengfx-8.0.tar", out / "baseset")
    compile_cmd = ["cmake", "--build", out, "--target", "openttd", "-j", str(jobs)]
    subprocess.run(compile_cmd, check=True)
    shutil.copy2(out / "openttd", out / "stock")
    patch(src)
    subprocess.run(compile_cmd, check=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("engine", choices=[*SOURCES, "all"])
    cli.add_argument("-j", type=int, default=6)
    args = cli.parse_args()
    for engine in SOURCES if args.engine == "all" else [args.engine]:
        build(engine, args.j)
