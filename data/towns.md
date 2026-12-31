# Japonská sídla (`data/towns.csv`)

Referenční tabulka obcí celého Japonska pro generování scénářů OpenTTD a JGR Patch Pack. Obsahuje **1 718 obydlených obcí** napříč všemi **47 prefekturami** (včetně 41 obcí prefektury Okinawa až po Jonaguni), přesně **47 prefekturních center** a nulové dvojí započítání obyvatel (součet populací je přesně **126 146 099**, tedy 100 % oficiálního celostátního výsledku sčítání lidu 2020).

## Rozhraní CSV

Soubor `data/towns.csv` je kódován v UTF-8 (bez BOM) s konci řádků LF, seřazen deterministicky podle `(-population, id)`.

| Sloupec | Typ | Popis |
|---|---|---|
| `id` | `string` (5 číslic) | Oficiální 5místný správní kód obce podle JIS X 0402 / e-Stat (např. `13100` pro Tokio, `14100` pro Jokohamu, `47201` pro Nahu). |
| `name` | `string` (ASCII) | Unikátní název sídla v latince (Modified Hepburn bez makronů, max. 25 znaků — vejde se do limitu 31 znaků v OpenTTD). |
| `name_ja` | `string` (UTF-8) | Oficiální japonský název obce podle sčítání lidu 2020 (pro `13100` uvedeno `東京都特別区部` pro rozlišení od celé metropole `東京都`). |
| `lon` | `float` (WGS84) | Zeměpisná délka ve stupních (6 desetinných míst). |
| `lat` | `float` (WGS84) | Zeměpisná šířka ve stupních (6 desetinných míst). |
| `population` | `int` (`> 0`) | Počet obyvatel podle japonského sčítání lidu k 1. 10. 2020. |
| `capital` | `0` nebo `1` | `1` pro přesně 47 prefekturních center (včetně `13100` Tokyo), `0` pro všechny ostatní obce. |

## Zdroje dat, verze, kontrolní součty a licence

### 1. Populace a správní členění — e-Stat (Sčítání lidu 2020)

