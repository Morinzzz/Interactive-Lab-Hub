"""Main program: connects the senses to the mood, face, voice, and head."""

from __future__ import annotations

import argparse
import threading
import time

from mimo.ask import Answerer
from mimo.expression import Face, Sounds, save_previews
from mimo.hardware import Hardware
from mimo.head import CENTER, SHAKE_S, SWAY_S
from mimo.memory import Event, Memory, _strip_wake, bare_hey
from mimo.models import models_ready, report
from mimo.screens import InfoScreen, machine_addresses, status_lines
from mimo.senses import DeskSenses
from mimo.vision import AloneClock, FaceCamera, PortraitSense
from mimo.voice import MicInput, Mouth, Speaker

HELP = """
Commands, one per line:
  a  someone comes close
  l  they leave
  p  a pet (hand held over MIMO)
  k  a poke (quick tap)
  t  a touch on the sensor
  f  a face appears
  i  they ignore MIMO
  s  show the mood
  q  quit
Anything else is something they said. A question is answered by the local model.
""".strip()

LISTEN_WHEN_SEEN = True  # only listen when a face was seen recently
SEEN_FOR_S = 10.0  # seconds a seen face counts
SEEN_PERCENT = 25  # share of recent camera frames with a face

# the mood story: event, words, expected face, expected score
DEMO = (
    ("approach", "", "curious", 0),
    ("pet", "", "happy", 1),
    ("pet", "", "happy", 2),
    ("poke", "", "hurt", 1),
    ("poke", "", "hurt", 0),
    ("poke", "", "angry", -1),
    ("poke", "", "angry", -2),
    ("speech", "sorry", "wary", -1),
    ("speech", "how are you", "curious", -1),
    ("speech", "hello", "wary", -1),
    ("speech", "uh", "wary", -1),
    ("idle", "", "sleepy", 0),
    ("speech", "i like you", "happy", 1),
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="MIMO desk pet")
    parser.add_argument("--demo", action="store_true", help="play the scripted mood story")
    parser.add_argument("--pi", action="store_true", help="read the light sensor and draw the eyes")
    parser.add_argument("--tune", action="store_true", help="print the light sensor readings and events")
    parser.add_argument("--voice", action="store_true", help="listen with Parakeet and speak with Piper")
    parser.add_argument("--mic", default=None, help="ALSA device, if auto-detect picks the wrong mic")
    parser.add_argument("--check-models", action="store_true", help="show which speech files are installed")
    parser.add_argument("--body", action="store_true", help="test the screens, the neck, the sensor, and the camera")
    args = parser.parse_args(argv)

    if args.check_models:
        print(report())
        return 0 if models_ready() else 1
    if args.demo:
        return run_demo()
    if args.tune:
        return run_tune()
    if args.body:
        return run_body()
    if args.pi:
        return run_pi(args.voice, args.mic)
    if args.voice:
        return run_voice_only(args.mic)
    return run_keyboard()


def run_demo() -> int:
    """Play the mood story and check each step."""
    memory = Memory()
    face = Face()
    shown = "idle"
    for kind, text, expect_emotion, expect_score in DEMO:
        reaction = memory.react(Event(kind, text))
        if reaction.emotion is not None:
            shown = reaction.emotion
            face.show(shown)
        label = text or kind
        heard = f" ({label})" if text else ""
        print(
            f"{kind:8}{heard:16} -> {shown:8} "
            f"mood {reaction.mood:9} score {reaction.score:+d}  {face.ascii()}"
        )
        if reaction.line:
            print(f"         MIMO says: {reaction.line}")
        if shown != expect_emotion or memory.score != expect_score:
            print(f"expected {expect_emotion} score {expect_score}")
            return 1
    previews = save_previews()
    if previews:
        print(f"eye previews: {previews[0].parent}")
    else:
        print("Pillow is not installed here, so no eye preview was written.")
    print("demo ok")
    return 0


def run_keyboard() -> int:
    """Try MIMO on a computer by typing events."""
    print(HELP)
    print("This is the local stand-in. The light sensor starts with --pi on the Raspberry Pi.")
    pet = Pet(Memory(), Face(), Speaker(Sounds(), Mouth()))
    while True:
        try:
            line = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if line in ("q", "/quit"):
            return 0
        if line in ("?", "help"):
            print(HELP)
            continue
        if line == "s":
            print(f"mood {pet.memory.mood}  score {pet.memory.score:+d}  face {pet.face.ascii()}")
            continue
        event = {
            "a": Event("approach"),
            "l": Event("leave"),
            "p": Event("pet"),
            "k": Event("poke"),
            "t": Event("touch"),
            "f": Event("portrait"),
            "i": Event("idle"),
        }.get(line)
        if event is None:
            if not line:
                continue
            event = Event("speech", line)
        pet.handle(event)


