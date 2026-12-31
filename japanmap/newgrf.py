"""Install pinned BaNaNaS packages in the build sandbox only."""

import gzip
import hashlib
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .maps import ROOT


@dataclass(frozen=True)
class NewGRF:
    id: str
    md5: str
    directory: str
    file: str
    sha256: str

    def install(self, folder: Path):
        name = f"{self.id}-{self.directory}.tar"
        cache = ROOT / ".cache/newgrf" / name
        cache.parent.mkdir(parents=True, exist_ok=True)
        if cache.exists():
            data = cache.read_bytes()
        else:
            url = f"https://bananas-cdn.openttd.org/newgrf/{self.id}/{self.md5}/{name}.gz"
            data = gzip.decompress(subprocess.check_output(["curl", "-fsSL", "--retry", "4", url]))
        if hashlib.sha256(data).hexdigest() != self.sha256:
            raise ValueError(f"Bad NewGRF checksum: {name}")
        if not cache.exists():
            cache.write_bytes(data)
        (folder / name).write_bytes(data)
        return f"{self.id}|{self.md5.upper()}|{self.directory}/{self.file} =\n"


JAPAN_SET = (
    NewGRF(
        "52453200",
        "a222f0b3bcf0cfe187a7868116a00c49",
        "JapanSet_Landscape-3.2",
        "jpland.grf",
        "5f7c644bedd7114c5ffddf847248183b719e8414c36c40e4c2fc1141fe00dff1",
    ),
    NewGRF(
        "52453300",
        "ef6a4519ad4c18b9b9112b8d7083862d",
        "Japanese_Trees-3.0",
        "jptrees.grf",
        "7e26be8a30229ec6ca302f57c1da1456578bf6ca663d8b42327f8708dcbb63c7",
    ),
    NewGRF(
        "52453400",
        "b2e27b74a3894198a00139cfcf09d011",
        "Japanese_Buildings-3.1",
        "jpbuild.grf",
        "866f97f966b8c167dee70df4caef8c100ec32bee9202df118b06f740f9072893",
    ),
)


def install(work):
    folder = work / "newgrf"
    folder.mkdir()
    return "\n[newgrf]\n" + "".join(grf.install(folder) for grf in JAPAN_SET)
