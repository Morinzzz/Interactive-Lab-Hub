"""MIMO's face, eye animations, and mood sounds."""

from __future__ import annotations

import math
import shutil
import subprocess
import time
from pathlib import Path

from mimo.hardware import DISPLAY_ROTATION

SOUNDS = Path(__file__).resolve().parents[1] / "sounds"  # folder with the mood sounds
PREVIEW = Path(__file__).resolve().parents[1] / "preview"  # where --demo saves face pictures

# text faces for the terminal
EYES = {
    "idle": "( o   o )",
    "curious": "( O   O )",
    "happy": "( ^   ^ )",
    "hurt": "( .   . )",
    "angry": "( >   < )",
    "wary": "( o   - )",
    "sleepy": "( -   - )",
}

class Face:
    """Draws and animates the face."""
    def __init__(self, display=None) -> None:
        self.display = display
        self.emotion = "idle"
        self.focus = 0
        self.reacting = None
        self._react_until = 0.0
        self._nod_from = 0.0
        self._nod_until = 0.0
        self._shake_from = 0.0
        self._shake_until = 0.0
        self._now = 0.0
        self._blink = False
        self._next_blink = time.monotonic() + 1.4
        self._shown_at = 0.0
        self._frame_at = 0.0
        self.alone = False
        self._alone_from = 0.0
        self.lively = False

    def show(self, emotion: str, event: str | None = None, now: float | None = None) -> str:
        now = time.monotonic() if now is None else now
        self._now = now
        self._shown_at = now
        self.alone = False
        self.emotion = emotion
        if event == "poke":
            self.reacting, self._react_until = "poke", now + 0.25
        elif event == "shake":
            self.reacting = None
            self._react_until = 0.0
            self._nod_until = 0.0
            self._shake_from, self._shake_until = now, now + 0.7
        elif event in ("pet", "touch"):
            self._shake_until = 0.0
            self.reacting, self._react_until = "pet", now + 0.6
            self._nod_from, self._nod_until = now, now + 0.6
        self._draw()
        return self.ascii()

    def start_alone(self, now: float | None = None) -> None:
        now = time.monotonic() if now is None else now
        self._now = now
        self.alone = True
        self._alone_from = now
        self.emotion = "idle"
        self.reacting = None
        self._react_until = 0.0
        self._nod_until = 0.0
        self._shake_until = 0.0
        self._draw()

    def tick(self, now: float | None = None, attention: float | None = None) -> None:
        now = time.monotonic() if now is None else now
        self._now = now
        changed = False
        if self._moving(now):
            changed = True
        elif self._nod_until or self._shake_until:
            self._nod_until = 0.0
            self._shake_until = 0.0
            changed = True

        if not self.alone and now >= self._next_blink:
            self._blink = True
            self._draw()
            if self.display is not None:
                time.sleep(0.07)
            self._blink = False
            self._next_blink = now + 1.4
            changed = True

        if self.reacting and now >= self._react_until:
            self.reacting = None
            changed = True

        if self.lively and self.emotion == "wary" and not self.reacting and now - self._shown_at > 2.5:
            self.emotion = "idle"
            changed = True

        if self.alone and now - self._frame_at >= 0.12:
            self._frame_at = now
            changed = True
        elif self.lively and not self.reacting and not self._moving(now) and now - self._frame_at >= 0.22:
            self._frame_at = now
            changed = True

        if attention is not None:
            target = max(0.0, min(1.0, attention)) * 3
            if abs(target - self.focus) > 0.6:
                self.focus = round(target)
                changed = True

        if changed:
            self._draw()

    def ascii(self) -> str:
        return EYES.get(self.emotion, EYES["idle"])

    def _moving(self, now: float) -> bool:
        return (self._nod_until > now) or (self._shake_until > now)

    def _scene(self, now: float) -> tuple[str, float]:
        elapsed = max(0.0, now - self._alone_from)
        index = int(elapsed / ALONE_SCENE_S) % len(ALONE_SCENES)
        phase = (elapsed % ALONE_SCENE_S) / ALONE_SCENE_S
        return ALONE_SCENES[index], phase

    def _draw(self) -> None:
        scheme = getattr(self.display, "mimo_kind", "pitft")
        blink = self._blink or self.reacting == "poke"
        pose = None
        bob = sway = 0.0
        if self.alone:
            name, phase = self._scene(self._now)
            pose = idle_pose(name, phase)
            bob, sway = pose["bob"], pose["sway"]
            blink = False
        elif self.lively and not self.reacting and not self._moving(self._now):
            pose = living_pose(self.emotion, blink, self.focus, False, self._now)
            bob = pose["bob"]
        image = draw_face(
            self.emotion,
            blink,
            self.focus,
            smile=self.reacting == "pet",
            scheme=scheme,
            pose=pose,
        )
        if image is None or self.display is None:
            return
        scale = 2.4 if scheme == "hct" else 1.0
        if bob or sway:
            image = _shift(image, int(round(sway * scale)), int(round(bob * scale)))
        if self._shake_until and self._now < self._shake_until:
            span = max(0.01, self._shake_until - self._shake_from)
            phase = (self._now - self._shake_from) / span
            dx = int(round(math.sin(phase * math.pi * 4) * max(6, image.size[0] // 30)))
            image = _shift(image, dx, 0)
        elif self._nod_until and self._now < self._nod_until:
            span = max(0.01, self._nod_until - self._nod_from)
            dip = math.sin((self._now - self._nod_from) / span * math.pi)
            image = _shift(image, 0, int(round(dip * max(6, image.size[1] // 16))))
        rotation = getattr(self.display, "mimo_rotation", DISPLAY_ROTATION)
        self.display.image(image, rotation)


class Sounds:
    """Plays a short sound for each mood."""
    def __init__(self, folder: Path = SOUNDS) -> None:
        self.folder = folder

    def play(self, emotion: str) -> None:
        path = self.folder / f"{emotion}.wav"
        if not path.is_file():
            return
        for player in (["aplay", "-q"], ["afplay"]):
            if shutil.which(player[0]):
                subprocess.run([*player, str(path)], check=False)
                return
        try:
            import winsound

            winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC)
        except (ImportError, RuntimeError):
            pass


# where the eyes look for each mood
GAZE = {
    "idle": (0.0, 0.0),
    "curious": (0.0, -0.85),
    "happy": (0.0, -0.25),
    "hurt": (0.0, 0.7),
    "angry": (0.55, 0.35),
    "wary": (0.55, 0.0),
    "sleepy": (0.0, 0.35),
}

SCHEMES = ("pitft", "hct")  # small screen and 7 inch screen
ALONE_SCENES = ("look", "hum", "yawn", "chase", "doze", "stretch")  # what MIMO does when left alone
ALONE_SCENE_S = 5.0  # seconds per scene


def draw_face(
    emotion: str,
    blink: bool,
    focus: int = 0,
    smile: bool = False,
    scheme: str = "pitft",
    pose: dict | None = None,
):
    """Draw one face picture."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return None
    mood = pose if pose is not None else _mood(emotion, blink, focus, smile)
    if scheme == "hct":
        return _draw_hct(Image, ImageDraw, mood)
    return _draw_pitft(Image, ImageDraw, mood)


def _mood(emotion: str, blink: bool, focus: int, smile: bool) -> dict:
    lid = 1.0 if blink else 0.28
    mouth = "smile"
    blush = 1
    brow = "none"
    iris = "cocoa"
    extras: list[str] = []
    if emotion == "curious":
        mouth, brow, iris = "oh", "up", "teal"
    elif emotion == "happy":
        mouth, blush = "grin", 2
        extras.append("sparkle")
    elif emotion == "hurt":
        mouth = "frown"
        extras.append("tear")
    elif emotion == "angry":
        mouth, blush, brow, iris = "frown", 1, "down", "rose"
    elif emotion == "wary":
        mouth, brow = "flat", "side"
    elif emotion == "sleepy":
        mouth = "sleepy"
        extras.append("zzz")
        if not blink:
            lid = 0.62
    if smile and not blink:
        mouth = "grin"
        blush = 2
        if lid < 0.45:
            lid = 0.45
    if blink:
        lid = 1.0
    return {
        "emotion": emotion,
        "lid": lid,
        "gaze": GAZE.get(emotion, (0.0, 0.0)),
        "pupil": 1.0 + 0.16 * max(0, min(3, focus)),
        "mouth": mouth,
        "blush": blush,
        "brow": brow,
        "iris": iris,
        "extras": tuple(extras),
        "bob": 0.0,
        "sway": 0.0,
        "prop": None,
    }


def living_pose(emotion: str, blink: bool, focus: int, smile: bool, now: float) -> dict:
    mood = _mood(emotion, blink, focus, smile)
    gx, gy = mood["gaze"]
    mood["gaze"] = (
        max(-1.0, min(1.0, gx + math.sin(now * 1.3) * 0.12)),
        max(-1.0, min(1.0, gy + math.sin(now * 0.9) * 0.08)),
    )
    mood["bob"] = math.sin(now * 1.6) * 2.0
    return mood


def idle_pose(name: str, phase: float) -> dict:
    phase = max(0.0, min(1.0, phase))
    if name == "look":
        glances = ((-0.7, -0.15), (0.75, -0.05), (0.05, -0.8), (0.0, 0.0))
        return _pose(gaze=glances[min(int(phase * 4), 3)])
    if name == "hum":
        return _pose(
            gaze=(math.sin(phase * math.pi * 4) * 0.25, -0.2),
            mouth="grin", blush=2, iris="teal", extras=("sparkle",),
            bob=math.sin(phase * math.pi * 4) * 5,
            prop=("notes", phase),
        )
    if name == "yawn":
        lid = math.sin(phase * math.pi) * 0.82
        return _pose(lid=lid, gaze=(0.0, 0.2), mouth="oh" if lid > 0.35 else "smile", bob=math.sin(phase * math.pi) * 3)
    if name == "chase":
        x = 0.12 + 0.76 * phase
        y = 0.07 + 0.05 * math.sin(phase * math.pi * 3)
        return _pose(
            gaze=(max(-1.0, min(1.0, (x - 0.5) * 1.8)), max(-1.0, min(1.0, (y - 0.48) * 1.6))),
            mouth="smile", iris="teal", pupil=1.15,
            prop=("butterfly", x, y, phase),
        )
    if name == "doze":
        lid = 0.12 if 0.62 < phase < 0.82 else 0.72
        return _pose(lid=lid, gaze=(0.0, 0.25), mouth="sleepy", prop=("zzz", phase))
    return _pose(
        gaze=(math.sin(phase * math.pi * 2) * 0.2, -0.75),
        mouth="grin", blush=2,
        bob=-7 * math.sin(phase * math.pi),
        sway=math.sin(phase * math.pi * 2) * 4,
    )


def _pose(
    lid: float = 0.0,
    gaze: tuple[float, float] = (0.0, 0.0),
    pupil: float = 1.05,
    mouth: str = "smile",
    blush: int = 1,
    brow: str = "none",
    iris: str = "cocoa",
    extras: tuple[str, ...] = (),
    bob: float = 0.0,
    sway: float = 0.0,
    prop=None,
) -> dict:
    return {
        "emotion": "idle",
        "lid": lid,
        "gaze": gaze,
        "pupil": pupil,
        "mouth": mouth,
        "blush": blush,
        "brow": brow,
        "iris": iris,
        "extras": extras,
        "bob": bob,
        "sway": sway,
        "prop": prop,
    }


def _shift(image, dx: int, dy: int):
    if dx == 0 and dy == 0:
        return image
    from PIL import Image

    canvas = Image.new(image.mode, image.size, image.getpixel((0, 0)))
    canvas.paste(image, (dx, dy))
    return canvas


def _clamp(value: float, limit: float) -> float:
    return max(-limit, min(limit, value))


def _box(cx, cy, rx, ry):
    return (cx - rx, cy - ry, cx + rx, cy + ry)


def _lid(draw, cx, cy, rx, ry, lid, fill) -> None:
    if lid <= 0:
        return
    cover = int((ry * 2 + 4) * lid)
    draw.rectangle((cx - rx - 3, cy - ry - 3, cx + rx + 3, cy - ry - 2 + cover), fill=fill)


def _draw_pitft(Image, ImageDraw, mood: dict):
    bg = (86, 48, 62)
    face = (255, 219, 204)
    white = (255, 252, 248)
    ink = (62, 36, 42)
    blush = (255, 156, 168)
    mouth = (196, 86, 104)
    brow = (140, 72, 82)
    iris = {"cocoa": (122, 74, 62), "teal": (58, 128, 132), "rose": (176, 72, 86)}[mood["iris"]]
    image = Image.new("RGB", (240, 135), bg)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((8, 8, 232, 126), radius=36, fill=face)
    if mood["blush"]:
        color = (255, 140, 156) if mood["blush"] == 2 else blush
        rx = 16 if mood["blush"] == 2 else 14
        draw.ellipse(_box(52, 86, rx, 9), fill=color)
        draw.ellipse(_box(188, 86, rx, 9), fill=color)
    centers = ((78, 58), (162, 58))
    gx, gy = mood["gaze"]
    for index, (cx, cy) in enumerate(centers):
        draw.ellipse(_box(cx, cy, 24, 24), fill=white)
        lid = mood["lid"]
        if lid < 0.92:
            radius = 19
            room = 3
            px = cx + _clamp(gx * room, room)
            py = cy + _clamp(gy * room, room)
            draw.ellipse(_box(px, py, radius, radius), fill=iris)
            draw.ellipse(_box(px, py + 1, radius * 0.58, radius * 0.58), fill=ink)
            draw.ellipse(_box(px - radius * 0.32, py - radius * 0.36, 4.5, 4.5), fill=white)
        _lid(draw, cx, cy, 32, 28, lid, face)
        if mood["brow"] == "down":
            if index == 0:
                draw.line((cx - 22, cy - 30, cx + 18, cy - 20), fill=brow, width=4)
            else:
                draw.line((cx + 22, cy - 30, cx - 18, cy - 20), fill=brow, width=4)
        elif mood["brow"] == "up":
            if index == 0:
                draw.line((cx - 20, cy - 24, cx + 16, cy - 32), fill=brow, width=3)
            else:
                draw.line((cx + 20, cy - 24, cx - 16, cy - 32), fill=brow, width=3)
        elif mood["brow"] == "side":
            draw.line((cx - 16, cy - 30, cx + 18, cy - 26), fill=brow, width=3)
    _mouth_pitft(draw, mood["mouth"], mouth)
    if "tear" in mood["extras"]:
        draw.ellipse(_box(188, 92, 4, 6), fill=(150, 198, 214))
    if "zzz" in mood["extras"]:
        draw.line((196, 28, 208, 28), fill=white, width=2)
        draw.line((208, 28, 196, 40), fill=white, width=2)
        draw.line((196, 40, 210, 40), fill=white, width=2)
    if "sparkle" in mood["extras"]:
        _spark(draw, 28, 36, 5, white)
        _spark(draw, 214, 40, 4, white)
    _paint_prop(draw, mood.get("prop"), 240, 135)
    return image


def _mouth_pitft(draw, kind: str, color) -> None:
    if kind == "grin":
        draw.arc((96, 86, 144, 118), 15, 165, fill=color, width=4)
    elif kind == "smile":
        draw.arc((104, 92, 136, 116), 20, 160, fill=color, width=3)
    elif kind == "oh":
        draw.ellipse(_box(120, 100, 7, 8), outline=color, width=3)
    elif kind == "flat":
        draw.line((108, 102, 132, 102), fill=color, width=3)
    elif kind == "frown":
        draw.arc((102, 100, 138, 124), 200, 340, fill=color, width=3)
    elif kind == "sleepy":
        draw.line((110, 104, 130, 104), fill=color, width=3)


def _draw_hct(Image, ImageDraw, mood: dict):
    image = Image.new("RGB", (800, 480), (255, 228, 236))
    draw = ImageDraw.Draw(image)
    top, bottom = (255, 206, 220), (198, 214, 255)
    for y in range(0, 480, 4):
        mix = y / 480
        color = tuple(int(top[i] + (bottom[i] - top[i]) * mix) for i in range(3))
        draw.rectangle((0, y, 800, y + 4), fill=color)
    skin = (255, 224, 206)
    inner = (255, 186, 196)
    white = (255, 252, 248)
    ink = (58, 34, 44)
    mouth = (204, 92, 112)
    brow = (150, 78, 92)
    iris = {"cocoa": (214, 146, 72), "teal": (72, 168, 170), "rose": (214, 96, 112)}[mood["iris"]]
    draw.ellipse(_box(250, 132, 58, 58), fill=skin)
    draw.ellipse(_box(550, 132, 58, 58), fill=skin)
    draw.ellipse(_box(250, 140, 30, 30), fill=inner)
    draw.ellipse(_box(550, 140, 30, 30), fill=inner)
    draw.ellipse(_box(400, 268, 188, 168), fill=skin)
    if mood["blush"]:
        color = (255, 150, 166) if mood["blush"] == 2 else (255, 176, 184)
        draw.ellipse(_box(268, 300, 36, 20), fill=color)
        draw.ellipse(_box(532, 300, 36, 20), fill=color)
    centers = ((320, 236), (480, 236))
    gx, gy = mood["gaze"]
    for index, (cx, cy) in enumerate(centers):
        draw.ellipse(_box(cx, cy, 52, 54), fill=white)
        lid = mood["lid"]
        if lid < 0.92:
            radius = 46
            room = 4
            px = cx + _clamp(gx * room, room)
            py = cy + _clamp(gy * room, room)
            draw.ellipse(_box(px, py, radius, radius), fill=iris)
            draw.ellipse(_box(px, py + 2, radius * 0.62, radius * 0.62), fill=ink)
            draw.ellipse(_box(px - radius * 0.28, py - radius * 0.32, 12, 12), fill=white)
        _lid(draw, cx, cy, 66, 60, lid, skin)
        if mood["brow"] == "down":
            y1, y2 = (cy - 68, cy - 48) if index == 0 else (cy - 48, cy - 68)
            x1, x2 = (cx - 48, cx + 40) if index == 0 else (cx + 48, cx - 40)
            draw.line((x1, y1, x2, y2), fill=brow, width=8)
        elif mood["brow"] == "up":
            y1, y2 = (cy - 52, cy - 70) if index == 0 else (cy - 70, cy - 52)
            x1, x2 = (cx - 44, cx + 36) if index == 0 else (cx + 44, cx - 36)
            draw.line((x1, y1, x2, y2), fill=brow, width=7)
        elif mood["brow"] == "side":
            draw.line((cx - 36, cy - 68, cx + 40, cy - 58), fill=brow, width=6)
    draw.ellipse(_box(400, 318, 22, 14), fill=(240, 176, 166))
    _mouth_hct(draw, mood["mouth"], mouth, white)
    if "tear" in mood["extras"]:
        draw.polygon([(536, 292), (526, 318), (546, 318)], fill=(150, 206, 224))
        draw.ellipse(_box(536, 326, 8, 8), fill=(150, 206, 224))
    if "zzz" in mood["extras"]:
        _zee(draw, 610, 120, 1.0, (120, 110, 170))
        _zee(draw, 660, 78, 0.7, (150, 140, 190))
    if "sparkle" in mood["extras"]:
        _spark(draw, 150, 150, 14, (255, 255, 255))
        _spark(draw, 660, 170, 10, (255, 248, 220))
        _spark(draw, 620, 360, 8, (255, 255, 255))
    _paint_prop(draw, mood.get("prop"), 800, 480)
    return image


def _mouth_hct(draw, kind: str, color, white) -> None:
    if kind == "grin":
        draw.pieslice((330, 300, 470, 400), 15, 165, fill=color)
        draw.pieslice((348, 328, 452, 392), 15, 165, fill=white)
    elif kind == "smile":
        draw.arc((350, 330, 450, 390), 20, 160, fill=color, width=6)
    elif kind == "oh":
        draw.ellipse(_box(400, 356, 18, 22), fill=color)
        draw.ellipse(_box(400, 360, 8, 10), fill=white)
    elif kind == "flat":
        draw.rounded_rectangle((362, 350, 438, 364), radius=6, fill=color)
    elif kind == "frown":
        draw.arc((348, 360, 452, 420), 200, 340, fill=color, width=6)
    elif kind == "sleepy":
        draw.arc((360, 348, 440, 390), 10, 170, fill=color, width=5)


def _paint_prop(draw, prop, width: int, height: int) -> None:
    if not prop:
        return
    kind = prop[0]
    big = width >= 400
    if kind == "butterfly":
        _, x, y, phase = prop
        cx, cy = x * width, y * height
        flap = (34 if big else 9) * (0.55 + abs(math.sin(phase * math.pi * 8)))
        wing_y = 20 if big else 6
        draw.ellipse(_box(cx - flap, cy, flap * 0.7, wing_y), fill=(170, 206, 255))
        draw.ellipse(_box(cx + flap, cy, flap * 0.7, wing_y), fill=(255, 176, 206))
        draw.ellipse(_box(cx, cy, 4 if big else 2, 9 if big else 3), fill=(92, 64, 84))
    elif kind == "notes":
        phase = prop[1]
        ink = (124, 108, 168)
        for index, (ox, oy) in enumerate(((0.22, 0.34), (0.78, 0.22))):
            rise = (phase * 0.18 + index * 0.08) % 0.3
            _note(draw, ox * width, (oy - rise) * height, 1.0 if big else 0.4, ink)
    elif kind == "zzz":
        phase = prop[1]
        rise = phase * (50 if big else 18)
        color = (120, 110, 170)
        _zee(draw, width * 0.88, height * 0.1 - rise * 0.25, 1.0 if big else 0.45, color)
        if big:
            _zee(draw, width * 0.78, height * 0.05 - rise * 0.15, 0.65, (150, 140, 190))


def _note(draw, x, y, scale, color) -> None:
    r = 7 * scale
    draw.ellipse(_box(x, y, r, r * 0.7), fill=color)
    draw.line((x + r, y, x + r, y - 22 * scale), fill=color, width=max(2, int(3 * scale)))


def _spark(draw, cx, cy, size, color) -> None:
    draw.line((cx - size, cy, cx + size, cy), fill=color, width=2)
    draw.line((cx, cy - size, cx, cy + size), fill=color, width=2)


def _zee(draw, x, y, scale, color) -> None:
    s = 28 * scale
    draw.line((x, y, x + s, y), fill=color, width=4)
    draw.line((x + s, y, x, y + s), fill=color, width=4)
    draw.line((x, y + s, x + s + 4, y + s), fill=color, width=4)


def save_previews(folder: Path = PREVIEW) -> list[Path]:
    """Save a picture of every face to preview/."""
    written = []
    for scheme in SCHEMES:
        dest = folder / scheme
        dest.mkdir(parents=True, exist_ok=True)
        for emotion in EYES:
            image = draw_face(emotion, blink=False, scheme=scheme)
            if image is None:
                return []
            path = dest / f"{emotion}.png"
            image.save(path)
            written.append(path)
    return written
