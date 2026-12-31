# Japonsko pro OpenTTD a JGR Patch Pack

Schválený plán · cílové vydání 1.0.0

Hráč si stáhne balíček pro svou verzi hry a velikost mapy, otevře scénář `.scn` a začne stavět. Města už stojí na skutečných místech. Kdo si chce mapu upravit, dostane i výškovou mapu PNG, seznam měst JSON a přesné nastavení importu. Hraní nevyžaduje přístup k našim serverům ani instalaci NewGRF.

Aktuální postup sestavení a odchylky od návrhu popisuje [README](README.md).

## Rozsah první verze

Použijeme jeden společný výřez od Hokkaidó po souostroví Rjúkjú včetně Okinawy a Jonaguni. Zachováme vzájemnou polohu ostrovů a stejné měřítko v obou osách. Zahrneme všech 47 prefektur. Kvůli několika odlehlým ostrůvkům, jako je Minamitorišima, nebudeme zmenšovat celé Japonsko. Přesné hranice výřezu a vynechané ostrovy zaznamenáme v náhledu před generováním všech variant.

| Profil | Rozměry v políčkách | Cílová hra | Výběr sídel |
|---|---:|---|---|
| 1K | 1 024 × 1 024 | Vanilla | Prefekturní centra, významná města a ostrovní přístavy |
| 2K | 2 048 × 2 048 | Vanilla | Navíc regionální centra a menší města |
| 4K | 4 096 × 4 096 | Vanilla, maximum | Co nejvíce samostatných měst včetně předměstí |
| 8K | 8 192 × 8 192 | JGRPP | Navíc menší obce a hustší aglomerace |
| 16K | 16 384 × 16 384 | JGRPP, maximum | Cílem jsou všechna umístitelná obecní centra v záběru |

