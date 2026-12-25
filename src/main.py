from machine import Pin, PWM, SPI, disable_irq, enable_irq
from time import sleep_ms, ticks_diff, ticks_ms

import ds18x20
import onewire
import st7789py

from config import TEMPERATURE_PIN, FAN_PWM_PIN, FAN_TACH_PIN
from buttons import Buttons
from display import Display
from menu import Menu

FAN_PERCENT = 30
FAN_MIN_PERCENT = 30
FAN_MAX_PERCENT = 100
FAN_STEP_PERCENT = 10

PULSES_PER_REV = 6
FAN_PWM_FREQ = 2000

tach_pulses = 0


def count_pulse(pin):
    global tach_pulses
    tach_pulses += 1


def main():
    global tach_pulses

    percent = FAN_PERCENT
    duty = round(65535 * (100 - percent) / 100)

    fan_pwm = PWM(
        Pin(FAN_PWM_PIN),
        freq=FAN_PWM_FREQ,
        duty_u16=duty,
    )

    spi = SPI(
        2,
        baudrate=4_000_000,
        sck=Pin(12),
        mosi=Pin(11),
        miso=Pin(13),
    )

    screen = st7789py.ST7789(
        spi, 240, 280,
        reset=Pin(8, Pin.OUT),
        dc=Pin(9, Pin.OUT),
        cs=Pin(10, Pin.OUT),
        color_order=st7789py.BGR,
        custom_rotations=((0x00, 240, 280, 0, 20, False),),
    )

    display = Display(screen)
    buttons = Buttons()
    menu = Menu()

    sensor = ds18x20.DS18X20(
        onewire.OneWire(Pin(TEMPERATURE_PIN))
    )

    rom = None
    temperature = None
    rpm = None

    temp_pending = False
    temp_request_at = None
    temp_started_at = 0

    tach = Pin(FAN_TACH_PIN, Pin.IN)
    tach.irq(trigger=Pin.IRQ_FALLING, handler=count_pulse)
    last_sample = ticks_ms()

    while True:
        now = ticks_ms()

        # Button events and fan control.
        for name, event in buttons.poll():
            action = menu.handle(name, event)

            if action:
                new_percent = max(
                    FAN_MIN_PERCENT,
                    min(FAN_MAX_PERCENT,
                        percent + action * FAN_STEP_PERCENT),
                )

                if new_percent != percent:
                    percent = new_percent
                    duty = round(65535 * (100 - percent) / 100)
                    fan_pwm.duty_u16(duty)
                    menu.dirty = True

        # Start temperature conversion.
        if not temp_pending:
            if temp_request_at is None or ticks_diff(
                now, temp_request_at
            ) >= 2000:
                temp_request_at = now

                try:
                    if rom is None:
                        devices = sensor.scan()

                        if len(devices) != 1:
                            raise RuntimeError("Expected one DS18B20")

                        rom = devices[0]

                    sensor.convert_temp()
                    temp_started_at = ticks_ms()
                    temp_pending = True

                except Exception:
                    rom = None
                    temperature = None
                    menu.dirty = True

        # Read temperature without blocking.
        elif ticks_diff(now, temp_started_at) >= 750:
            temp_pending = False

            try:
                temperature = sensor.read_temp(rom)
            except Exception:
                rom = None
                temperature = None

            menu.dirty = True

        # RPM measurement.
        current_sample = ticks_ms()

        if ticks_diff(current_sample, last_sample) >= 2000:
            irq_state = disable_irq()
            count = tach_pulses
            tach_pulses = 0
            enable_irq(irq_state)

            elapsed_ms = ticks_diff(current_sample, last_sample)
            rpm = round(count * 60000 / (PULSES_PER_REV * elapsed_ms))
            last_sample = current_sample
            menu.dirty = True

        # Update GUI state and redraw one changed row.
        menu.tick()
        if menu.dirty:
            menu.render(display, temperature, percent, rpm)

        display.flush_one()
        sleep_ms(5)


if __name__ == "__main__":
    main()