def run_voice_only(mic_name: str | None) -> int:
    ear = MicInput(mic_name)
    ear.start()
    pet = Pet(Memory(), Face(), Speaker(Sounds(), Mouth(ear)))
    pet.async_answers = True
    _load_model_early(pet)
    print("Listening. Ctrl-C to quit.")
    try:
        while True:
            for text in ear.poll():
                print(f"heard: {text}")
                pet.handle(Event("speech", text))
            time.sleep(0.05)
    except KeyboardInterrupt:
        print()
        ear.close()
        return 0


def for_mimo(text: str, seen_at: float | None, now: float, camera_ready: bool = True) -> bool:
    """Speech counts if a face was seen recently or it starts with "hey MIMO"."""
    if not LISTEN_WHEN_SEEN or not camera_ready:
        return True
    if seen_at is not None and now - seen_at <= SEEN_FOR_S:
        return True
    return _strip_wake(text) is not None or bare_hey(text)


def _load_model_early(pet) -> None:
    warm_up = getattr(pet.answerer, "warm_up", None)
    if warm_up is not None:
        threading.Thread(target=warm_up, name="mimo-model", daemon=True).start()


def run_pi(use_voice: bool, mic_name: str | None) -> int:
    """Run MIMO on the Pi with all its parts."""
    board = Hardware()
    board.open_all()
    for note in board.notes:
        print(f"not connected: {note}")
    if board.light is None:
        print("No light sensor, so MIMO can only show a face.")
    ear = None
    if use_voice:
        ear = MicInput(mic_name)
    pet = Pet(Memory(), Face(board.display), Speaker(Sounds(), Mouth(ear)), head=board.head)
    pet.async_answers = True
    if use_voice:
        _load_model_early(pet)
    senses = DeskSenses(board.light)
    portrait = PortraitSense()
    camera = FaceCamera()
    camera.start()
    pet.face.lively = True
    pet.face.show("idle")
    alone = AloneClock()
    info = InfoScreen(board.status) if board.status is not None else None
    host, ips = machine_addresses()
    if info is not None:
        info.update(status_lines(host, ips, pet.memory.mood, pet.memory.score, CENTER), time.monotonic())
        print(f"Mini PiTFT: {host} {' '.join(ips)}")
    if board.head is not None:
        board.head.sweep()
    if ear is not None:
        ear.start()
    print(f"MIMO is awake. {pet.face.ascii()}  Ctrl-C to quit.")
    seen_at = None
    try:
        while True:
            now = time.monotonic()
            for event in senses.poll():
                pet.handle(event)
            for event in portrait.update(camera.count()):
                pet.handle(event)
            if camera.sure() or camera.percent() >= SEEN_PERCENT:
                seen_at = now
            if ear is not None:
                for text in ear.poll():
                    if not for_mimo(text, seen_at, now, camera.ready):
                        print(f"heard, but no face at MIMO, so ignored: {text}")
                        continue
                    print(f"heard: {text}")
                    pet.handle(Event("speech", text))
            state = alone.update(camera.sure(), now)
            if state == "alone" and not pet.face.alone:
                pet.face.start_alone(now)
            elif state == "here" and pet.face.alone:
                pet.face.show("curious")
            if board.head is not None:
                board.head.see(camera.look(), now)
                board.head.step(now)
            if info is not None:
                angle = board.head.angle if board.head is not None else None
                info.update(status_lines(host, ips, pet.memory.mood, pet.memory.score, angle), now)
            pet.face.tick(attention=senses.attention())
            time.sleep(0.05)
    except KeyboardInterrupt:
        print()
        camera.close()
        if ear is not None:
            ear.close()
        return 0


def run_tune() -> int:
    board = Hardware()
    light = board._try("APDS-9960 light sensor", board._open_light)
    if light is None:
        print(f"not connected: {board.notes[0]}")
        return 1
    senses = DeskSenses(light)
    print("prox = proximity, rest = its resting value, light = brightness, normal = room light")
    print("Ctrl-C to quit.")
    last = 0.0
    try:
        while True:
            now = time.monotonic()
            for event in senses.poll(now):
                print(f"  >>> {event.kind}")
            if now - last >= 0.5 and senses.rest is not None:
                last = now
                prox, level = senses.reading
                ratio = level / senses.normal if senses.normal else 0
                flags = " ".join(
                    name for name, on in (
                        ("HAND", senses.hand),
                        ("TOUCH", senses.touching),
                        ("SHADOW", senses.shadow),
                        ("PRESENT", senses.present),
                    ) if on
                )
                print(
                    f"prox {prox:3d} rest {senses.rest:5.1f} | "
                    f"light {level:5d} normal {senses.normal:7.1f} ({ratio:4.0%}) | {flags}"
                )
            time.sleep(0.05)
    except KeyboardInterrupt:
        print()
        return 0


