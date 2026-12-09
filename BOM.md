# Seznam součástek (BOM)

| Součástka | Počet | Parametry / účel | Údaj k ověření |
| --- | ---: | --- | --- |
| Raspberry Pi Pico W | 1 | RP2040, MicroPython, řízení a Wi-Fi | Zapsat ověřenou verzi firmware |
| Modul BME280 | 1 | I²C, adresa 0x76; teplota, RH, tlak; napájení modulu 3,3 V | Přesný model desky a datasheet |
| OLED s řadičem SH1106 | 1 | I²C, adresa 0x3C; napájení 3,3 V; ovladač používá 128 × 64 | Úhlopříčka a model modulu; shoda fyzického panelu s ovladačem |
| Otočný enkodér s tlačítkem | 1 | CLK, DT, SW; vstupy Pica s pull-up | Model a počet hran na cvaknutí |
| Jednokanálový reléový modul | 1 | Cívka 5 V, IN řízen GP27, využity COM a NO | Model; aktivní úroveň; vstup kompatibilní s 3,3 V; odběr |
| Stejnosměrný ventilátor | 1 | 5 V, spínaný reléovým kontaktem | Typ a jmenovitý/rozběhový proud |
| Propojovací vodiče | sada | Signály, napájení, společná zem | Počet a konektory podle realizace |
| USB datový kabel a zdroj / počítač | 1 sada | Napájení Pica přes USB a programování | Dostatečný proud pro celou sestavu |

## Podklady

- [Pico W – datasheet a pinout](https://datasheets.raspberrypi.com/picow/pico-w-datasheet.pdf)
- [BME280 – datasheet senzoru Bosch](https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bme280-ds002.pdf)
- [SH1106 – datasheet řadiče](https://www.pololu.com/file/0J1813/SH1106.pdf)
- <https://dratek.cz/docs/produkty/0/91/1469214547.pdf>
- <https://dratek.cz/docs/produkty/1/1659/1500635991.pdf>
- <https://dratek.cz/docs/produkty/1/1551/1527497643.pdf>