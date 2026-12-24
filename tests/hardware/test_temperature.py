from machine import Pin
import onewire
import ds18x20
import time
import binascii

TEMPERATURE_PIN = 4

ow = onewire.OneWire(Pin(TEMPERATURE_PIN))
ds = ds18x20.DS18X20(ow)

roms = ds.scan()

print("Sensors found:", len(roms))

if not roms:
    raise RuntimeError("DS18B20 not found")

for rom in roms:
    print("Sensor address:", binascii.hexlify(rom).decode())

try:
    while True:
        ds.convert_temp()
        time.sleep_ms(750)

        for rom in roms:
            temperature = ds.read_temp(rom)
            print("Temperature: {:.2f} C".format(temperature))

        time.sleep_ms(1250)

except KeyboardInterrupt:
    print("Test stopped")
