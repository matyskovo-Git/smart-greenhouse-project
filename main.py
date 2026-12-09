"""Měření prostředí a řízení ventilátoru chytrého skleníku.

Aplikace pro Raspberry Pi Pico W s MicroPythonem používá BME280, OLED
SH1106, otočný enkodér a relé. Naměřené hodnoty volitelně odesílá na
ThingSpeak. Půdní sonda není součástí této verze.

Rozdělení odpovědností
------------------------------------------------------------
* :func:`display` formátuje a odesílá obraz na OLED.
* :func:`connect_wifi` připojuje síť s možností přeskočení tlačítkem SW.
* :func:`main` inicializuje periferie a obsluhuje měření, SET a relé.

Nastavení
------------------------------------------------------------
``READ_INTERVAL_MS`` je 5000 ms, ``FAN_HYSTERESIS`` je 0,5 °C.
Výchozí teplotní práh je 25 °C a krok nastavování 0,5 °C.
BME280 je očekáván na adrese 0x76 a OLED na 0x3C. Adresové konstanty
slouží ke kontrole skenu; adresy samotných ovladačů určuje jejich implementace.
Zapojení používá GP4/GP5 pro I²C, GP10/GP11/GP12 pro CLK/DT/SW
a GP27 pro relé aktivní při logické 1.

Časování a omezení
------------------------------------------------------------
Program je synchronní. Vnořený režim SET pozastaví nové měření, upload
i vyhodnocení relé. Přenos OLED, HTTP a explicitní čekání mohou odložit
obsluhu enkodéru. Zamýšlený interval čtení není časovou zárukou.
I²C je v této verzi nastaveno na 1 MHz, nad specifikací 400 kHz SH1106.
Po výpadku sítě není implementováno automatické opětovné připojení.

Konfigurace
------------------------------------------------------------
Soukromý modul ``config`` poskytuje ``SSID``, ``PSWD``
a ``THINGSPEAK_WRITE_API_KEY``. Importuje se i při provozu bez Wi-Fi.
Vyžadovány jsou odpovídající školní ovladače ``bme280``, ``sh1106``
a ``wifi_utils`` a dostupný modul ``urequests``.

Sphinx načítá tento modul pomocí autodoc se zástupnými MicroPython importy.
Import sám periférie neinicializuje; aplikaci spouští až volání :func:`main`.
"""

from machine import I2C, Pin
from bme280 import BME280
from sh1106 import SH1106_I2C
from micropython import const
import time
import network
import urequests
import wifi_utils
import config

# Zamýšlená perioda měření; SET a synchronní operace ji mohou prodloužit.
READ_INTERVAL_MS = const(5000)  
# Vypnutí ventilátoru nastává o tuto hodnotu pod zapínacím prahem [°C].
FAN_HYSTERESIS = const(0.5)
# Očekávané adresy pro kontrolu přítomnosti periferií při startu.
BME280_ADDRESS = const(0x76)
OLED_ADDRESS = const(0x3C)

# Veřejný endpoint služby; autorizační klíč patří do soukromé konfigurace.
API_URL = "https://api.thingspeak.com/update"

def display(oled,temperature, humidity, pressure, status, threshold):
    """Překreslí OLED posledními hodnotami, stavem a teplotním prahem.

    Vymaže framebuffer a zapíše pět textových řádků na souřadnice
    y = 0, 12, 24, 36 a 48. Čísla formátuje na jedno desetinné místo.
    Metoda ``show()`` odešle obraz synchronně přes I²C.

    :param oled: Inicializovaný ovladač s metodami ``fill``, ``text`` a ``show``.
    :param float temperature: Teplota ve °C.
    :param float humidity: Relativní vlhkost vzduchu v procentech.
    :param float pressure: Atmosférický tlak v hPa podle použitého ovladače.
    :param str status: Stav ventilátoru nebo hlášení režimu SET/reset.
    :param float threshold: Nastavený teplotní práh ve °C.
    :returns: ``None``.
    :raises OSError: Při chybě přenosu I²C, pokud ji ovladač vyvolá.

    .. note::

       Funkce pouze zobrazuje předané hodnoty; nečte senzor ani nepřepíná
       relé. Dlouhý text může být oříznut podle šířky OLED. Po dobu
       synchronního přenosu neprobíhá dotazování enkodéru v hlavní smyčce.
    """
    oled.fill(0)
    oled.text("temp: {:.1f}".format(temperature), 0, 0)
    oled.text("humidity: {:.1f}".format(humidity), 0, 12)
    oled.text("pressure: {:.1f}".format(pressure), 0, 24)
    oled.text(status, 0, 36)
    oled.text("threshold: {:.1f}".format(threshold), 0, 48)
    oled.show()