Limity vycházejí ze zdrojů [OpenTTD 16.0](https://github.com/OpenTTD/OpenTTD/blob/16.0/src/map_type.h#L32-L35) a [JGRPP 0.74.0](https://github.com/JGRennison/OpenTTD-patches/blob/jgrpp-0.74.0/src/map_type.h#L58-L63). Čtverec 16K využije všech 268 435 456 políček a vejde se i do [limitu pro import PNG v JGRPP](https://github.com/JGRennison/OpenTTD-patches/blob/jgrpp-0.74.0/src/heightmap.cpp#L33-L57). Tyto dvě verze použijeme pro první testy. Kompatibilitu menších scénářů s JGRPP uvedeme až po ověření.

**Výchozí hra** začne v roce 1950 v mírném podnebí. Města budou mít názvy v latince, zdrojová data uchovají i japonštinu. Rozložení a poměry velikostí měst vycházejí z moderních dat. Rok určuje dostupná vozidla, historická rekonstrukce není cílem. Použijeme základní průmysl hry s hustotou podle rozlohy pevniny. Železnice, dálnice a dálková spojení necháme hráči. Přesná kopie uliční sítě, skutečné rozmístění továren a vlastní sada vlaků jsou mimo první vydání.

## Jak mapu vytvoříme

Generátor v Pythonu s GDAL/Rasterio, NumPy a pyproj bude mít pro každý profil vlastní konfiguraci. Všechny vrstvy projdou stejnou projekcí, ořezem a transformací do souřadnic hry. Každý profil se vyrábí přímo ze zdrojových dat. Pro 16K zpracujeme rastry po blocích s překryvem, aby na hranách nevznikaly švy.

| Vstup | Použití |
|---|---|
| [Copernicus DEM GLO-30](https://registry.opendata.aws/copernicus-dem/) | Výšky, ověření pokrytí, případné mezery doplníme z GLO-90 a vykážeme. |
| [OSM Japonsko](https://download.geofabrik.de/asia/japan.html) a [polygony pevniny](https://osmdata.openstreetmap.de/data/land-polygons.html) | Pobřeží, jezera, významné řeky, souřadnice a názvy sídel. |
| [Japonské sčítání lidu 2020, e-Stat 1-1-1](https://www.e-stat.go.jp/en/stat-search/database?statdisp_id=0003445078) | Populace podle obce. Použijeme správní kódy a ohlídáme součty za města a jejich části. |
| Vlastní JP TileServer GL | Vektorové dlaždice z ověřené cesty `/data/v3/{z}/{x}/{y}.pbf` pro náhledy a kontrolu poloh vůči vodě a zástavbě. |
| Vlastní Nominatim a OSRM | Ověření nejednoznačných názvů a obcí, volitelně kontrola vybraných dopravních koridorů. Výsledek směrování nebude určovat herní silnice. |

Všechny tři místní služby odpověděly při přípravě plánu. Metadata vrstvy `place` neuvádějí populaci a server nenabízí souvislou výškovou vrstvu. Adresy zůstanou v lokální konfiguraci. Ověřené ruční opravy uložíme ke stabilním identifikátorům sídel, aby sestavení fungovalo i bez LAN.

**Terén.** Oddělíme moře od nízko položené pevniny, zachováme průlivy a upravíme převod výšek podle rozlišení. Na rovinách musí zbýt místo pro tratě a stanice. Hory mají vytvářet překážky a průsmyky. Menší řeky vynecháme tam, kde by v rozlišení hry vytvořily nepřiměřeně široké pásy vody. Při tvorbě celého Japonska ověříme jezero Biwa a řeky nad úrovní moře, které vyžadují práci s vodními políčky přímo ve scénáři.

**Města.** Nejprve vyhradíme místa pro všech 47 prefekturních center a důležité ostrovní obce. Poté přidáváme sídla podle významu, terénu a odstupu od sousedů. Populaci převedeme nelineárně na herní hodnoty se stropem podle profilu. Pro Tokio použijeme jedno hlavní centrum, další části přidáme podle volného prostoru bez dvojího započítání obyvatel. Případný posun musí zůstat na stejné pevnině. Každé posunuté, sloučené či vynechané sídlo dostane záznam s důvodem.

## Milníky a podmínky dokončení

### 1. Prototyp hratelného scénáře

- Na výřezu Tokijského zálivu připravit výškovou mapu s Tokiem, Jokohamou, Kawasaki a Čibou. Ověřit orientaci os, měřítko, pobřeží a místo na stanice.
- V obou editorech ověřit [standardní import měst](https://github.com/OpenTTD/OpenTTD/blob/16.0/docs/importing_town_data.md). Import může při neúspěchu zanechat jen ceduli. Kontrolovat skutečně vzniklá města.
- Automatizovat import a uložení přes interní funkce editoru. Pokud běžné rozhraní nebude stačit, připravit malou úpravu pro sestavovací verzi každého enginu. Formát scénáře musí zůstat standardní. Pro CI zajistit otevřenou základní grafiku OpenGFX.
- Na syntetické 16K mapě změřit špičkovou RAM, čas a místo na disku při importu, uložení a načtení. Podle výsledku vybrat runner.

**Hotovo, když** jeden příkaz bez klikání vyrobí malý scénář pro každou větev hry, obě neupravené hry ho načtou se správnými městy a známe požadavky 16K. Ruční import PNG a JSON je průběžná možnost testování. Samotný import nesplňuje cíl vydání 1.0.

### 2. Geografická data a první celé Japonsko

Sběr vstupů může běžet souběžně s prototypem. Na jeho výsledku závisí převod do hry.

- Připnout verze, zdrojové adresy, kontrolní součty a pravidla uvedení autorství. Ověřit podmínky další distribuce každé vrstvy včetně [OSM a ODbL](https://www.openstreetmap.org/copyright). Oddělit licenci kódu od licencí dat.
- Vytvořit neměnnou sadu vstupů pro CI dostupnou bez LAN, včetně postupu její obnovy. U zdrojů s omezením redistribuce použít stažení od poskytovatele.
- Vygenerovat náhled celého 4K Japonska s městy, měřítkem a hranicemi záběru. Prověřit hustotu v Kantó a Kansai, průlivy Cugaru a Kanmon, Vnitřní moře, Okinawu a malé obydlené ostrovy.

**Hotovo, když** má každé prefekturní centrum platné místo, známe všechny nevyřešené kolize a stejný vstup dává shodné PNG a JSON v čistém prostředí.

### 3. Referenční scénář 4K

Po dokončení obou předchozích milníků doladit výšky, velikosti měst a průmysl v samotné hře. Vyzkoušet trasu Tokio – Nagoja – Ósaka, stavbu v horském údolí a lodní spojení mezi ostrovy.

**Hotovo, když** lze založit společnost, přepravit cestující i náklad, uložit hru a pokračovat po načtení. Všech 47 center existuje jako herní města. Výstup obsahuje počty a polohy skutečně založených sídel.

### 4. Další velikosti a vydání

Po ověření 4K vyladit 1K a 2K pro menší prostor a 8K a 16K pro vyšší detail. Změřit prostředky na skutečných mapách. U každé varianty spustit novou hru v cílovém enginu, nechat proběhnout simulaci a ověřit uložení a nové načtení. Porovnat skutečná města s plánovanými včetně odchylek polohy. Nevysvětlená ztráta města zastaví vydání.

**Hotovo, když** projde všech pět profilů a každý má vlastní ZIP se scénářem, PNG, JSON, náhledem, návodem, seznamem zdrojů, verzí enginu a výsledky kontrol.

## GitHub Actions a verzování

1. **Pull request** spustí kontrolu kódu, testy transformace souřadnic, vody, kolizí a malý koncový test scénáře. Běží na GitHubu bez přístupu do LAN.
2. **Po sloučení do `main`** určí [semantic-release](https://semantic-release.org/intro/) verzi podle pravidel Conventional Commits s nastavením pro `conventionalcommits`. `fix` zvýší PATCH, `feat` MINOR, `BREAKING CHANGE` nebo `!` MAJOR. Samotná dokumentace vydání nespustí. Za nekompatibilní změnu považujeme například zrušení profilu nebo zvýšení minimální podporované verze hry.
3. **Pro kandidáta na vydání** sestaví matice úloh všech pět profilů ze stejných verzovaných vstupů. Pokud 16K překročí kapacitu běžného runneru, použijeme větší nebo izolovaný vlastní runner jen pro důvěryhodnou větev. Na něm nepoběží kód z cizích PR.
4. **Po úspěchu celé matice** samostatná publikační úloha vytvoří tag `vX.Y.Z`, GitHub Release, poznámky k vydání, pět ZIPů a `SHA256SUMS`. Při chybě jediného profilu se tag ani vydání nevytvoří. Do splnění podmínek 1.0 budou k dispozici testovací artefakty CI.

**Kritická cesta** vede od automatického uložení a načtení scénáře přes ověřené 4K Japonsko k plnému testu 16K a společnému vydání. Největší nejistoty, automatizaci editoru a nároky 16K, proto ověříme hned v prvním milníku.