def run_body() -> int:
    """Check the screens, the head, the sensor, and the camera."""
    board = Hardware()
    board.open_all()
    for note in board.notes:
        print(f"not connected: {note}")
    face = Face(board.display)
    try:
        face.show("curious")
        print("big screen: face")
    except Exception as exc:
        print(f"big screen: {exc}")
    host, ips = machine_addresses()
    info = InfoScreen(board.status) if board.status is not None else None
    if info is not None:
        info.update(status_lines(host, ips, "neutral", 0, CENTER), time.monotonic())
        print(f"small screen: {host} {' '.join(ips)}")
    else:
        print("small screen: not open")
    if board.head is None:
        print("servo: not open")
    else:
        try:
            print("servo: center")
            board.head.glide(CENTER, 0.6)
            time.sleep(0.4)
            print("servo: one side")
            board.head.glide(CENTER - 30, 0.8)
            time.sleep(0.5)
            print("servo: other side")
            board.head.glide(CENTER + 30, 0.9)
            time.sleep(0.5)
            print("servo: center again")
            board.head.glide(CENTER, 0.8)
            face.show("wary", "shake")
            print("servo: refusal shake")
            board.head.gesture("shake", time.monotonic())
            _follow(board.head, SHAKE_S)
            face.show("happy", "pet")
            print("servo: slow shake")
            board.head.gesture("sway", time.monotonic())
            _follow(board.head, SWAY_S)
            board.head.glide(CENTER, 0.6)
            print("servo: back at center")
        except Exception as exc:
            print(f"servo: {exc}")
            try:
                board.head.hold(CENTER)
            except Exception:
                pass
    if board.light is None:
        print("sensor: not open")
    else:
        try:
            prox, level = board.light.read()
            print(f"sensor: proximity {prox}, light {level}")
        except Exception as exc:
            print(f"sensor: {exc}")
    camera = FaceCamera()
    camera.start()
    time.sleep(3.0)
    where = camera.look()
    print(
        f"camera: ready {camera.ready}, {camera.percent()}% person, "
        f"look {where if where is not None else 'nobody'}"
    )
    if camera.note:
        print(f"camera: {camera.note}")
    camera.close()
    print("body check done")
    return 0 if board.head is not None and board.display is not None else 1


def _follow(neck, seconds: float) -> None:
    started = time.monotonic()
    while time.monotonic() - started < seconds:
        neck.step(time.monotonic())
        time.sleep(0.05)


def _print(text: str) -> None:
    try:
        print(text)
    except UnicodeEncodeError:
        print(text.encode("ascii", "replace").decode())


class Pet:
    """Turns each event into a reaction: face, sound, words, and head."""
    def __init__(self, memory, face, speaker, answerer=None, head=None) -> None:
        self.memory = memory
        self.face = face
        self.speaker = speaker
        self.head = head
        self.answerer = answerer if answerer is not None else Answerer()
        self.async_answers = False

    def handle(self, event: Event) -> None:
        reaction = self.memory.react(event)
        if reaction.emotion is not None:
            eyes = self.face.show(reaction.emotion, reaction.gesture or event.kind)
            print(
                f"{event.kind:8} -> {reaction.emotion:8} "
                f"mood {reaction.mood:9} score {reaction.score:+d}  {eyes}"
            )
        else:
            print(f"{event.kind:8} -> mood {reaction.mood:9} score {reaction.score:+d}")
        self._move_head(event, reaction)
        if reaction.ask:
            self._answer(reaction.question or event.text, reaction.emotion)
            return
        if reaction.line:
            print(f"         MIMO says: {reaction.line}")
        self.speaker.react(reaction.emotion, reaction.line)

    def _move_head(self, event: Event, reaction) -> None:
        if self.head is None:
            return
        now = time.monotonic()
        if reaction.gesture == "shake" or reaction.emotion == "angry":
            self.head.gesture("shake", now)
        elif reaction.gesture in ("pet", "touch") or event.kind in ("pet", "touch"):
            self.head.gesture("sway", now)

    def _answer(self, question: str, emotion: str | None) -> None:
        def work() -> None:
            line = self.answerer.ask(question)
            _print(f"         MIMO says: {line}")
            self.speaker.react(emotion, line)

        if self.async_answers:
            threading.Thread(target=work, name="mimo-answer", daemon=True).start()
            return
        work()