def connect_wifi(wifi, oled, sw):
    """Připojí Pico k Wi-Fi, nebo umožní připojování přeskočit přes SW.

    Aktivuje WLAN a při již existujícím spojení vrátí ``True``. Jinak
    zobrazí připojování a zahájí spojení podle ``config.SSID``
    a ``config.PSWD``. Stav sítě a SW kontroluje přibližně po 20 ms.

    :param wifi: Objekt ``network.WLAN`` v režimu stanice.
    :param oled: Inicializovaný ovladač OLED pro stavovou obrazovku.
    :param sw: Vstup ``Pin`` s pull-up; stisk má hodnotu 0.
    :returns: ``True`` při spojení; ``False`` po přeskočení tlačítkem.
    :rtype: bool
    :raises OSError: Pokud síťový nebo displejový ovladač ohlásí chybu.

    Při přeskočení odpojí probíhající spojení a počká na uvolnění SW,
    aby stejný stisk následně nevyvolal reset prahu. Nemá automatický
    časový limit. Při nedostupné síti čeká až na spojení nebo SW;
    pozdější reconnect za běhu hlavní smyčky neřeší.
    """
    wifi.active(True)

    if wifi.isconnected():
        return True

    oled.fill(0)
    oled.text("Connecting WiFi", 0, 0)
    oled.text("SW: skip", 0, 16)
    oled.show()

    wifi.connect(config.SSID, config.PSWD)

    while not wifi.isconnected():
        # SW je aktivní v nule; odpojení zabrání dalším pokusům této funkce.
        if sw.value() == 0:
            wifi.disconnect()  

            # Nepředávat stále držený stisk do obsluhy hlavní aplikace.
            while sw.value() == 0:
                time.sleep_ms(20)

            return False

        time.sleep_ms(20)

    return True


