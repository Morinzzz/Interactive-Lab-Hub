"""Opens the screens, the servo board, and the light sensor."""

from __future__ import annotations

import subprocess
import time

from mimo.head import ServoHead
from mimo.screens import detect_screen, open_hct_screen

DISPLAY_ROTATION = 90  # Mini PiTFT rotation

LIGHT_CYCLES = 18  # 50 ms per reading, so quick pokes are caught
PROX_GAIN = 0  # low gain so taps don't blur together
PROX_PULSES = 0x87  # stronger proximity pulses
PPULSE_REGISTER = 0x8E


class LightSensor:
    """Reads proximity and light from the APDS-9960."""
    def __init__(self, sensor) -> None:
        self.sensor = sensor

    def read(self) -> tuple[int, int]:
        return self.sensor.proximity, self.sensor.color_data[3]


class Hardware:
    """Opens every part. A missing part is noted, not fatal."""
    def __init__(self) -> None:
        self.light = None
        self.display = None
        self.status = None
        self.head = None
        self.notes: list[str] = []

    def open_all(self) -> None:
        self.light = self._try("APDS-9960 light sensor", self._open_light)
        self.display = self._try("screen", self._open_display)
        self.head = self._try("servo", self._open_servo)

    def _try(self, name: str, opener):
        try:
            return opener()
        except Exception as exc:
            self.notes.append(f"{name}: {exc}")
            return None

    @staticmethod
    def _open_light():
        import board
        import busio
        from adafruit_apds9960.apds9960 import APDS9960

        sensor = APDS9960(busio.I2C(board.SCL, board.SDA))
        sensor.enable_proximity = True
        sensor.enable_color = True
        sensor.color_integration_time = LIGHT_CYCLES
        sensor.proximity_gain = PROX_GAIN
        sensor._write8(PPULSE_REGISTER, PROX_PULSES)
        _pick_light_gain(sensor)
        return LightSensor(sensor)

    def _open_servo(self):
        neck = ServoHead()
        neck.open()
        return neck

    def _open_display(self):
        if detect_screen() == "hct":
            face = None
            try:
                print("Screen: HCTG070V.P01 (800x480 HDMI)")
                face = open_hct_screen()
            except Exception as exc:
                self.notes.append(f"HCTG070V.P01: {exc}")
                print("HCT screen was seen but did not open. Using the Mini PiTFT.")
            small = None
            try:
                small = _open_pitft()
            except Exception as exc:
                self.notes.append(f"Mini PiTFT: {exc}")
            if face is not None:
                self.status = small
                if small is not None:
                    print("Mini PiTFT: status")
                return face
            if small is not None:
                print("Screen: Mini PiTFT")
            return small
        display = _open_pitft()
        print("Screen: Mini PiTFT")
        return display


def _open_pitft():
    import adafruit_rgb_display.st7789 as st7789
    import board
    import digitalio

    _stop_piscreen()
    cs_pin = digitalio.DigitalInOut(board.D5)
    dc_pin = digitalio.DigitalInOut(board.D25)
    display = st7789.ST7789(
        board.SPI(),
        cs=cs_pin,
        dc=dc_pin,
        rst=None,
        baudrate=64_000_000,
        width=135,
        height=240,
        x_offset=53,
        y_offset=40,
    )
    backlight = digitalio.DigitalInOut(board.D22)
    backlight.switch_to_output()
    backlight.value = True
    display._mimo_backlight = backlight
    display.mimo_kind = "pitft"
    display.mimo_rotation = DISPLAY_ROTATION
    return display


def _pick_light_gain(sensor) -> int:
    top = min(65535, 1025 * LIGHT_CYCLES)
    for gain in (3, 2, 1, 0):
        sensor.color_gain = gain
        time.sleep(0.15)
        if sensor.color_data[3] < top * 0.4:
            return gain
    return 0


def _stop_piscreen() -> None:
    try:
        active = subprocess.run(
            ["systemctl", "is-active", "--quiet", "piscreen.service"],
            check=False,
        ).returncode == 0
    except FileNotFoundError:
        return
    if not active:
        return
    try:
        subprocess.run(
            ["sudo", "-n", "systemctl", "stop", "piscreen.service"],
            check=True,
            capture_output=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        print(f"Could not stop piscreen.service ({exc}).")
        print("Run: sudo systemctl stop piscreen.service --now")
        return
    time.sleep(0.3)
