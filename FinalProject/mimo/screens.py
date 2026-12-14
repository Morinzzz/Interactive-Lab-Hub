"""The 7 inch face screen and the small status screen."""

from __future__ import annotations

import os
import socket
import subprocess
from pathlib import Path

HCT_SIZE = (800, 480)  # 7 inch screen
PITFT_SIZE = (240, 135)  # Mini PiTFT
DRM = Path("/sys/class/drm")


def edid_is_hct(blob: bytes) -> bool:
    if not blob:
        return False
    if b"HCTG" in blob:
        return True
    for offset in range(54, min(len(blob), 126), 18):
        block = blob[offset:offset + 18]
        if len(block) < 18 or block[0] or block[1] or block[3] != 0xFC:
            continue
        name = block[5:18].decode("ascii", "ignore").upper()
        if "HCT" in name:
            return True
    return False


def _is_hct_mode(mode: str) -> bool:
    return mode.lower().startswith("800x480")


def screen_kind(connectors: list[tuple[str, bytes, list[str]]]) -> str:
    for status, edid, modes in connectors:
        if status != "connected":
            continue
        if edid_is_hct(edid):
            return "hct"
        if modes and _is_hct_mode(modes[0]):
            return "hct"
    return "pitft"


def list_connectors(root: Path = DRM) -> list[tuple[str, bytes, list[str]]]:
    if not root.is_dir():
        return []
    found = []
    for status_path in sorted(root.glob("card*-HDMI-*/status")):
        try:
            status = status_path.read_text(errors="replace").strip()
        except OSError:
            continue
        folder = status_path.parent
        edid = b""
        try:
            edid = (folder / "edid").read_bytes()
        except OSError:
            edid = b""
        modes = []
        try:
            text = (folder / "modes").read_text(errors="replace")
            modes = [line.strip() for line in text.splitlines() if line.strip()]
        except OSError:
            modes = []
        found.append((status, edid, modes))
    return found


def detect_screen() -> str:
    return screen_kind(list_connectors())


class HctScreen:
    """The 7 inch HDMI screen."""
    kind = "hct"
    mimo_kind = "hct"
    mimo_rotation = 0
    size = HCT_SIZE

    def __init__(self) -> None:
        self._screen = None

    def image(self, image, rotation: int = 0) -> None:
        import pygame

        if self._screen is None:
            self._screen = _open_pygame(pygame)
        pygame.event.pump()
        frame = image.convert("RGB")
        size = self._screen.get_size()
        if frame.size != size:
            frame = frame.resize(size)
        surface = pygame.image.frombuffer(frame.tobytes(), frame.size, "RGB")
        self._screen.blit(surface, (0, 0))
        pygame.display.flip()


def machine_addresses() -> tuple[str, list[str]]:
    host = socket.gethostname() or "mimo"
    ips: list[str] = []
    try:
        text = subprocess.check_output(["hostname", "-I"], text=True, timeout=2)
        ips = [part for part in text.split() if part and ":" not in part]
    except (OSError, subprocess.SubprocessError):
        ips = []
    return host, ips[:2]


def status_lines(host: str, ips: list[str], mood: str, score: int, angle: float | None) -> list[str]:
    """Text for the small status screen."""
    lines = [host, *ips[:2]]
    tail = f"{mood} {score:+d}"
    if angle is not None:
        tail = f"{tail}  head {angle:.0f}"
    lines.append(tail)
    return lines


def status_image(lines: list[str]):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return None
    image = Image.new("RGB", PITFT_SIZE, (28, 24, 22))
    draw = ImageDraw.Draw(image)
    title = _font(ImageFont, 26)
    body = _font(ImageFont, 18)
    draw.text((12, 6), "MIMO", font=title, fill=(255, 176, 92))
    y = 40
    for line in lines[:5]:
        draw.text((12, y), line[:24], font=body, fill=(245, 236, 220))
        y += 18
    return image


def _font(ImageFont, size: int):
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


class InfoScreen:
    """Shows the IP address, mood, and head angle on the Mini PiTFT."""
    def __init__(self, display) -> None:
        self.display = display
        self._last = 0.0
        self._key: tuple[str, ...] | None = None

    def update(self, lines: list[str], now: float) -> None:
        key = tuple(lines)
        if self._key == key and now - self._last < 1.0:
            return
        image = status_image(lines)
        if image is None or self.display is None:
            return
        rotation = getattr(self.display, "mimo_rotation", 90)
        self.display.image(image, rotation)
        self._key = key
        self._last = now


def _open_pygame(pygame):
    errors = []
    for driver in ("kmsdrm", ""):
        if driver:
            os.environ["SDL_VIDEODRIVER"] = driver
        else:
            os.environ.pop("SDL_VIDEODRIVER", None)
        try:
            if pygame.display.get_init():
                pygame.display.quit()
        except Exception:
            pass
        try:
            pygame.display.init()
            screen = pygame.display.set_mode(HCT_SIZE, pygame.FULLSCREEN)
            pygame.mouse.set_visible(False)
            print(f"Screen driver: {driver or 'default'}")
            return screen
        except Exception as exc:
            errors.append(f"{driver or 'default'}: {exc}")
    raise RuntimeError("; ".join(errors))


def open_hct_screen() -> HctScreen:
    try:
        import pygame
    except ImportError as exc:
        raise RuntimeError(
            "pygame is not installed, so the HCTG070V.P01 cannot open. "
            "From the Final Project virtualenv: pip install pygame"
        ) from exc
    return HctScreen()
