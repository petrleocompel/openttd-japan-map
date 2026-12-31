# Japonsko pro OpenTTD

[English](README.md) · **Čeština**

Scénáře pro OpenTTD 16.0 a JGR Patch Pack 0.74.0. Hra začíná v roce 1950 v mírném podnebí. Města vycházejí ze sčítání lidu v roce 2020. Vlakové tratě, dálkové silnice a spojení mezi ostrovy staví hráč.

[Stáhnout scénáře](https://github.com/petrleocompel/openttd-japan-map/releases/latest) · [Mapa celého Japonska](docs/japan-4k.png) · [GitHub Actions](https://github.com/petrleocompel/openttd-japan-map/actions/workflows/maps.yml)

![Ócu u jezera Biwa a Kjóto na mapě 4K s Japan Set, otočení doleva](docs/screenshots/otsu-ccw.png)

*Ócu a Kjóto na mapě 4K s Japan Set, otočení doleva. [Porovnat obě orientace](#záběry-ze-hry)*

## Jak začít hrát

1. Vyber velikost, grafiku a orientaci. **Vpravo (CW)** je původní otočení o 45° po směru hodinových ručiček. **Vlevo (CCW)** otáčí mapu o 45° proti směru. Ve hře se pohledy liší o 90°.
2. Rozbal soubor `.scn` do složky `scenario` ve svém uživatelském adresáři OpenTTD. Ve hře zvol **Hrát scénář**.
3. Pro grafiku ze snímků vyber **Japan Set**. Pokud doplňky chybí, v okně výběru scénáře použij **Najít chybějící obsah online** a stáhni všechny tři NewGRF. Základní varianty žádné doplňky nevyžadují.

| Mapa | Hra | Obcí | Základ vpravo | Základ vlevo | Japan Set vpravo | Japan Set vlevo |
|---|---|---:|---|---|---|---|
| 1K | OpenTTD | 414 | [CW](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-1k-vanilla.zip) | [CCW](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-1k-vanilla-ccw.zip) | [CW · JP](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-1k-vanilla-japan-set.zip) | [CCW · JP](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-1k-vanilla-ccw-japan-set.zip) |
| 2K | OpenTTD | 922 | [CW](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-2k-vanilla.zip) | [CCW](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-2k-vanilla-ccw.zip) | [CW · JP](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-2k-vanilla-japan-set.zip) | [CCW · JP](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-2k-vanilla-ccw-japan-set.zip) |
| 4K | OpenTTD | 1 495 | [CW](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-4k-vanilla.zip) | [CCW](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-4k-vanilla-ccw.zip) | [CW · JP](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-4k-vanilla-japan-set.zip) | [CCW · JP](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-4k-vanilla-ccw-japan-set.zip) |
| 8K | JGRPP | 1 696 | [CW](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-8k-jgr.zip) | [CCW](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-8k-jgr-ccw.zip) | [CW · JP](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-8k-jgr-japan-set.zip) | [CCW · JP](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-8k-jgr-ccw-japan-set.zip) |
| 16K | JGRPP | 1 718 | [CW](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-16k-jgr.zip) | [CCW](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-16k-jgr-ccw.zip) | [CW · JP](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-16k-jgr-japan-set.zip) | [CCW · JP](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-16k-jgr-ccw-japan-set.zip) |

Mapy mají čtvercovou plochu od 1 024 × 1 024 do 16 384 × 16 384 políček. Největší mapa pro běžné OpenTTD je 4K, pro JGRPP 16K. Pokrývají čtverec o straně 2 500 km od Hokkaidó po Rjúkjú. Odlehlé ostrovy mimo výřez, například Minamitorišima, v mapě nejsou.

## Jak najít obec

V seznamu měst ve hře hledej latinkou, třeba **Otsu** (大津市) u jezera Biwa. V každém ZIPu je abecední rejstřík `town-index.csv` s herním i japonským názvem, souřadnicemi X a Y a počtem obyvatel ve hře. Poloha v rejstříku odpovídá zvolené orientaci. Náhled `preview.png` má vždy sever nahoře a jména jen u vybraných měst.

Všechny celostátní mapy zachovávají 47 prefekturních center. Generátor zkouší umístit i nejmenší obce bez populačního limitu. Na menších mapách některé vynechá, pokud poblíž nenajde dost místa na souši v potřebné vzdálenosti od sousedních měst. Na 16K se vejde všech 1 718 obcí z datové sady.

## Záběry ze hry

Snímky pocházejí z OpenTTD 16.0 s OpenGFX 8.0. Ve variantách Japan Set jsou od začátku aktivní [JapanSet Landscape 3.2](https://bananas.openttd.org/package/newgrf/52453200), [Japanese Trees 3.0](https://bananas.openttd.org/package/newgrf/52453300) a [Japanese Buildings 3.1](https://bananas.openttd.org/package/newgrf/52453400) od stevenh a dandan. Samotné soubory NewGRF poskytuje online katalog OpenTTD. Hra v každé orientaci vytvoří vlastní zástavbu.

| 4K · Vpravo (CW) | 4K · Vlevo (CCW) |
|---|---|
| **Ócu a Kjóto** | **Ócu a Kjóto** |
| ![Ócu a Kjóto vpravo](docs/screenshots/otsu.png) | ![Ócu a Kjóto vlevo](docs/screenshots/otsu-ccw.png) |
| **Tokijský záliv** | **Tokijský záliv** |
| ![Tokijský záliv vpravo](docs/screenshots/tokyo.png) | ![Tokijský záliv vlevo](docs/screenshots/tokyo-ccw.png) |
| **Hirošima** | **Hirošima** |
| ![Hirošima vpravo](docs/screenshots/hiroshima.png) | ![Hirošima vlevo](docs/screenshots/hiroshima-ccw.png) |
| **Matsumoto** | **Matsumoto** |
| ![Matsumoto vpravo](docs/screenshots/matsumoto.png) | ![Matsumoto vlevo](docs/screenshots/matsumoto-ccw.png) |
| **Hakodate** | **Hakodate** |
| ![Hakodate vpravo](docs/screenshots/hakodate.png) | ![Hakodate vlevo](docs/screenshots/hakodate-ccw.png) |

### Jokohama v regionálním scénáři

![Jokohama v samostatném výřezu Tokijského zálivu s Japan Set, otočení vlevo](docs/screenshots/yokohama.png)

Výřez Tokijského zálivu (100 × 100 km, 512 × 512 políček, 110 obcí) najdeš mezi artefakty úspěšného běhu GitHub Actions pod názvem `tokyo-vanilla` nebo `tokyo-jgr`. Každý obsahuje základní variantu vpravo a Japan Set vlevo.

## Sestavení ze zdrojů

Příkazy spouštěj v kořeni repozitáře. Generátor vyžaduje Python 3.12 nebo novější. Pro sestavení editoru jsou potřeba C++20, CMake, Ninja, curl a vývojové knihovny pro PNG, LZO, LZMA a Zstandard. Seznam balíčků pro Ubuntu obsahuje [akce pro přípravu prostředí](.github/actions/setup/action.yml). Na macOS se používá Xcode nebo Command Line Tools a knihovny z Homebrew.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test]'
python tools/engine.py all
python -m japanmap tokyo --engine both
python -m japanmap 4k --ccw --japan-set
```

Přepínače `--ccw` a `--japan-set` lze použít samostatně i společně. Bez nich vznikne původní orientace bez NewGRF. Varianta Japan Set stáhne při prvním sestavení tři ověřené balíčky z BaNaNaS do místní cache.

Pro jedinou hru stačí místo `all` uvést `vanilla` nebo `jgr`. Přepínač `-j 4` omezí počet souběžných kompilačních úloh. Generátor uloží ověřené ZIPy do `dist/`. Při prvním spuštění si stáhne veřejné vstupy do `.cache/`. Úplná sada geodat má přibližně 237 MB. Další běhy využijí lokální soubory po ověření SHA-256.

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

Pro 16K doporučujeme stroj s alespoň 16 GB RAM. V lokálním testu na Apple Silicon trvalo vytvoření a ověření této mapy s připravenou cache přibližně 94 sekund. Maximální rezidentní paměť jednoho procesu byla asi 6,6 GiB. Generátor a engine část času běží současně. Čísla nevyjadřují nároky rozehrané dopravní sítě.

## Co ověřuje generátor

[Pomocný skript](tools/engine.py) stáhne zdrojové archivy obou her a OpenGFX, ověří jejich kontrolní součty a přeloží čistou verzi enginu. Poté přidá do pracovní kopie editoru dávkový import měst, vnitrozemských vod a uložení scénáře. Instalaci hry v systému nemění. Do balíčků se nepřidávají binární soubory enginu ani grafická sada.

Před zabalením otevře čistá sestava scénář, spustí simulaci na 160 průchodů herní smyčky a uloží hru. Kontrolní sestava znovu načte uloženou hru a porovná rozměry, rok, počet společností, přítomnost průmyslu, aktivní NewGRF, názvy, obyvatelstvo a souřadnice měst. Chybějící město, přesun přes vodu nebo odchylka větší než čtyři políčka v libovolné ose sestavení zastaví. Kontrola nepokrývá dlouhodobou ekonomiku ani ruční stavbu dopravní sítě.

Každý ZIP obsahuje i náhled, PNG pro editor, JSON měst, kandidátní masku vnitrozemských vod, nastavení importu a dokumentaci zdrojů. V `placement.json` najdeš pro každou obec výsledek výběru a případný posun. Souřadnice jsou v pořadí řádek, sloupec. `verification.json` obsahuje skutečně načtená města před začátkem hry a po uložení.

## Data a omezení

- [Terén a vodstvo](data/terrain.md) využívají Copernicus GLO-90 a geoBoundaries. Rozlišení 90 m stačí i na 16K, kde jedno políčko představuje asi 153 m. Hladinu moře určuje vodní maska. Vnitrozemské vody se umístí jen na volná rovná políčka. Úzké a strmé úseky řek se mohou přerušit.
- [Seznam měst](data/towns.md) vychází z e-Stat a souřadnic obecních úřadů. Tokio zastupuje 23 zvláštních obvodů. Velikost měst se mění podle herního měřítka. Algoritmus zvýhodňuje prefekturní centra a vybrané ostrovní obce. Soubor lze znovu vytvořit pomocí `python tools/fetch_towns.py`.
- Volitelný příkaz `python -m japanmap.check_local --tiles "$TILES_URL" --nominatim "$NOMINATIM_URL" --osrm "$OSRM_URL"` zkontroluje vrstvy JP dlaždic, polohu tří měst a dostupnost silničního koridoru Tokio – Nagoja – Ósaka. Adresy se neukládají. CI tyto služby nepotřebuje.

## GitHub Actions

[Workflow](.github/workflows/maps.yml) na pull requestu prověří oba enginy na Tokijském zálivu. Ruční spuštění vytvoří 20 celostátních scénářů bez vydání. Při pushi na `main` se podle Conventional Commits vyhodnotí verze. `fix:` znamená PATCH, `feat:` MINOR, `feat!:` nebo `BREAKING CHANGE:` MAJOR. Samotné změny `docs:` vydání nespouštějí.

Až po úspěchu všech 20 variant vytvoří semantic-release tag `vX.Y.Z`, GitHub Release, poznámky, 20 ZIPů a `SHA256SUMS`. První vydání bez předchozího tagu má verzi 1.0.0. Publikace používá vestavěný GitHub token.
