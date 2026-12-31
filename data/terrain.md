# Výšková data a generování terénu (`japanmap.terrain`)

Dokumentace zdrojů, licencí, kompromisů a zpracování digitálního modelu terénu pro výškové mapy OpenTTD / JGRPP (Tokijský záliv a celé Japonsko od 1K po 16K).

## Veřejné rozhraní

```python
from pathlib import Path
import japanmap.terrain as terrain

hm = terrain.render(
    size=4096,
    crs="+proj=aeqd +lat_0=34.8 +lon_0=134 +datum=WGS84 +units=m +no_defs",
    bounds=(-1250000.0, -1250000.0, 1250000.0, 1250000.0),
    cache=Path(".cache/dem"),
)
```

- **Výstup**: čtvercové pole `numpy.ndarray` tvaru `(size, size)`, `dtype=uint8`, orientace **sever nahoře** (řádek `0` = sever `bounds[3]`, sloupec `0` = západ `bounds[0]`).
- **Hodnoty**: `0` = moře / odstraněná cizí pevnina, `1..255` = japonská pevnina.
- **Volitelný parametr `inland`**: předání předalokovaného pole `bool` tvaru `(size, size)` vyplní masku vnitrozemských jezer a řek (třídy WBM `2` a `3`, práh pokrytí `>= 0.4`) nad pevninou, aniž by se v samotném PNG vykopaly na hladinu moře.
- **Uložení PNG**: `terrain.save_png(hm, path)` ukládá 8bitový odstín šedi (`mode="L"`).

## Zdroje dat a licence

Produced using Copernicus WorldDEM™-90 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.

