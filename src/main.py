from machine import Pin, PWM, SPI, disable_irq, enable_irq
from time import sleep_ms, ticks_diff, ticks_ms
import ds18x20
import framebuf
import onewire
from buttons import Buttons

SCREEN_WIDTH = 240
SCREEN_HEIGHT = 280
FONT_SCALE = 3
LINE_HEIGHT = 8 * FONT_SCALE
FAN_PERCENT = 30
FAN_MIN_PERCENT = 30
FAN_MAX_PERCENT = 100
FAN_STEP_PERCENT = 10
PULSES_PER_REV = 6

tach_pulses = 0


def count_pulse(pin):
    global tach_pulses
    tach_pulses += 1


def draw_line(screen, line, pixels, text, top):
    width = len(text) * 8
    mask = framebuf.FrameBuffer(bytearray(width), width, 8, framebuf.MONO_HLSB)
    mask.text(text, 0, 0, 1)

    line.fill(0)
    left = (SCREEN_WIDTH - width * FONT_SCALE) // 2
    for y in range(8):
        for x in range(width):
            if mask.pixel(x, y):
                line.fill_rect(
                    left + x * FONT_SCALE, y * FONT_SCALE,
                    FONT_SCALE, FONT_SCALE, 0xFFFF,
                )
    screen.blit_buffer(pixels, 0, top, SCREEN_WIDTH, LINE_HEIGHT)


def main():
    global tach_pulses

    # The MOSFET inverts the PWM signal seen by the fan.
    duty = round(65535 * (100 - FAN_PERCENT) / 100)
    fan_pwm = PWM(Pin(17), freq=2000, duty_u16=duty)

    import st7789py

    spi = SPI(2, baudrate=4_000_000, sck=Pin(12), mosi=Pin(11), miso=Pin(13))
    screen = st7789py.ST7789(
        spi, SCREEN_WIDTH, SCREEN_HEIGHT,
        reset=Pin(8, Pin.OUT), dc=Pin(9, Pin.OUT), cs=Pin(10, Pin.OUT),
        color_order=st7789py.RGB,
        custom_rotations=((0x00, SCREEN_WIDTH, SCREEN_HEIGHT, 0, 20, False),),
    )

    pixels = bytearray(SCREEN_WIDTH * LINE_HEIGHT * 2)
    line = framebuf.FrameBuffer(pixels, SCREEN_WIDTH, LINE_HEIGHT, framebuf.RGB565)
    percent = round(100 * (65535 - fan_pwm.duty_u16()) / 65535)
    draw_line(screen, line, pixels, f"PWM {percent}%", 68)

    sensor = ds18x20.DS18X20(onewire.OneWire(Pin(4)))
    rom = None
    tach = Pin(18, Pin.IN)
    last_sample = ticks_ms()
    tach.irq(trigger=Pin.IRQ_FALLING, handler=count_pulse)

    buttons = Buttons()

    temp_pending = False
    temp_request_at = None
    temp_started_at = 0

    draw_line(screen, line, pixels, "TMP --", 32)
    draw_line(screen, line, pixels, "RPM --", 104)

    while True:
        now = ticks_ms()

        # Process buttons without blocking.
        for name, event in buttons.poll():
            print(name, event)

            if event != "SHORT":
                continue

            new_percent = percent

            if name == "MINUS":
                new_percent = max(
                    FAN_MIN_PERCENT, percent - FAN_STEP_PERCENT
                )
            elif name == "PLUS":
                new_percent = min(
                    FAN_MAX_PERCENT, percent + FAN_STEP_PERCENT
                )

            if new_percent != percent:
                percent = new_percent
                duty = round(65535 * (100 - percent) / 100)
                fan_pwm.duty_u16(duty)

                draw_line(screen, line, pixels, f"PWM {percent}%", 68)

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
                    draw_line(screen, line, pixels, "TMP ERR", 32)

        # Read temperature after conversion.
        elif ticks_diff(now, temp_started_at) >= 750:
            temp_pending = False

            try:
                temperature = sensor.read_temp(rom)
                temp_text = f"TMP {temperature:.1f}C"

            except Exception:
                rom = None
                temp_text = "TMP ERR"

            draw_line(screen, line, pixels, temp_text, 32)

        # Measure fan RPM every two seconds.
        current_sample = ticks_ms()

        if ticks_diff(current_sample, last_sample) >= 2000:
            irq_state = disable_irq()
            count = tach_pulses
            tach_pulses = 0
            enable_irq(irq_state)

            elapsed_ms = ticks_diff(current_sample, last_sample)
            rpm = round(count * 60000 / (PULSES_PER_REV * elapsed_ms))
            last_sample = current_sample

            draw_line(screen, line, pixels, f"RPM {rpm}", 104)

        sleep_ms(5)


if __name__ == "__main__":
    main()
