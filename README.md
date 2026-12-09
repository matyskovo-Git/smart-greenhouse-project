# Chytrý skleník

Týmový projekt DE2 pro Raspberry Pi Pico W a MicroPython. BME280 měří teplotu, relativní vlhkost a tlak. OLED zobrazuje hodnoty, teplotní práh a stav ventilátoru. Enkodérem se nastavuje práh; ventilátor se spíná přes relé s hysterezí 0,5 °C. Volitelně se hodnoty odesílají přes Wi-Fi na ThingSpeak.

## Tým

| Člen týmu | Konkrétní přínos |
| --- | --- |
| Pavel Hroch |  |
| Jerguš Gecík |  |
| Matouš Huczala |  |

## Hardware a zapojení

[Seznam součástek (BOM)](BOM.md) uvádí počty a údaje k ověření. Rozhraní pracují s logikou 3,3 V. Ventilátor je napájen přes kontakty relé, nikoliv z GPIO. Zapojení předpokládá relé aktivní při logické 1 a provoz Pica z USB.

| Komponenta / signál | GPIO Pica | Fyzický pin |
| --- | --- | --- |
| BME280 + OLED: SDA | GP4 | 6 |
| BME280 + OLED: SCL | GP5 | 7 |
| Enkodér CLK | GP10 | 14 |
| Enkodér DT | GP11 | 15 |
| Enkodér SW | GP12 | 16 |
| Relé IN | GP27 | 32 |
| BME280, OLED a enkodér: VCC | 3V3 OUT | 36 |
| Relé VCC a COM | VBUS při USB napájení | 40 |
| Společná zem, včetně ventilátoru − | GND | např. 38 |

BME280 má očekávanou adresu `0x76`, OLED `0x3C`.

```mermaid
flowchart TD
    P["Pico W"] -->|"SDA GP4, SCL GP5"| B["BME280 · 0x76"]
    P -->|"SDA GP4, SCL GP5"| O["OLED SH1106 · 0x3C"]
    E["Enkodér + SW"] -->|"GP10, GP11, GP12"| P
    P -->|"GP27 → IN"| R["Relé"]
    P --- S["3V3 OUT (36): BME280, OLED, enkodér"]
    P --- V["VBUS (40): relé VCC a COM"]
    R -->|"NO → +"| F["Ventilátor 5 V"]
    G["GND (např. 38): společná zem"] --- F
    G --- B
    G --- O
    G --- E
    G --- R
```

## Spuštění

1. Nahrajte firmware MicroPython pro **Raspberry Pi Pico W**. Skutečně použitá a otestovaná verze: **DOPLNIT**. V REPL ji zjistíte pomocí `import sys; print(sys.implementation)` a `import os; print(os.uname())`.
2. S vypnutým napájením zapojte komponenty podle schématu. Potom připojte Pico datovým USB kabelem.
3. Na Pico přeneste přiložené `main.py`, `bme280.py`, `sh1106.py` a `wifi_utils.py`. Závislost `urequests` musí být dostupná v použité instalaci. Původ ovladačů a údaje k ověření jsou v [přehledu knihoven](KNIHOVNY.md).
4. Zkopírujte `config.example.py` na Pico jako `config.py` a soukromě doplňte `SSID` a `PSWD`. Importy konfigurace a knihoven musí fungovat i při provozu bez Wi-Fi.
5. Pro ThingSpeak vytvořte kanál s poli 1 = teplota [°C], 2 = relativní vlhkost [%], 3 = tlak [hPa]. Do soukromého `config.py` doplňte `THINGSPEAK_WRITE_API_KEY`; přiložený `main.py` již čte tento údaj z konfigurace.
6. Spusťte `main.py` v MicroPython REPL. Po uložení pod tímto názvem se program spouští i při restartu Pica. Konzole vypisuje měření a změny prahu.

## Obsluha

