# Použité knihovny a původ kódu

| Modul | Použití | Zdroj / verze / licence |
| --- | --- | --- |
| `machine` | `I2C`, `Pin` | Součást portu MicroPython pro Pico W; projekt MicroPython (MIT) |
| `micropython` | `const` | Součást MicroPython |
| `time` | Časování a čekání | Součást MicroPython |
| `network` | WLAN, připojení a stav sítě | Součást portu MicroPython |
| `bme280` | `BME280(i2c)`, `read_values()` | školní ovladač BME280, úpravy Tomas Fryza |
| `sh1106` | `SH1106_I2C(i2c)`, framebuffer a `show()` | MicroPython SH1106 OLED driver, Tomas Fryza |
| `urequests` | HTTPS POST a uzavření odpovědi | **DOPLNIT skutečný balíček/verzi a jeho licenci**; může být instalovaný zvlášť |
| `wifi_utils` | V aplikaci `disconnect(wifi)`; dále nabízí `connect`, `connect_async`, `print_status` | školní pomocný modul pro Wi-Fi, úpravy Tomas Fryza|
| `framebuf`, `utime` | Framebuffer a časování v ovladači OLED | Součást MicroPython |
| `gc` | Správa paměti ve Wi-Fi pomocném modulu | Součást MicroPython |
| `uasyncio` | Volitelné asynchronní připojování v `wifi_utils.connect_async()` | Součást odpovídající instalace MicroPython; aplikace tuto funkci nevolá |
| `config` | `SSID`, `PSWD`, `THINGSPEAK_WRITE_API_KEY` | Soukromá konfigurace; není veřejnou knihovnou |
| `Sphinx` | Sestavení dokumentace na PC | Sphinx 7.4.7, BSD-2-Clause; není závislostí firmware |

## Ověřené referenční zdroje

- [MicroPython](https://github.com/micropython/micropython)
- [Dokumentace MicroPython pro RP2](https://docs.micropython.org/en/latest/rp2/quickref.html)
- [ThingSpeak: HTTP zápis](https://www.mathworks.com/help/thingspeak/writedata.html)
- [ThingSpeak: limity kanálu](https://www.mathworks.com/help/thingspeak/channel-control.html)
- [Sphinx: začínáme](https://www.sphinx-doc.org/en/master/usage/quickstart.html)

