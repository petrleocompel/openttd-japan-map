"""Fetch and build data/towns.csv from official Japanese 2020 Census and municipal data.

Sources (all public, no API keys required):
1. e-Stat 2020 Population Census, Basic Complete Tabulation Table 1-1 (b01_01.xlsx,
   statInfId=000032142402, published 2021-11-30, Statistics Bureau of Japan / MIC).
   Provides official 5-digit JIS X 0402 municipality codes, Japanese names, area-type
   classification (cleanly separating designated-city totals from wards and legacy 2000
   municipalities), and 2020-10-01 census populations.
2. Code for Fukui `localgovjp` (pinned commit 232edc3ae7b6e58d7cc931df6ee09dc7ce2c2257,
   2026-07-09, CC0 1.0, derived from GSI & J-LIS).
   Provides municipal office WGS84 coordinates, hiragana readings, and the 47 prefectural
   capitals (including Tokyo Metropolitan Government coordinates).

Output CSV schema:
    id,name,name_ja,lon,lat,population,capital
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import math
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

ESTAT_URL = "https://www.e-stat.go.jp/stat-search/file-download?statInfId=000032142402&fileKind=0"
ESTAT_SHA256 = "91ba30c83013cf2f6efb9fcec8c3496be99b77ab0b800f97441648e9108215ab"

LOCALGOVJP_COMMIT = "232edc3ae7b6e58d7cc931df6ee09dc7ce2c2257"
LOCALGOVJP_URL = (
    f"https://raw.githubusercontent.com/code4fukui/localgovjp/{LOCALGOVJP_COMMIT}/localgovjp-utf8.csv"
)
LOCALGOVJP_SHA256 = "95d38f18f6b550a0c01f724cd55408966f2b0f433c1dd66666b4711f58984867"

PREFJP_URL = f"https://raw.githubusercontent.com/code4fukui/localgovjp/{LOCALGOVJP_COMMIT}/prefjp-utf8.csv"
PREFJP_SHA256 = "912b3dcd120038b8ab1a1991134cd8d1ac32b4d51ed6dbe69ae11fbb90e8649a"

# Off-island municipal offices located in another city (Kagoshima City / Ishigaki City).
# Overridden to the primary inhabited island settlement of each municipality so towns
# appear on their actual islands rather than stacked on top of Kagoshima or Ishigaki.
COORD_OVERRIDES: dict[str, tuple[float, float, str]] = {
    # (lon, lat, note)
    "46303": (
        130.303750,
        30.792170,
        "Mishima Village office is in Kagoshima City; placed on Satsuma-Iojima (GeoNames 13156693).",
    ),
    "46304": (
        129.854970,
        29.847200,
        "Toshima Village office is in Kagoshima City; placed on Nakanoshima, Tokara Islands (GeoNames 1849912).",
    ),
    "47381": (
        123.882921,
        24.272420,
        "Taketomi Town office is in Ishigaki City; placed at Ohara, Iriomote Island (main settlement & branch office).",
    ),
}

# Exact base Latin names where kana-level long-vowel collapsing would merge distinct
# kanji-boundary vowels (e.g. 豊+岡 Toyo+oka, 勝+浦 Katsu+ura) or differ from official usage.
NAME_BASE_OVERRIDES: dict[str, str] = {
    "13100": "Tokyo",
    "01642": "Hiroo",
    "09209": "Mooka",
    "12218": "Katsuura",
    "20416": "Toyooka",
    "27220": "Minoh",
    "28209": "Toyooka",
    "30421": "Nachikatsuura",
    "35305": "Suo-Oshima",
    "36301": "Katsuura",
    "42208": "Matsuura",
    "44212": "Bungo-Ono",
    "46213": "Nishinoomote",
    "46217": "Soo",
}

# Sole same-prefecture, same-suffix collision in Japan: both are Esashi-cho in Hokkaido.
EXACT_NAME_OVERRIDES: dict[str, str] = {
    "01361": "Esashi (Hiyama)",  # 江差町 (Hiyama Subprefecture, southern Hokkaido)
    "01514": "Esashi",  # 枝幸町 (Soya Subprefecture, northern Hokkaido; larger pop)
}

DIGRAPHS: dict[str, str] = {
    "きゃ": "kya",
    "きゅ": "kyu",
    "きょ": "kyo",
    "しゃ": "sha",
    "しゅ": "shu",
    "しょ": "sho",
    "ちゃ": "cha",
    "ちゅ": "chu",
    "ちょ": "cho",
    "にゃ": "nya",
    "にゅ": "nyu",
    "にょ": "nyo",
    "ひゃ": "hya",
    "ひゅ": "hyu",
    "ひょ": "hyo",
    "みゃ": "mya",
    "みゅ": "myu",
    "みょ": "myo",
    "りゃ": "rya",
    "りゅ": "ryu",
    "りょ": "ryo",
    "ぎゃ": "gya",
    "ぎゅ": "gyu",
    "ぎょ": "gyo",
    "じゃ": "ja",
    "じゅ": "ju",
    "じょ": "jo",
    "びゃ": "bya",
    "びゅ": "byu",
    "びょ": "byo",
    "ぴゃ": "pya",
    "ぴゅ": "pyu",
    "ぴょ": "pyo",
}

MONOGRAPHS: dict[str, str] = {
    "あ": "a",
    "い": "i",
    "う": "u",
    "え": "e",
    "お": "o",
    "か": "ka",
    "き": "ki",
    "く": "ku",
    "け": "ke",
    "こ": "ko",
    "さ": "sa",
    "し": "shi",
    "す": "su",
    "せ": "se",
    "そ": "so",
    "た": "ta",
    "ち": "chi",
    "つ": "tsu",
    "て": "te",
    "と": "to",
    "な": "na",
    "に": "ni",
    "ぬ": "nu",
    "ね": "ne",
    "の": "no",
    "は": "ha",
    "ひ": "hi",
    "ふ": "fu",
    "へ": "he",
    "ほ": "ho",
    "ま": "ma",
    "み": "mi",
    "む": "mu",
    "め": "me",
    "も": "mo",
    "や": "ya",
    "ゆ": "yu",
    "よ": "yo",
    "ら": "ra",
    "り": "ri",
    "る": "ru",
    "れ": "re",
    "ろ": "ro",
    "わ": "wa",
    "を": "o",
    "ん": "n",
    "が": "ga",
    "ぎ": "gi",
    "ぐ": "gu",
    "げ": "ge",
    "ご": "go",
    "ざ": "za",
    "じ": "ji",
    "ず": "zu",
    "ぜ": "ze",
    "ぞ": "zo",
    "だ": "da",
    "ぢ": "ji",
    "づ": "zu",
    "で": "de",
    "ど": "do",
    "ば": "ba",
    "び": "bi",
    "ぶ": "bu",
    "べ": "be",
    "ぼ": "bo",
    "ぱ": "pa",
    "ぴ": "pi",
    "ぷ": "pu",
    "ぺ": "pe",
    "ぽ": "po",
}

OOXML_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


@dataclass(frozen=True)
class TownRecord:
    code: str
    area_type: str
    pref_code: str
    pref_en: str
    name_ja: str
    base_name: str
    suffix_en: str
    lon: float
    lat: float
    population: int
    capital: int


def fetch_bytes(
    url: str,
    expected_sha256: str,
    cache_path: Path | None,
    verify_checksum: bool = True,
) -> bytes:
    if cache_path is not None and cache_path.is_file():
        data = cache_path.read_bytes()
    else:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "openttd-japan-map/fetch_towns.py"},
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = resp.read()
        if cache_path is not None:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            cache_path.write_bytes(data)

    digest = hashlib.sha256(data).hexdigest()
    if verify_checksum and digest != expected_sha256:
        raise RuntimeError(f"SHA-256 mismatch for {url}: expected {expected_sha256}, got {digest}")
    return data


def strip_municipality_suffix(name_ja: str, kana: str) -> tuple[str, str]:
    if name_ja.endswith("市") and kana.endswith("し"):
        return kana[:-1], "shi"
    if name_ja.endswith("町") and kana.endswith("ちょう"):
        return kana[:-3], "cho"
    if name_ja.endswith("町") and kana.endswith("まち"):
        return kana[:-2], "machi"
    if name_ja.endswith("村") and kana.endswith("むら"):
        return kana[:-2], "mura"
    if name_ja.endswith("村") and kana.endswith("そん"):
        return kana[:-2], "son"
    raise ValueError(f"Unexpected municipality suffix: {name_ja!r} ({kana!r})")


def hiragana_to_hepburn_ascii(kana: str) -> str:
    out: list[str] = []
    i = 0
    n = len(kana)
    while i < n:
        ch = kana[i]
        if ch == "っ":
            if i + 2 <= n and kana[i + 1 : i + 3] in DIGRAPHS:
                nxt = DIGRAPHS[kana[i + 1 : i + 3]]
            elif i + 1 < n and kana[i + 1] in MONOGRAPHS:
                nxt = MONOGRAPHS[kana[i + 1]]
            else:
                nxt = ""
            out.append("t" if nxt.startswith("ch") else (nxt[0] if nxt else ""))
            i += 1
            continue
        if i + 2 <= n and kana[i : i + 2] in DIGRAPHS:
            out.append(DIGRAPHS[kana[i : i + 2]])
            i += 2
            continue
        if ch not in MONOGRAPHS:
            raise ValueError(f"Unsupported kana character {ch!r} in {kana!r}")
        out.append(MONOGRAPHS[ch])
        i += 1

    s = "".join(out)
    # Standard ASCII Modified Hepburn without macrons.
    s = s.replace("ou", "o").replace("oo", "o").replace("uu", "u")
    return s.capitalize()


def parse_estat_b01_01(xlsx_bytes: bytes) -> tuple[dict[str, tuple[str, str, int]], int]:
    """Parse e-Stat 2020 Census Table 1-1.

    Returns:
        (municipalities_by_code, japan_total_population)
        where each entry is (area_type, name_ja, population).
        Only area types 1 (designated cities + Tokyo 23 special wards), 2 (cities),
        and 3 (towns/villages) with numeric positive populations are retained.
    """
    municipalities: dict[str, tuple[str, str, int]] = {}
    japan_total = 0

    with zipfile.ZipFile(io.BytesIO(xlsx_bytes)) as zf:
        sst_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
        sst = [
            "".join(t.text or "" for t in si.findall(".//m:t", OOXML_NS))
            for si in sst_root.findall("m:si", OOXML_NS)
        ]
        sheet_root = ET.fromstring(zf.read("xl/worksheets/sheet1.xml"))

    for row in sheet_root.findall(".//m:sheetData/m:row", OOXML_NS):
        if int(row.attrib["r"]) < 16:
            continue
        vals: dict[str, str] = {}
        for cell in row.findall("m:c", OOXML_NS):
            col = "".join(ch for ch in cell.attrib["r"] if ch.isalpha())
            if col not in ("A", "F", "G", "H"):
                continue
            v = cell.find("m:v", OOXML_NS)
            if v is None or v.text is None:
                continue
            vals[col] = sst[int(v.text)] if cell.attrib.get("t") == "s" else v.text

        code = vals.get("F", "").strip()
        area_type = vals.get("A", "").strip()
        pop_raw = vals.get("H", "").strip()

        if code == "00000" and pop_raw.isdigit():
            japan_total = int(pop_raw)
            continue

        if area_type not in ("1", "2", "3"):
            continue
        if not pop_raw.isdigit():
            # e.g. 07546 Futaba-machi had '-' (0 residents in Oct 2020 census).
            continue

        pop = int(pop_raw)
        if pop <= 0:
            continue

        raw_name = vals["G"].strip()
        name_ja = raw_name.split("_", 1)[1] if "_" in raw_name else raw_name
        if code == "13100":
            name_ja = "東京都特別区部"
        municipalities[code] = (area_type, name_ja, pop)

    return municipalities, japan_total


def parse_localgovjp(csv_bytes: bytes) -> dict[str, dict[str, str]]:
    text = csv_bytes.decode("utf-8-sig")
    out: dict[str, dict[str, str]] = {}
    for row in csv.DictReader(io.StringIO(text)):
        code5 = row["lgcode"].strip().zfill(6)[:5]
        out[code5] = row
    return out


def parse_prefjp(csv_bytes: bytes) -> dict[str, dict[str, str]]:
    text = csv_bytes.decode("utf-8-sig")
    out: dict[str, dict[str, str]] = {}
    for row in csv.DictReader(io.StringIO(text)):
        pid = row["pid"].strip().zfill(2)
        out[pid] = row
    return out


def disambiguate_names(records: list[TownRecord]) -> dict[str, str]:
    """Assign unique ASCII Latin names (<= 31 bytes) to all municipalities."""
    by_base: dict[str, list[TownRecord]] = defaultdict(list)
    for rec in records:
        by_base[rec.base_name].append(rec)

    resolved: dict[str, str] = {}
    for base, group in by_base.items():
        if len(group) == 1:
            rec = group[0]
            resolved[rec.code] = EXACT_NAME_OVERRIDES.get(rec.code, base)
            continue

        # Sort so prefectural capitals, then designated cities, then regular cities,
        # then largest population keep the plain base name.
        ordered = sorted(
            group,
            key=lambda r: (
                -r.capital,
                0 if r.area_type == "1" else (1 if r.area_type == "2" else 2),
                -r.population,
                r.code,
            ),
        )

        # Count how many entries in this collision group share each prefecture.
        pref_counts: dict[str, int] = defaultdict(int)
        for r in ordered:
            pref_counts[r.pref_en] += 1

        primary = ordered[0]
        resolved[primary.code] = EXACT_NAME_OVERRIDES.get(primary.code, base)

        for r in ordered[1:]:
            if r.code in EXACT_NAME_OVERRIDES:
                resolved[r.code] = EXACT_NAME_OVERRIDES[r.code]
            elif r.pref_en == primary.pref_en:
                resolved[r.code] = f"{base}-{r.suffix_en}"
            elif pref_counts[r.pref_en] > 1:
                # Multiple collisions in the same non-primary prefecture (e.g. Fuchu-shi & Fuchu-cho in Hiroshima).
                same_pref = [x for x in ordered[1:] if x.pref_en == r.pref_en]
                same_pref.sort(key=lambda x: (0 if x.area_type in ("1", "2") else 1, -x.population, x.code))
                if r.code == same_pref[0].code:
                    resolved[r.code] = f"{base} ({r.pref_en})"
                else:
                    resolved[r.code] = f"{base}-{r.suffix_en} ({r.pref_en})"
            else:
                resolved[r.code] = f"{base} ({r.pref_en})"

    return resolved


def validate_output(rows: list[dict[str, object]], expected_japan_pop: int) -> None:
    if not rows:
        raise AssertionError("No rows generated.")

    ids = [str(r["id"]) for r in rows]
    names = [str(r["name"]) for r in rows]
    if len(ids) != len(set(ids)):
        raise AssertionError("Duplicate municipality IDs found.")
    if len(names) != len(set(names)):
        seen: set[str] = set()
        dups = [n for n in names if n in seen or seen.add(n)]  # type: ignore[func-returns-value]
        raise AssertionError(f"Duplicate Latin names found: {dups[:10]}")

    capitals = [r for r in rows if r["capital"] == 1]
    if len(capitals) != 47:
        raise AssertionError(f"Expected exactly 47 capitals, got {len(capitals)}.")

    cap_prefs = {str(r["id"])[:2] for r in capitals}
    if len(cap_prefs) != 47:
        raise AssertionError(f"Expected 1 capital per prefecture, got {len(cap_prefs)} prefectures.")

    total_pop = sum(int(r["population"]) for r in rows)
    if total_pop != expected_japan_pop:
        raise AssertionError(
            f"Population sum mismatch: got {total_pop:,}, expected {expected_japan_pop:,}."
        )

    for r in rows:
        name = str(r["name"])
        if not name.isascii():
            raise AssertionError(f"Non-ASCII Latin name: {r}")
        if len(name.encode("utf-8")) > 31:
            raise AssertionError(f"Name exceeds OpenTTD 31-byte limit: {name!r} ({len(name)})")
        lon, lat = float(r["lon"]), float(r["lat"])
        if not (122.0 <= lon <= 154.0 and 20.0 <= lat <= 46.0):
            raise AssertionError(f"Out-of-bounds coordinates for {r}")
        if int(r["population"]) <= 0:
            raise AssertionError(f"Non-positive population for {r}")
        if r["capital"] not in (0, 1):
            raise AssertionError(f"Invalid capital flag for {r}")

    by_name = {str(r["name"]): r for r in rows}
    for required in ("Tokyo", "Yokohama", "Kawasaki", "Chiba", "Naha", "Yonaguni"):
        if required not in by_name:
            raise AssertionError(f"Required municipality missing: {required}")

    # Verify Tokyo Bay cluster sanity (Tokyo, Yokohama, Kawasaki, Chiba all within 45 km of Tokyo).
    t_lon, t_lat = float(by_name["Tokyo"]["lon"]), float(by_name["Tokyo"]["lat"])
    for bay_city in ("Yokohama", "Kawasaki", "Chiba"):
        c_lon, c_lat = float(by_name[bay_city]["lon"]), float(by_name[bay_city]["lat"])
        dist_km = _haversine_km(t_lat, t_lon, c_lat, c_lon)
        if not (10.0 <= dist_km <= 50.0):
            raise AssertionError(f"{bay_city} distance from Tokyo unexpected: {dist_km:.1f} km")

    okinawa = [r for r in rows if str(r["id"]).startswith("47")]
    if len(okinawa) < 40:
        raise AssertionError(f"Expected >= 40 Okinawa municipalities, got {len(okinawa)}")


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2.0 * r * math.asin(math.sqrt(a))


def build_towns(
    output_path: Path,
    cache_dir: Path | None = None,
    verify_checksum: bool = True,
) -> list[dict[str, object]]:
    estat_bytes = fetch_bytes(
        ESTAT_URL,
        ESTAT_SHA256,
        cache_dir / "b01_01.xlsx" if cache_dir else None,
        verify_checksum=verify_checksum,
    )
    lg_bytes = fetch_bytes(
        LOCALGOVJP_URL,
        LOCALGOVJP_SHA256,
        cache_dir / "localgovjp-utf8.csv" if cache_dir else None,
        verify_checksum=verify_checksum,
    )
    pref_bytes = fetch_bytes(
        PREFJP_URL,
        PREFJP_SHA256,
        cache_dir / "prefjp-utf8.csv" if cache_dir else None,
        verify_checksum=verify_checksum,
    )

    estat_munis, japan_total = parse_estat_b01_01(estat_bytes)
    lg_map = parse_localgovjp(lg_bytes)
    pref_map = parse_prefjp(pref_bytes)

    # Identify the exact 5-digit JIS code for each of the 47 prefectural capitals.
    capital_codes: set[str] = set()
    for pid, pr in pref_map.items():
        if pid == "13":
            capital_codes.add("13100")
            continue
        cap_ja = pr["capital"].strip()
        matches = [
            code
            for code, (_, name_ja, _) in estat_munis.items()
            if code.startswith(pid) and name_ja == cap_ja
        ]
        if len(matches) != 1:
            raise RuntimeError(f"Expected 1 capital match for prefecture {pid} ({cap_ja}), got {matches}")
        capital_codes.add(matches[0])

    records: list[TownRecord] = []
    for code, (area_type, name_ja, pop) in sorted(estat_munis.items()):
        pid = code[:2]
        pref_en = pref_map[pid]["pref_en"].strip()

        if code == "13100":
            lat = float(pref_map["13"]["lat"])
            lon = float(pref_map["13"]["lng"])
            base_name = "Tokyo"
            suffix_en = ""
        else:
            if code not in lg_map:
                raise RuntimeError(f"Municipality {code} ({name_ja}) missing from localgovjp.")
            lg_row = lg_map[code]
            if code in COORD_OVERRIDES:
                lon, lat, _ = COORD_OVERRIDES[code]
            else:
                lat = float(lg_row["lat"])
                lon = float(lg_row["lng"])
            root_kana, suffix_en = strip_municipality_suffix(name_ja, lg_row["citykana"].strip())
            base_name = NAME_BASE_OVERRIDES.get(code) or hiragana_to_hepburn_ascii(root_kana)

        records.append(
            TownRecord(
                code=code,
                area_type=area_type,
                pref_code=pid,
                pref_en=pref_en,
                name_ja=name_ja,
                base_name=base_name,
                suffix_en=suffix_en,
                lon=lon,
                lat=lat,
                population=pop,
                capital=1 if code in capital_codes else 0,
            )
        )

    final_names = disambiguate_names(records)

    rows: list[dict[str, object]] = [
        {
            "id": r.code,
            "name": final_names[r.code],
            "name_ja": r.name_ja,
            "lon": f"{r.lon:.6f}",
            "lat": f"{r.lat:.6f}",
            "population": r.population,
            "capital": r.capital,
        }
        for r in sorted(records, key=lambda x: (-x.population, x.code))
    ]

    validate_output(rows, expected_japan_pop=japan_total)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["id", "name", "name_ja", "lon", "lat", "population", "capital"],
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(rows)

    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build data/towns.csv from e-Stat 2020 Census and Code for Fukui localgovjp."
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("data/towns.csv"),
        help="Output CSV path (default: data/towns.csv)",
    )
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=None,
        help="Optional directory to cache downloaded upstream files.",
    )
    parser.add_argument(
        "--skip-checksum",
        action="store_true",
        help="Skip SHA-256 verification of downloaded upstream files.",
    )
    args = parser.parse_args(argv)

    rows = build_towns(
        output_path=args.output,
        cache_dir=args.cache_dir,
        verify_checksum=not args.skip_checksum,
    )
    total_pop = sum(int(r["population"]) for r in rows)
    capitals = sum(int(r["capital"]) for r in rows)
    print(
        f"Wrote {len(rows)} municipalities ({capitals} capitals, total pop {total_pop:,}) to {args.output}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