def main():
    """Spustí inicializaci a nekonečnou smyčku monitoru skleníku.

    Vytvoří I²C na GP4/GP5, ověří očekávané adresy a inicializuje
    ovladače OLED a BME280. Relé na GP27 uvede do vypnutého stavu.
    CLK, DT a SW na GP10, GP11 a GP12 jsou vstupy s pull-up.

    Po připojení Wi-Fi nebo jejím přeskočení provede první měření.
    Hlavní smyčka následně zajišťuje:

    * otevření SET změnou CLK a úpravu prahu podle DT;
    * potvrzení přes SW a reset prahu mimo SET na 25 °C;
    * čtení ``temperature, humidity, pressure, _`` po uplynutí 5000 ms;
    * zapnutí při T >= práh, vypnutí při T <= práh - 0,5 °C;
    * aktualizaci OLED a podmíněný HTTP upload po novém měření.

    Mezi hranicemi hystereze zachová poslední stav relé. V režimu SET
    se pracuje s posledními hodnotami a řízení relé se nevyhodnocuje.
    Práh se neukládá do flash; restart obnoví výchozí hodnotu.

    :returns: Za běžného provozu se nevrací. Po Ctrl+C v hlavním
              bloku ``try`` a úspěšném úklidu skončí s ``None``.
    :raises OSError: Při chybějící očekávané I²C adrese nebo další
                     neošetřené chybě periferie/sítě.

    .. note::

       Zachycená výjimka HTTP se vypíše do konzole a odpověď se uzavře
       ve ``finally``. HTTP stav a tělo odpovědi se zatím nevyhodnocují.
       ``field1``, ``field2`` a ``field3`` obsahují T, RH a tlak.

       Úklid vnějšího ``finally`` postupně vypne relé, vymaže OLED
       a odpojí Wi-Fi. Chyby inicializace před vstupem do ``try`` jím
       nejsou pokryty. Chyba při čištění OLED může zabránit odpojení sítě.
    """
    # Stávající rychlost 1 MHz; SH1106 specifikuje nejvýše 400 kHz.
    i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=1_000_000)

    # Vytvoření WLAN ještě nezahajuje připojování.
    wifi = network.WLAN(network.STA_IF)

    # Sken ověřuje odpověď adresy, nikoli identitu připojeného čipu.
    adresses = i2c.scan()
    if BME280_ADDRESS not in adresses:
        raise OSError(f"BME280 at {BME280_ADDRESS:#04x} was not detected")
    elif OLED_ADDRESS not in adresses:
        raise OSError(f"OLED at {OLED_ADDRESS:#04x} was not detected")

    # Konstruktor vyžaduje konkrétní školní verzi ovladače.
    oled = SH1106_I2C(i2c)

    # BME280 vrací teplotu, RH, tlak a odhad výšky; výšku zde ignorujeme.
    sensor = BME280(i2c)

    # Kód předpokládá relé aktivní v logické 1; vypnutí = 0.
    relay = Pin(27, Pin.OUT)
    relay.value(0)
    fanStatus = "OFF"

    # Kontakty enkodéru a SW se čtou proti zemi s interním pull-up.
    clk = Pin(10, Pin.IN, Pin.PULL_UP)
    dt = Pin(11, Pin.IN, Pin.PULL_UP)  
    sw = Pin(12, Pin.IN, Pin.PULL_UP) 
    threshold = 25 
    step = 0.5  

    # Předchozí CLK slouží k detekci obou změn, nejen sestupné hrany.
    last_clk = clk.value()  
                           
    try:

        # Proběhne jednou před měřicí smyčkou; SW umožní provoz bez sítě.
        connected = connect_wifi(wifi, oled, sw)
        if connected:
            print("WiFi connected:", wifi.ifconfig()[0])
        else:
            print("Continuing without WiFi")
        
        # První měření proběhne ihned po připojení/přeskočení Wi-Fi.
        print("Reading BME280; press Ctrl+C to stop.")
                    
        last_read = time.ticks_ms()    
        temperature, humidity, pressure, _ = sensor.read_values()  
        
        if temperature >= threshold:
            relay.value(1)
            fanStatus = "FAN ON"
        elif temperature <= threshold - FAN_HYSTERESIS:
            relay.value(0)
            fanStatus = "FAN OFF"
        
        display(oled,temperature, humidity, pressure, fanStatus, threshold)  

        while True:
            
            # Dotazování enkodéru; během blokujících operací se piny nečtou.
            now_clk = clk.value()

            # Libovolná změna CLK otevře SET.
            if now_clk != last_clk:
                
                # Vnořený SET blokuje čtení BME280, upload i řízení relé.
                while sw.value() == 1:
                    # Obnovit CLK i uvnitř SET, aby se zachytil další pohyb.
                    now_clk = clk.value()
                    
                    if now_clk != last_clk:
                        # Směr určuje DT vůči předchozímu CLK.
                        # Jedna hrana nemusí být jedno mechanické cvaknutí;
                        # úplné dekódování kvadratury a zákmitů zde není.
                        if dt.value() == last_clk:                                          
                            threshold += step                                        
                        else:                                        
                            threshold -= step                                        
                        print(f"Threshold: {threshold:.1f} C")
                        display(oled, temperature, humidity, pressure, "THRESHOLD SETTING", threshold)
                    # Zapamatovat stav pro další detekci změny.
                    last_clk = now_clk
                    
                    # Potvrzení SW; následuje čekání na uvolnění tlačítka.
                    # Krátký stisk mezi kontrolami může opustit while přímo;
                    # výslednou odezvu je třeba ověřit na hardwaru.
                    if sw.value() == 0:
                        display(oled, temperature, humidity, pressure, "THRESHOLD SET", threshold)       
                        print("Threshold set!")
                        while sw.value() == 0:
                            time.sleep(1)
                        break
            # Stávající 100ms čekání omezuje rychlost dotazování mimo SET.
            time.sleep(0.1)        
            # Zapamatovat poslední odečtený CLK pro další průchod.
            last_clk = now_clk

            # SW mimo SET resetuje práh; při držení se reset může opakovat.
            if sw.value() == 0:
                threshold = 25
                print(f"Threshold reset: {threshold:.1f} C")
                display(oled,temperature, humidity, pressure, "RESET THRESHOLD", threshold)
                time.sleep_ms(300)                   

            # ticks_diff správně zpracuje přetečení čítače ticks_ms.
            # Čas měření je kontrolován až po obsluze SET a čekání.
            now = time.ticks_ms()
            newReading = time.ticks_diff(now, last_read) >= READ_INTERVAL_MS
            if newReading:
                temperature, humidity, pressure, _ = sensor.read_values()
                last_read = now
                

            # Dvě hranice hystereze; mezi nimi relé i fanStatus drží stav.
            if temperature >= threshold:
                relay.value(1)
                fanStatus = "FAN ON"
            elif temperature <= threshold - FAN_HYSTERESIS:
                relay.value(0)
                fanStatus = "FAN OFF"

            if newReading: 
                display(oled,temperature, humidity, pressure, fanStatus, threshold)
                print(
                        f"Temperature: {temperature:.1f} C  "
                        f"Humidity: {humidity:.1f} %  "
                        f"Pressure: {pressure:.1f} hPa"
                    )

                if wifi.isconnected(): 
                    body = (
                            f"api_key={config.THINGSPEAK_WRITE_API_KEY}"
                            f"&field1={temperature}"
                            f"&field2={humidity}"
                            f"&field3={pressure}"
                        )
                    response = None
                    try:
                        # Synchronní HTTP může odložit enkodér i další měření.
                        response = urequests.post(
                         
                            API_URL,
                            data=body,
                            headers={"Content-Type": "application/x-www-form-urlencoded"},)
                        
                    except Exception as error:
                        print("Upload failed:", error)

                    finally:
                        if response is not None:
                            response.close()
   
    except KeyboardInterrupt:
        print("\nProgram stopped. Exiting...")

    finally:
        # Úklid běží při opuštění try, včetně neošetřené výjimky.
        relay.value(0)
        oled.fill(0)
        oled.show()
        wifi_utils.disconnect(wifi)

if __name__ == "__main__":
    main()