- Po startu se Pico pokouší připojit k Wi-Fi. Stisk SW připojování přeskočí; po uvolnění tlačítka se pokračuje bez sítě.
- Výchozí práh je **25 °C**. Otočení enkodéru otevře SET. Každá zachycená změna CLK mění práh o **0,5 °C** podle směru; počet změn na mechanické cvaknutí závisí na enkodéru.
- V SET se práh vypisuje do konzole i na OLED. Stisk a uvolnění SW nastavování ukončí. Po dobu SET se nečtou nové hodnoty a nepřepíná relé; zůstává poslední stav.
- Stisk SW mimo SET vrací práh na 25 °C. Dlouhé držení může reset opakovat.
- `Ctrl+C` uvnitř obsluhovaného bloku ukončí aplikaci; úklid vypne relé, vymaže OLED a odpojí Wi-Fi.

| Teplota při prahu 25 °C | Stav ventilátoru |
| --- | --- |
| 25 °C a více | Zapnutý |
| Více než 24,5 °C a méně než 25 °C | Zachová předchozí stav |
| 24,5 °C a méně | Vypnutý |

## Architektura a časování

```mermaid
flowchart TD
    B["BME280: T, RH, p"] -->|"I²C"| M["Měření a poslední hodnoty"]
    E["Enkodér a tlačítko"] --> S["SET a teplotní práh"]
    M --> C["Řízení s hysterezí"]
    S --> C
    C --> R["Relé a ventilátor"]
    M --> O["OLED: hodnoty a stav"]
    S --> O
    C --> O
    M -->|"při připojení Wi-Fi"| T["HTTPS POST → ThingSpeak"]
```

| Činnost | Současné provádění |
| --- | --- |
| BME280 | Při startu, potom při uplynutí nejméně 5 s; kontrola přes `ticks_diff()` |
| Enkodér | Dotazování pinů v hlavní smyčce a ve vnořené smyčce SET |
| Relé | Vyhodnocení podle poslední teploty a aktuálního prahu v hlavní smyčce |
| OLED | Po prvním měření, při změnách v SET, potvrzení/resetu a novém měření |
| ThingSpeak | Pokus o odeslání po novém měření, jen při `wifi.isconnected()` |
| Čekání | Hlavní smyčka obsahuje 100 ms; při čekání na uvolnění SW v SET 1 s; po resetu 300 ms |

Program je synchronní, bez IRQ, timerů a `uasyncio`. HTTP, OLED a SET blokují ostatní činnosti. Zamýšlená perioda měření proto není zaručená. Podrobný popis a oddělený návrh zlepšení jsou ve Sphinx dokumentaci.


## Dokumentace a prezentace

Sphinx: Python 3.9 nebo novější, příkazy z kořene repozitáře:

```bash
python3 -m venv .venv-docs
source .venv-docs/bin/activate
python -m pip install -r docs/requirements.txt
python -m sphinx -W --keep-going -b html docs docs/_build/html
```

Ve Windows použijte aktivaci `.venv-docs\Scripts\activate`. Výsledek otevřete v `docs/_build/html/index.html`. **API se automaticky generuje z docstringů v `main.py` i přiložených ovladačích** pomocí `sphinx.ext.autodoc`; `viewcode` přidává odkazy na zdroj. Pouze MicroPython systémová rozhraní, `urequests` a soukromý `config` při sestavení zastupují mock objekty. Sestavení na počítači nevyžaduje Pico a nespouští měření ani Wi-Fi. Po změně docstringů spusťte sestavení znovu.

- Poster A3 nebo větší: **DOPLNIT soubor nebo veřejný odkaz**.
- Video 1–2 minuty: **DOPLNIT odkaz**.
- Fotografie a měření: **DOPLNIT odkazy v protokolu testů**.

## Soubory

| Soubor / složka | Obsah |
| --- | --- |
| `main.py` | Aplikace s docstringy a komentáři; API klíč se čte ze soukromé konfigurace |
| `bme280.py`, `sh1106.py`, `wifi_utils.py` | Převzaté školní ovladače s dokumentačním doplněním |
| `README.md`, `BOM.md`, `KNIHOVNY.md` | Přehled, hardware a původ závislostí |
| `config.example.py` | Vzor bez skutečných přístupových údajů |
| `docs/` | Sphinx zdroje, rozhraní funkcí, architektura a schémata |
| `tests/TESTOVANI.md` | Postup testů a tabulky pro skutečné výsledky |
| `PRED_ODEVZDANIM.md` | Zbývající úkoly a údaje k doplnění |