The original providers do not endorse this game map and accept no responsibility for its modifications. See the [Copernicus WorldDEM-90 licence](https://dataspace.copernicus.eu/sites/default/files/media/files/2025-06/copernicus_contributing_mission_data_access_v2_cop_dem_licenses.pdf).

Strojově čitelný manifest zdrojů je v [`data/dem_sources.json`](dem_sources.json) a kontrolní součty SHA-256 všech 242 vstupních souborů v [`data/dem_checksums.json`](dem_checksums.json).

| Vrstva | Zdroj | Velikost (cache) | Licence a autorství |
|---|---|---:|---|
| Výšky + maska vody (WBM) | [Copernicus DEM GLO-90 (COG 3")](https://copernicus-dem-90m.s3.eu-central-1.amazonaws.com/tileList.txt) — 120 dlaždic `*_DEM.tif` + 120 dlaždic `AUXFILES/*_WBM.tif` + `tileList.txt` | 234,07 MB | Copernicus DEM Licence (ESA Free & Open): *© DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.* |
| Hranice Japonska (maska cizí pevniny) | [geoBoundaries Open JPN ADM0 (simplified)](https://www.geoboundaries.org/data/snapshots/64c2d8ecd0fe8481558ab931dbeeb8a5f74353ee79406e3b10576d22fb4e03ed/gbOpen/JPN/ADM0/geoBoundaries-JPN-ADM0_simplified.geojson) (`JPN-ADM0-22093344`, původ GSI/MLIT) | 2,50 MB | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): *Runfola et al. (2020), geoBoundaries, PLoS ONE 15(4): e0231866.* |

Celková velikost celé cache pro celé Japonsko i Tokio v `.cache/dem` je **236,57 MB** (242 souborů), výrazně pod limitem 2 GB. Stažení z veřejného AWS S3 bucketu bez přihlášení proběhlo za ~10 sekund.

## Výběr GLO-90 vs. GLO-30 a kompromisy

- **Ověření pokrytí**: všech **120** 1°×1° dlaždic pokrývajících faktické Japonsko ve výřezu JP AEQD existuje bez jediné mezery jak v `copernicus-dem-90m`, tak v `copernicus-dem-30m` (`missing_in_glo30 = []`).
- **Proč GLO-90**:
  - Rozlišení GLO-90 (3", cca 92 m S–J × 75 m Z–V ve 35° s. š.) je **jemnější než každý cílový profil projektu**:
    - Tokio 512 (100 km): **195,3 m/px**
    - JP 1K (2 500 km): **2 441,4 m/px**
    - JP 2K (2 500 km): **1 220,7 m/px**
    - JP 4K (2 500 km): **610,4 m/px**
    - JP 8K (2 500 km): **305,2 m/px**
    - JP 16K (2 500 km): **152,6 m/px**
  - GLO-90 (DEM + WBM) má **233,0 MB**, zatímco samotný GLO-30 DEM pro stejných 120 dlaždic má **1 878,3 MB** (~8× více dat, 9× více pixelů k převzorkování bez přínosu při cílovém rastru ≥ 153 m/px).
- **Zdokumentovaný kompromis**: pokud by v budoucnu vznikl ultra-detailní lokální výřez pod 90 m/px (např. 20 km oblast v 512+ px), GLO-30 by poskytl jemnější mikroreliéf. Při rozlišení pod 90 m/px aktuální modul automaticky přepne převzorkování z `Resampling.average` na `Resampling.bilinear`.

## Odstranění cizí pevniny

Výřez celého Japonska (`bounds=(-1250000, -1250000, 1250000, 1250000)` v AEQD se středem `34.8°N, 134.0°E`) zasahuje také do Korejského poloostrova (Pusan, Soul, Čedžu), Číny (pobřeží u Šanghaje), ruského Dálného východu (Vladivostok), severovýchodního okraje Tchaj-wanu a Kurilských ostrovů.

1. **Výběr dlaždic před stažením**: stahují se pouze 1°×1° dlaždice protínající jak zadané `bounds`, tak japonský polygon (ušetří ~236 čistě zahraničních dlaždic).
2. **Proč geoBoundaries místo Natural Earth 10m**: při srovnání 35 malých obydlených ostrovů a přístavních oblastí Natural Earth 10m (109 polygonů) vynechalo Aogašimu, Hahadžimu, Kita-/Minami-Daitó, ostrovy Tokara i umělé ostrovy Odaiba, Haneda a letiště Kansai. `geoBoundaries-JPN-ADM0_simplified.geojson` (1 846 polygonů z GSI) pokrývá **35/35** těchto míst.
3. **Vyloučení Jižních Kuril (Severních teritorií)**: zdroj `geoBoundaries` vychází z japonského administrativního vymezení a obsahuje 52 polygonů východně od průlivu Nemuro / Gojómai (Habomai, Šikotan, Kunaširi, Etorofu). Protože tato území nespadají do japonského sčítání lidu e-Stat 2020 a jsou pod ruskou správou, modul je deterministicky filtruje (`_is_excluded_kuril_polygon`). Výsledkem je 1 794 polygonů faktického Japonska.
4. **Pobřežní bezpečnostní rezerva 1 500 m**: vektorová maska je v cílové projekci dilatována o `1 500 m` (s přesahem za okraj bloku, aby nevznikaly švy). Tím nedochází k ořezu pobřežních mol, vlnolamů ani navážek z Copernicus DEM, přičemž rezerva zůstává bezpečně pod nejmenší vzdáleností k cizí pevnině (~3,7 km k ostrovu Kaigara-džima v Habomai, ~16 km ke Kunaširi, ~43 km k Sachalinu, ~49,5 km mezi Cušimou a Pusanem).
5. **Okrajové ostrůvky**: Takešima/Dokdo v rozlišení 4K netvoří žádný pixel (`0 px`). Neobydlené ostrovy Senkaku zůstávají v polygonu GSI (~10 px v 4K).

## Oddělení moře, nížin, průlivů a vnitrozemských vod

- **Copernicus WBM (Water Body Mask)**: každá dlaždice DEM má přesně zarovnanou masku `WBM.tif` s třídami `0` = souš, `1` = oceán/moře, `2` = jezero, `3` = řeka.
- **Moře vs. nížiny pod hladinou moře**: v nížinách u Tokia a Čiby má DEM záporné výšky až `-9,89 m`, ale `WBM == 0`. Díky WBM zůstávají nízko položené poldery, Haneda i Odaiba pevninou (`>= 1`), zatímco oceán (`WBM == 1`) má vždy `0`.
- **Zachování průlivů**: binární rastr `je_pevnina = (WBM != 1)` se převzorkuje plošným průměrem (`Resampling.average`) a prahuje na `land_frac >= 0.5`. Tím zůstanou průlivy **Cugaru, Kanmon (~650 m široký, v 4K 2–3 px vodní kanál), Akaši, Naruto i Uraga** otevřené vodou a všech 6 hlavních ostrovů (Honšú, Hokkaidó, Kjúšú, Šikoku, Awadži, Okinawa) tvoří oddělené komponenty souvislosti.
- **Jezero Biwa a vnitrozemské řeky**: třídy `2` a `3` zůstávají ve výškovém PNG jako pevnina na své skutečné nadmořské výšce (Biwa ~85 m → hodnota `7`), aby se v OpenTTD nepropadly na úroveň moře `0`. Skutečnou polohu jezer/řek vrací volitelný parametr `inland` pro umístění vodních políček ve scénáři. Generátor je umístí na rovné nezastavěné dlaždice mimo centra měst. Úzké a strmé úseky se mohou přerušit.

## Převod výšek pro OpenTTD (`max_height = 48` pro 4K)

Zdrojový kód OpenTTD (`src/heightmap.cpp`) převádí 8bitový odstín šedi `g` následovně:

```text
h = 0                                   pro g == 0   (moře)
h = 1 + (g - 1) * max_height // 255     pro g in 1..255
```

Modul používá pevné fyzikální lineární mapování nezávislé na výřezu:

```text
g = round(1 + 254 * clip(max(elev_m, 0) / 3776.0, 0, 1))
```

- **Proč pevná škála `3 776 m` (vrchol Fudži)**:
  - Výsledky jsou fyzikálně konzistentní mezi všemi profily (Tokio 512 i JP 1K–16K) bez umělého natahování kopců v lokálních výřezech.
  - Při `max_height = 48` odpovídá **herní výška 1** hodnotám `g ∈ 1..6`, tedy **`0 až ~81 m n. m.`**. Všechny hlavní japonské nížiny (Kantó kolem Tokia, Jokohamy, Kawasaki a Čiby; Ósaka/Kansai; Nóbi u Nagoji; Sapporo; Fukuoka; Sendai; Niigata) leží na rovné výšce `1` s dostatkem místa pro nádraží a tratě (22,4 % pevniny celého Japonska, 78,5 % pevniny ve výřezu Tokio 512).
  - Hory tvoří reálné bariéry a průsmyky (japonské Alpy `g ≈ 170..215` → výšky `33..41`, Fudži v 4K `g = 246` → výška `47`, v 16K až `48`).
  - *Poznámka ke sklonům OpenTTD (`FixSlopes`)*: v 4K (610 m/px) je vrchol Fudži vzdálen od zálivu Suruga asi 24 km (~40 políček), takže omezení sklonu 1 úroveň/políčko přirozeně srazí jižní svah Fudži v 4K kolem úrovně ~40, zatímco v 8K/16K dosáhne plných `48`.

## Bezešvé zpracování po blocích a reprodukovatelnost

- Všechny vybrané dlaždice se spojí do paměťových GDAL VRT mozaik a čtou se přes sdílený `rasterio.vrt.WarpedVRT` po blocích `2048 × 2048` px (pro 16K jde o 8×8 bloků s omezenou spotřebou RAM).
- Testy ověřují, že blokové renderování (`block_size = 128`, `193`, `1024`, `2048`, `512`) je **bit-po-bitu shodné** s jednoprůchodovým renderováním bez jakýchkoli švů na okrajích bloků i dlaždic.
- Každý stažený i načítaný soubor v `.cache/dem` se ověřuje velikostí a SHA-256 proti [`data/dem_checksums.json`](dem_checksums.json).

## Ověřené referenční běhy

| Profil | Rozměr | CRS | `bounds` (m) | Dlaždic | Podíl pevniny | Max `uint8` | Čas (z cache) | SHA-256 pole |
|---|---:|---|---|---:|---:|---:|---:|---|
| `tokyo_512` | 512×512 | `EPSG:32654` | `(345000, 3880000, 445000, 3980000)` | 2 | 76,29 % | 27 | ~0,12 s | `729ee0de2abac986...` |
| `jp_4k` | 4096×4096 | `+proj=aeqd +lat_0=34.8 +lon_0=134 +datum=WGS84 +units=m +no_defs` | `(-1250000, -1250000, 1250000, 1250000)` | 120 | 5,97 % | 246 | ~4,9 s | `de2d3a34b1678857...` |

V referenčním běhu `jp_4k` leží všech **47/47 prefekturních center** na pevnině, všechny 4 okrajové řady mapy jsou 100 % oceán (`0`), a všechny kontrolní body v Koreji, Číně, Rusku i na Kurilách mají hodnotu `0`.
