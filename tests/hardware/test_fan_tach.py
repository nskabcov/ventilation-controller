from machine import Pin, PWM, disable_irq, enable_irq
import ds18x20
import onewire
import time

PWM_PIN = 17
TACH_PIN = 18
TEMP_PIN = 4
PWM_FREQ = 2000
PULSES_PER_REV = 6

START_PWM = 10
PWM_STEP = 10
SAMPLE_MS = 1000
CONVERSION_MS = 750

pulses = 0


def tach_irq(pin):
    global pulses
    pulses += 1


def take_pulses():
    global pulses
    state = disable_irq()
    count = pulses
    pulses = 0
    enable_irq(state)
    return count


def pwm_for_temperature(temperature, baseline):
    degrees_above_baseline = max(0, int(temperature - baseline))
    return min(100, START_PWM + degrees_above_baseline * PWM_STEP)


def set_fan_pwm(fan, percent):
    fan.duty_u16(round(65535 * (100 - percent) / 100))


def read_temperature(sensor, rom):
    sensor.convert_temp()
    time.sleep_ms(CONVERSION_MS)
    return sensor.read_temp(rom)


def main():
    fan = PWM(Pin(PWM_PIN, Pin.OUT, value=1), freq=PWM_FREQ, duty_u16=65535)
    tach = Pin(TACH_PIN, Pin.IN)

    try:
        sensor = ds18x20.DS18X20(onewire.OneWire(Pin(TEMP_PIN)))
        roms = sensor.scan()
        if len(roms) != 1:
            raise RuntimeError("Expected one DS18B20, found {}".format(len(roms)))

        baseline = read_temperature(sensor, roms[0])
        print("Baseline: {:.2f} C | Ctrl+C to stop".format(baseline))

        speed = START_PWM
        set_fan_pwm(fan, speed)
        tach.irq(trigger=Pin.IRQ_FALLING, handler=tach_irq)
        last_time = time.ticks_ms()

        while True:
            time.sleep_ms(SAMPLE_MS - CONVERSION_MS)
            temperature = read_temperature(sensor, roms[0])
            now = time.ticks_ms()
            count = take_pulses()
            elapsed = time.ticks_diff(now, last_time)
            rpm = count * 60000 / (PULSES_PER_REV * elapsed)
            last_time = now

            print("PWM: {:3d}% | Temp: {:6.2f} C | RPM: {:6.0f} | Pulses: {}"
                  .format(speed, temperature, rpm, count))

            target = pwm_for_temperature(temperature, baseline)
            if target != speed:
                set_fan_pwm(fan, target)
                speed = target
    except KeyboardInterrupt:
        print("Test stopped")
    finally:
        tach.irq(handler=None)
        fan.deinit()
        Pin(PWM_PIN, Pin.OUT, value=1)


main()
