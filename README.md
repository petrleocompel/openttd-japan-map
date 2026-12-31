# Japan for OpenTTD

**English** · [Čeština](README.cs.md)

Build a transport network across Japan in **OpenTTD 16.0** or **JGR Patch Pack 0.74.0**. Start in 1950 in a temperate climate, with towns based on Japan’s 2020 census. You decide where to lay tracks, build long-distance roads and connect the islands.

[Download scenarios](https://github.com/petrleocompel/openttd-japan-map/releases/latest) · [View the full map](docs/japan-4k.png) · [GitHub Actions](https://github.com/petrleocompel/openttd-japan-map/actions/workflows/maps.yml)

![Otsu on Lake Biwa and nearby Kyoto on the counterclockwise 4K map with Japan Set](docs/screenshots/otsu-ccw.png)

*Otsu and Kyoto on the 4K map with Japan Set, rotated counterclockwise. [Compare both orientations](#screenshots)*

## How to play

1. Choose a map size, graphics set and orientation below. **CW** rotates the map 45° clockwise from north up. **CCW** rotates it 45° counterclockwise. The two views differ by 90° in the game.
2. Extract the `.scn` file into the `scenario` folder in your OpenTTD user directory. Start the game and select **Play Scenario**.
3. For the graphics shown in the screenshots, choose **Japan Set**. If the scenario lists missing files, select **Find missing content online** and download all three NewGRFs. The base scenarios require no add-ons.

| Map | Game | Towns | Base CW | Base CCW | Japan Set CW | Japan Set CCW |
|---|---|---:|---|---|---|---|
| 1K | OpenTTD | 414 | [CW](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-1k-vanilla.zip) | [CCW](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-1k-vanilla-ccw.zip) | [CW · JP](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-1k-vanilla-japan-set.zip) | [CCW · JP](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-1k-vanilla-ccw-japan-set.zip) |
| 2K | OpenTTD | 922 | [CW](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-2k-vanilla.zip) | [CCW](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-2k-vanilla-ccw.zip) | [CW · JP](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-2k-vanilla-japan-set.zip) | [CCW · JP](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-2k-vanilla-ccw-japan-set.zip) |
| 4K | OpenTTD | 1,495 | [CW](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-4k-vanilla.zip) | [CCW](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-4k-vanilla-ccw.zip) | [CW · JP](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-4k-vanilla-japan-set.zip) | [CCW · JP](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-4k-vanilla-ccw-japan-set.zip) |
| 8K | JGRPP | 1,696 | [CW](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-8k-jgr.zip) | [CCW](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-8k-jgr-ccw.zip) | [CW · JP](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-8k-jgr-japan-set.zip) | [CCW · JP](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-8k-jgr-ccw-japan-set.zip) |
| 16K | JGRPP | 1,718 | [CW](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-16k-jgr.zip) | [CCW](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-16k-jgr-ccw.zip) | [CW · JP](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-16k-jgr-japan-set.zip) | [CCW · JP](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-16k-jgr-ccw-japan-set.zip) |
| 4K · Vpravo (CW) | 4K · Vlevo (CCW) |

The maps range from 1,024 × 1,024 to 16,384 × 16,384 tiles. The largest map for standard OpenTTD is 4K. JGRPP supports up to 16K. Each national map covers a 2,500 km square from Hokkaido to the Ryukyu Islands. Remote islands outside that area, such as Minamitorishima, are omitted.

## Finding a town

Search the in-game **Town directory** using Latin characters. For example, enter **Otsu** to find 大津市 on Lake Biwa. Each ZIP includes `town-index.csv`, an alphabetical list of in-game and Japanese names, X and Y coordinates for the selected orientation, and in-game populations. The overview in `preview.png` always shows north at the top and labels only selected towns.

Every national map includes all 47 prefectural capitals. The generator considers every municipality regardless of population. On smaller maps, it skips towns when it cannot find a suitable site on land close to the original location and far enough from neighboring towns. All 1,718 municipalities in the dataset fit on the 16K map.

## Screenshots

These screenshots were taken in OpenTTD 16.0 with OpenGFX 8.0. The Japan Set scenarios use three NewGRFs by stevenh and dandan. OpenTTD’s online catalog offers [JapanSet Landscape 3.2](https://bananas.openttd.org/package/newgrf/52453200), [Japanese Trees 3.0](https://bananas.openttd.org/package/newgrf/52453300) and [Japanese Buildings 3.1](https://bananas.openttd.org/package/newgrf/52453400). The game generates a separate street and building layout for each orientation.

| 4K · Clockwise (CW) | 4K · Counterclockwise (CCW) |
|---|---|
| **Otsu and Kyoto** | **Otsu and Kyoto** |
| ![Otsu and Kyoto, clockwise](docs/screenshots/otsu.png) | ![Otsu and Kyoto, counterclockwise](docs/screenshots/otsu-ccw.png) |
| **Tokyo Bay** | **Tokyo Bay** |
| ![Tokyo Bay, clockwise](docs/screenshots/tokyo.png) | ![Tokyo Bay, counterclockwise](docs/screenshots/tokyo-ccw.png) |
| **Hiroshima** | **Hiroshima** |
| ![Hiroshima, clockwise](docs/screenshots/hiroshima.png) | ![Hiroshima, counterclockwise](docs/screenshots/hiroshima-ccw.png) |
| **Matsumoto** | **Matsumoto** |
| ![Matsumoto, clockwise](docs/screenshots/matsumoto.png) | ![Matsumoto, counterclockwise](docs/screenshots/matsumoto-ccw.png) |
| **Hakodate** | **Hakodate** |
| ![Hakodate, clockwise](docs/screenshots/hakodate.png) | ![Hakodate, counterclockwise](docs/screenshots/hakodate-ccw.png) |

### Yokohama in the Tokyo Bay scenario

![Yokohama on the counterclockwise Tokyo Bay map with Japan Set](docs/screenshots/yokohama.png)

The regional Tokyo Bay map covers 100 × 100 km on 512 × 512 tiles and includes 110 towns. Download the `tokyo-vanilla` or `tokyo-jgr` artifact from a successful GitHub Actions run. Each contains the clockwise base scenario and the counterclockwise Japan Set scenario.

## Building from source

Run the commands below from the repository root. The generator requires Python 3.12 or later. To build the editor, install a C++20 compiler, CMake, Ninja, curl and the development libraries for PNG, LZO, LZMA and Zstandard. See the [setup action](.github/actions/setup/action.yml) for the Ubuntu package list. On macOS, use Xcode or Command Line Tools and install the libraries with Homebrew.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test]'
python tools/engine.py all
python -m japanmap tokyo --engine both
python -m japanmap 4k --ccw --japan-set
```

Use `--ccw` and `--japan-set` separately or together. With neither flag, the generator builds the clockwise base scenario. The first Japan Set build downloads the three NewGRF packages from BaNaNaS, verifies their checksums and caches them locally.

To build a single engine, replace `all` with `vanilla` or `jgr`. Use `-j 4` to limit compilation to four parallel jobs. The generator writes verified ZIPs to `dist/` and caches public input files in `.cache/`. The full geodata download is about 237 MB. Subsequent builds verify the SHA-256 checksums before reusing cached files.

The following commands build and verify all 20 national scenarios, run the tests and lint the code with Ruff.

```sh
for size in 1k 2k 4k 8k 16k; do
  python -m japanmap "$size" || exit 1
  python -m japanmap "$size" --ccw || exit 1
  python -m japanmap "$size" --japan-set || exit 1
  python -m japanmap "$size" --ccw --japan-set || exit 1
done
python tools/verify_packages.py
python -m pytest -q
ruff check japanmap tests tools
```

For 16K builds, we recommend at least 16 GB of RAM. In a local test on Apple Silicon with cached data, generating and verifying one 16K map took about 94 seconds. Peak resident memory for a single process was about 6.6 GiB. The generator and game engine run concurrently for part of the build. Memory and CPU use during gameplay depend on the transport network you build.

## How verification works

The [engine build script](tools/engine.py) downloads the game source archives and OpenGFX, verifies their checksums and builds an unmodified game executable. It then patches a local copy of the editor to import towns and inland water and save the scenario in batch mode. Your installed game stays untouched. The ZIPs contain neither game executables nor NewGRF packages.

Before packaging, the unmodified game opens the scenario, runs 160 iterations of the game loop and saves the game. A verification build reloads the save and checks the map dimensions, year, company count, industries, active NewGRFs, town names, populations and coordinates. The build fails if a town is missing, moves across water or lands more than four tiles from its target along either axis. These checks do not cover the long-term economy or manual construction of a transport network.

Each ZIP also includes a preview, a PNG heightmap for the editor, town data in JSON, a mask of potential inland water tiles, import settings and source documentation. The file `placement.json` records the selection result and any displacement for each municipality, using row and column coordinates. The file `verification.json` lists the towns in the editor and after reloading the saved game.

## Data sources and limitations

- [Terrain and water data](data/terrain.md) (in Czech) come from Copernicus GLO-90 and geoBoundaries. The 90 m elevation data cover even the 16K map, where each tile spans about 153 m. A water mask defines sea level. The generator places inland water only on flat, unoccupied tiles, so narrow or steep river sections may have gaps.
- The [town dataset](data/towns.md) (in Czech) uses e-Stat census data and the coordinates of municipal offices. Tokyo represents the 23 special wards. Town sizes scale with the map. Prefectural capitals and selected island communities take priority. Run `python tools/fetch_towns.py` to rebuild the dataset.
- To check the Japanese map tile layers, the locations of three cities and the Tokyo–Nagoya–Osaka road corridor, optionally run `python -m japanmap.check_local --tiles "$TILES_URL" --nominatim "$NOMINATIM_URL" --osrm "$OSRM_URL"`. The command does not store service addresses. CI runs independently of these services.

## GitHub Actions

The [workflow](.github/workflows/maps.yml) tests both engines on the Tokyo Bay map for each pull request. A manual run builds all 20 national scenarios without publishing a release. On pushes to `main`, semantic-release uses Conventional Commits to determine the next version. A `fix:` commit increments the patch version, `feat:` increments the minor version, and `feat!:` or a `BREAKING CHANGE:` footer increments the major version. Changes with only `docs:` commits do not trigger a release.

Once all 20 scenarios pass verification, semantic-release creates a `vX.Y.Z` tag and publishes a GitHub Release with release notes, 20 ZIP files and `SHA256SUMS`. The first release starts at 1.0.0. Publishing uses the built-in GitHub token.
