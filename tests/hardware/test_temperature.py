from machine import Pin
from config import TEMPERATURE_PIN, SUPPLY_TEMPERATURE_PIN
import onewire
import ds18x20
import time
import binascii

sensors = {
    "EXT": ds18x20.DS18X20(
        onewire.OneWire(Pin(TEMPERATURE_PIN))
    ),
    "SUP": ds18x20.DS18X20(
        onewire.OneWire(Pin(SUPPLY_TEMPERATURE_PIN))
    ),
}

roms = {}

for name, sensor in sensors.items():
    devices = sensor.scan()
    if len(devices) != 1:
        raise RuntimeError(name + ": expected one DS18B20")

    roms[name] = devices[0]
    print(name, binascii.hexlify(roms[name]).decode())

try:
    while True:
        for sensor in sensors.values():
            sensor.convert_temp()

        time.sleep_ms(750)

        for name, sensor in sensors.items():
            value = sensor.read_temp(roms[name])
            print("{}: {:.2f} C".format(name, value))

        print("---")
        time.sleep_ms(1250)

except KeyboardInterrupt:
    print("Test stopped")
