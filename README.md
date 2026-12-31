# Japonsko pro OpenTTD

Scénáře pro OpenTTD 16.0 a JGR Patch Pack 0.74.0. Hra začíná v roce 1950 v mírném podnebí. Města vycházejí ze sčítání lidu v roce 2020. Vlakové tratě, dálkové silnice a spojení mezi ostrovy staví hráč.

[Stáhnout scénáře](https://github.com/petrleocompel/openttd-japan-map/releases/latest) · [Mapa celého Japonska](docs/japan-4k.png) · [GitHub Actions](https://github.com/petrleocompel/openttd-japan-map/actions/workflows/maps.yml)

![Centrum Tokia s japonskými budovami na mapě 4K](docs/screenshots/tokyo.png)

*Tokio na mapě 4K s [japonskými NewGRF](#záběry-ze-hry). Scénáře ke stažení fungují bez doplňků.*

## Jak začít hrát

1. Vyber ZIP podle hry a velikosti mapy. Pro běžnou hru doporučujeme začít na 4K.
2. Rozbal soubor s příponou `.scn` do složky `scenario` ve svém uživatelském adresáři OpenTTD.
3. Ve hře zvol **Hrát scénář**. Svět obsahuje města, průmysl a stromy. Další NewGRF ani přístup k mapovým serverům nejsou potřeba.

| Profil | Herní plocha | Engine | Měst v ověřené sestavě |
|---|---:|---|---:|
| [1K](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-1k-vanilla.zip) | 1 024 × 1 024 | OpenTTD | 133 |
| [2K](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-2k-vanilla.zip) | 2 048 × 2 048 | OpenTTD | 360 |
| [4K](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-4k-vanilla.zip) | 4 096 × 4 096 | OpenTTD | 1 036 |
| [8K](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-8k-jgr.zip) | 8 192 × 8 192 | JGRPP | 1 604 |
| [16K](https://github.com/petrleocompel/openttd-japan-map/releases/latest/download/japan-16k-jgr.zip) | 16 384 × 16 384 | JGRPP | 1 718 |
| `tokyo` | 512 × 512 | Oba, každý má vlastní soubor | 96 |

Celostátní scénáře zachovávají všech 47 prefekturních center. Pokrývají čtverec o straně 2 500 km od Hokkaidó po Rjúkjú. Odlehlé ostrovy mimo výřez, například Minamitorišima, v mapě nejsou. Profil `tokyo` je samostatný výřez 100 × 100 km pro rychlé hraní a testy.

## Záběry ze hry

Pro snímky jsme v OpenTTD 16.0 použili OpenGFX 8.0 a tři doplňky Japan Set od autorů stevenh a dandan. V nabídce online obsahu je najdeš pod názvy [JapanSet Landscape 3.2](https://bananas.openttd.org/package/newgrf/52453200), [Japanese Trees 3.0](https://bananas.openttd.org/package/newgrf/52453300) a [Japanese Buildings 3.1](https://bananas.openttd.org/package/newgrf/52453400).

Ukázkové mapy vznikly ze stejných dat terénu, vodstva a měst se zapnutými NewGRF už při importu do editoru. Vydané scénáře tyto doplňky neobsahují. Samotné stažení NewGRF vzhled hotového scénáře nezmění.

**Hakodate na jihu Hokkaidó · 4K**

![Pobřeží a zástavba města Hakodate](docs/screenshots/hakodate.png)

**Matsumoto v Japonských Alpách · 4K**

![Matsumoto v údolí mezi horskými svahy](docs/screenshots/matsumoto.png)

**Hirošima u Vnitřního moře · 4K**

![Hirošima na pobřeží mezi zalesněnými kopci](docs/screenshots/hiroshima.png)

**Jokohama · samostatný výřez Tokijského zálivu 512 × 512**

![Pobřeží Jokohamy v detailním scénáři Tokijského zálivu](docs/screenshots/yokohama.png)

Výřez Tokijského zálivu najdeš mezi artefakty úspěšného běhu GitHub Actions pod názvem `tokyo-vanilla` nebo `tokyo-jgr`. Do vydání patří pět celostátních map.

## Sestavení ze zdrojů

Příkazy spouštěj v kořeni repozitáře. Generátor vyžaduje Python 3.12 nebo novější. Pro sestavení editoru jsou potřeba C++20, CMake, Ninja, curl a vývojové knihovny pro PNG, LZO, LZMA a Zstandard. Seznam balíčků pro Ubuntu obsahuje [akce pro přípravu prostředí](.github/actions/setup/action.yml). Na macOS se používá Xcode nebo Command Line Tools a knihovny z Homebrew.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test]'
python tools/engine.py all
python -m japanmap tokyo --engine both
python -m japanmap 4k
```

Pro jedinou hru stačí místo `all` uvést `vanilla` nebo `jgr`. Přepínač `-j 4` omezí počet souběžných kompilačních úloh. Generátor uloží ověřené ZIPy do `dist/`. Při prvním spuštění si stáhne veřejné vstupy do `.cache/`. Úplná sada geodat má přibližně 237 MB. Další běhy využijí lokální soubory po ověření SHA-256.

```sh
for size in 1k 2k 4k 8k 16k; do
  python -m japanmap "$size" || exit 1
done
python tools/verify_packages.py
python -m pytest -q
ruff check japanmap tests tools
```

Pro 16K doporučujeme stroj s alespoň 16 GB RAM. V lokálním testu na Apple Silicon trvalo vytvoření a ověření této mapy s připravenou cache přibližně 94 sekund. Maximální rezidentní paměť jednoho procesu byla asi 6,6 GiB. Generátor a engine část času běží současně. Čísla nevyjadřují nároky rozehrané dopravní sítě.

## Co ověřuje generátor

[Pomocný skript](tools/engine.py) stáhne zdrojové archivy obou her a OpenGFX, ověří jejich kontrolní součty a přeloží čistou verzi enginu. Poté přidá do pracovní kopie editoru dávkový import měst, vnitrozemských vod a uložení scénáře. Instalaci hry v systému nemění. Do balíčků se nepřidávají binární soubory enginu ani grafická sada.

Před zabalením otevře čistá sestava scénář, spustí simulaci na 160 průchodů herní smyčky a uloží hru. Kontrolní sestava znovu načte uloženou hru a porovná rozměry, rok, počet společností, přítomnost průmyslu, názvy, obyvatelstvo a souřadnice měst. Chybějící město, přesun přes vodu nebo odchylka větší než čtyři políčka v libovolné ose sestavení zastaví. Kontrola nepokrývá dlouhodobou ekonomiku ani ruční stavbu dopravní sítě.

Každý ZIP obsahuje i náhled, PNG pro editor, JSON měst, kandidátní masku vnitrozemských vod, nastavení importu a dokumentaci zdrojů. V `placement.json` najdeš pro každou obec výsledek výběru a případný posun. Souřadnice jsou v pořadí řádek, sloupec. `verification.json` obsahuje skutečně načtená města před začátkem hry a po uložení.

## Data a omezení

- [Terén a vodstvo](data/terrain.md) využívají Copernicus GLO-90 a geoBoundaries. Rozlišení 90 m stačí i na 16K, kde jedno políčko představuje asi 153 m. Hladinu moře určuje vodní maska. Vnitrozemské vody se umístí jen na volná rovná políčka. Úzké a strmé úseky řek se mohou přerušit.
- [Seznam měst](data/towns.md) vychází z e-Stat a souřadnic obecních úřadů. Tokio zastupuje 23 zvláštních obvodů. Velikost měst se mění podle herního měřítka. Algoritmus zvýhodňuje prefekturní centra a vybrané ostrovní obce. Soubor lze znovu vytvořit pomocí `python tools/fetch_towns.py`.
- Volitelný příkaz `python -m japanmap.check_local --tiles "$TILES_URL" --nominatim "$NOMINATIM_URL" --osrm "$OSRM_URL"` zkontroluje vrstvy JP dlaždic, polohu tří měst a dostupnost silničního koridoru Tokio – Nagoja – Ósaka. Adresy se neukládají. CI tyto služby nepotřebuje.

## GitHub Actions

[Workflow](.github/workflows/maps.yml) na pull requestu prověří oba enginy na Tokijském zálivu. Ruční spuštění vytvoří pět celostátních artefaktů bez vydání. Při pushi na `main` se podle Conventional Commits vyhodnotí verze. `fix:` znamená PATCH, `feat:` MINOR, `feat!:` nebo `BREAKING CHANGE:` MAJOR. Samotné změny `docs:` vydání nespouštějí.

Až po úspěchu všech pěti variant vytvoří semantic-release tag `vX.Y.Z`, GitHub Release, poznámky, pět ZIPů a `SHA256SUMS`. První vydání bez předchozího tagu má verzi 1.0.0. Publikace používá vestavěný GitHub token.