- **Poskytovatel:** Statistics Bureau of Japan, Ministry of Internal Affairs and Communications (総務省統計局), portál [e-Stat](https://www.e-stat.go.jp/)
- **Datová sada:** 2020 Population Census — Basic Complete Tabulation on Population and Households, Table 1-1 (`令和2年国勢調査 人口等基本集計 第1-1表`, statistický kód `00200521`, databázová tabulka `statdisp_id=0003445078`, soubor `b01_01.xlsx`)
- **Přímá URL:** `https://www.e-stat.go.jp/stat-search/file-download?statInfId=000032142402&fileKind=0`
- **Datum dat / zveřejnění:** rozhodný okamžik sčítání **2020-10-01**, zveřejněno **2021-11-30**
- **SHA-256 (`b01_01.xlsx`):** `91ba30c83013cf2f6efb9fcec8c3496be99b77ab0b800f97441648e9108215ab`
- **Licence:** [Government of Japan Standard Terms of Use (Version 2.0)](https://www.e-stat.go.jp/en/terms-of-use) — kompatibilní s **CC BY 4.0**. Povoluje volné kopírování, úpravy a komerční i nekomerční šíření při uvedení zdroje a označení provedených úprav.
- **Požadované uvedení zdroje:** *Source: Portal Site of Official Statistics of Japan (e-Stat), 2020 Population Census (Statistics Bureau of Japan), processed for openttd-japan-map.*

### 2. Souřadnice obecních úřadů, čtení v hiraganě a prefekturní centra — `localgovjp`

- **Poskytovatel:** Code for Fukui, repozitář [`code4fukui/localgovjp`](https://github.com/code4fukui/localgovjp) (odvozeno ze zdrojů Geospatial Information Authority of Japan / 国土地理院 a J-LIS / 地方公共団体情報システム機構)
- **Připnutý commit:** `232edc3ae7b6e58d7cc931df6ee09dc7ce2c2257` (datum commitu **2026-07-09**)
- **Přímé URL a kontrolní součty:**
  - `localgovjp-utf8.csv`: `https://raw.githubusercontent.com/code4fukui/localgovjp/232edc3ae7b6e58d7cc931df6ee09dc7ce2c2257/localgovjp-utf8.csv`
    - SHA-256: `95d38f18f6b550a0c01f724cd55408966f2b0f433c1dd66666b4711f58984867`
  - `prefjp-utf8.csv`: `https://raw.githubusercontent.com/code4fukui/localgovjp/232edc3ae7b6e58d7cc931df6ee09dc7ce2c2257/prefjp-utf8.csv`
    - SHA-256: `912b3dcd120038b8ab1a1991134cd8d1ac32b4d51ed6dbe69ae11fbb90e8649a`
- **Licence:** [CC0 1.0 Universal (Public Domain)](https://creativecommons.org/publicdomain/zero/1.0/)

### 3. Doplňkové souřadnice ostrovních obcí se sídlem mimo ostrov — GeoNames / veřejné mapové podklady

Pro dvě ostrovní obce v prefektuře Kagošima, jejichž úřady sídlí fyzicky ve městě Kagošima, jsou použity ostrovní souřadnice z [GeoNames](https://www.geonames.org/) (`JP.zip`, licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)); pro Taketomi (Okinawa) je použito hlavní sídlo a pobočka úřadu Óhara na ostrově Iriomote. Podrobnosti viz níže.

## Metodika zpracování a deduplikace

1. **Výběr obcí bez duplicit měst a městských částí:**
   Tabulka e-Stat `b01_01.xlsx` obsahuje sloupec `地域識別コード` (kód typu území). Skript `tools/fetch_towns.py` ponechává výhradně:
   - `1` — 20 měst určených vládním nařízením (政令指定都市, např. Yokohama `14100`, Kawasaki `14130`, Chiba `12100`, Osaka `27100`) a souhrn 23 zvláštních obvodů Tokia (`13100` `特別区部`, populace `9 733 276`),
   - `2` — ostatní města (`市`, 772 obcí),
   - `3` — městyse a vesnice (`町`/`村`, 925 obydlených obcí).

   Vyloučeny jsou řádky:
   - `a` — celostátní a prefekturní součty (`00000`, `01000`–`47000`),
   - `0` — 175 městských částí (`区`) 20 velkoměst a 23 jednotlivých obvodů Tokia (zamezuje zdvojení měst a jejich částí),
   - `9` — historické obce z roku 2000 před slučováním (`旧：...`).

2. **Tokio a Tokijský záliv:**
   - `13100` (`Tokyo`, `東京都特別区部`, `capital=1`) má souřadnice sídla Tokijské metropolitní vlády v Šindžuku (`139.691704, 35.689521`) a populaci všech 23 zvláštních obvodů (`9 733 276`). Samostatná města v západní části prefektury Tokio (Hačiódži, Tačikawa aj.) zůstávají jako samostatné řádky s vlastní populací bez dvojího započítání.
   - Všechna čtyři klíčová města Tokijského zálivu jsou přítomna se správnými polohami i populacemi:
     - `13100` **Tokyo** (`139.691704, 35.689521`, pop. `9 733 276`, `capital=1`)
     - `14100` **Yokohama** (`139.634903, 35.450195`, pop. `3 777 491`, `capital=1`)
     - `14130` **Kawasaki** (`139.703056, 35.530833`, pop. `1 538 262`, `capital=0`)
     - `12100` **Chiba** (`140.106389, 35.607222`, pop. `974 951`, `capital=1`)

3. **Prefekturní centra (`capital=1`):**
   Určena napojením `prefjp-utf8.csv` na kódy e-Stat (všech 47 prefektur `01`–`47`, přesně 1 centrum na prefekturu, včetně `13100` Tokyo a `47201` Naha).

4. **Opravy souřadnic obecních úřadů sídlících mimo vlastní území (3 případy):**
   - `46303` **Mishima (Kagoshima)** (`三島村`): obecní úřad sídlí v Kagošimě; přesunuto na hlavní obydlený ostrov Sacuma-Iódžima (`130.303750, 30.792170`, GeoNames `13156693`).
   - `46304` **Toshima** (`十島村`): obecní úřad sídlí v Kagošimě; přesunuto na hlavní ostrov Nakanošima v souostroví Tokara (`129.854970, 29.847200`, GeoNames `1849912`).
   - `47381` **Taketomi** (`竹富町`): obecní úřad sídlí v sousedním městě Išigaki; přesunuto do hlavního sídla a pobočky úřadu Óhara na ostrově Iriomote (`123.882921, 24.272420`).

5. **Přepis názvů do latinky a rozlišení shodných názvů:**
   - Základní název vzniká deterministickým přepisem pole `citykana` (hiragana) do ASCII Modified Hepburn bez makronů po odstranění správní přípony (`し`, `ちょう`, `まち`, `むら`, `そん`), s 14 explicitními výjimkami pro hranice kandži (např. `Toyooka`, `Katsuura`, `Matsuura`, `Hiroo`, `Mooka`, `Minoh`, `Suo-Oshima`, `Bungo-Ono`, `Soo`, `Nishinoomote`) a `13100` → `Tokyo`.
   - U skupin obcí se shodným základním názvem si prostý název ponechává primární obec (nejprve prefekturní centrum, pak velké město, město, nejvyšší populace — např. `Yokohama`, `Fukushima`, `Kushiro`, `Fuchu`). Další obce téhož názvu jsou rozlišeny příponou (v téže prefektuře, např. `Kushiro-cho`), prefekturou (v jiné prefektuře, např. `Yokohama (Aomori)`), a u jediné shody prefektury i přípony (`江差町` vs. `枝幸町` na Hokkaidó) podprefekturou (`Esashi (Hiyama)` vs. `Esashi`).

## Známá omezení

- **Vyloučená obec s nulovou populací v roce 2020:** Obec `07546` **Futaba** (`双葉町`, prefektura Fukušima) má ve sčítání lidu 2020 uvedeno `'-'` (0 obyvatel v důsledku evakuace po havárii JE Fukušima; částečný návrat obyvatel začal až v srpnu 2022). Aby měly všechny záznamy kladnou populaci (`population > 0`) pro nelineární škálování ve hře, není v CSV zahrnuta.
- **Severní teritoria (北方領土):** Kódy `01695`–`01700` nejsou součástí sčítání lidu 2020 a v datech nejsou uvedeny.
- **Vzdálené oceánské ostrovy:** Plný dataset obsahuje celé Japonsko včetně ostrovů Ogasawara (`13421`), Izu (`13361`–`13402`) a Daitó (`47357`–`47358`). Ořez na výsledný výřez mapy provádí až generátor jednotlivých mapových profilů.
- **Poloha bodu:** Souřadnice odpovídají budovám obecních úřadů (zpravidla reálná urbanizovaná centra sídel, nikoli geometrické centroidy v horách). Při převodu na rastr OpenTTD je nutné u pobřežních a ostrovních obcí ověřit umístění na pevnině v rozlišení daného profilu.
- **Časová platnost:** Populace i správní hranice odpovídají datu **2020-10-01** (případné pozdější vnitřní změny obvodů velkoměst, např. reorganizace obvodů Hamamacu v roce 2024, souhrny na úrovni obcí nemění).

## Reprodukovatelnost a ověření

Dataset lze kdykoli znovu deterministicky sestavit z veřejných zdrojů pomocí standardní knihovny Pythonu 3 (bez externích balíčků):

```bash
python3 tools/fetch_towns.py
```

Volitelně lze pro opakované běhy použít lokální mezipaměť:

```bash
python3 tools/fetch_towns.py --cache-dir .cache/towns
```

Skript při každém běhu ověřuje SHA-256 kontrolní součty všech vstupních souborů a spouští integrované kontroly výstupu:
- přesně 47 prefekturních center (1 na prefekturu),
- přesná shoda celostátního součtu populace (`126 146 099`),
- unikátnost `id` a `name`, čisté ASCII v `name` s délkou `<= 31` bajtů,
- souřadnice v rozsahu Japonska (`122°–154° E`, `20°–46° N`),
- přítomnost Tokia, Jokohamy, Kawasaki, Čiby, Nahy a Jonaguni i nejméně 40 obcí Okinawy.

Aktuální kontrolní součet vygenerovaného `data/towns.csv`:
- **Řádků dat:** `1 718` (celkem `1 719` řádků včetně hlavičky)
- **SHA-256 (`data/towns.csv`):** `26140ab6a1980e68174d4173942742a5764538f1c78b717db01207c55ac648b7`
