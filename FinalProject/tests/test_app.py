"""Tests for the mood story, the face, and the speaker."""

import threading
import time
import unittest
import wave

from mimo.app import DEMO, Pet
from mimo.expression import EYES, SOUNDS, Face, Sounds
from mimo.memory import Event, Memory, Reaction
from mimo.voice import Speaker


class MemoryStory(unittest.TestCase):
    def test_demo_story(self):
        memory = Memory()
        shown = "idle"
        for kind, text, emotion, score in DEMO:
            reaction = memory.react(Event(kind, text))
            if reaction.emotion is not None:
                shown = reaction.emotion
            self.assertEqual((shown, memory.score), (emotion, score), f"{kind} {text}")

    def test_no_ears_left(self):
        self.assertNotIn("ears", Reaction.__dataclass_fields__)

    def test_petting_makes_it_friendly(self):
        memory = Memory()
        for _ in range(3):
            memory.react(Event("pet"))
        self.assertEqual(memory.mood, "friendly")

    def test_poking_makes_it_annoyed(self):
        memory = Memory()
        for _ in range(3):
            memory.react(Event("poke"))
        self.assertEqual(memory.mood, "annoyed")

    def test_first_poke_after_petting_hurts(self):
        memory = Memory()
        memory.react(Event("pet"))
        self.assertEqual(memory.react(Event("poke")).emotion, "hurt")

    def test_score_stays_in_range(self):
        memory = Memory()
        for _ in range(20):
            memory.react(Event("poke"))
        self.assertEqual(memory.score, -5)
        for _ in range(30):
            memory.pats = 0
            memory.react(Event("pet"))
        self.assertEqual(memory.score, 5)

    def test_every_sensor_event_is_handled(self):
        memory = Memory()
        for kind in ("approach", "pet", "poke", "touch", "portrait", "leave", "idle"):
            reaction = memory.react(Event(kind))
            if reaction.emotion is not None:
                self.assertIn(reaction.emotion, EYES)


class FakeFace:
    def __init__(self):
        self.shown = []
        self.alone = False

    def show(self, emotion, event=None):
        self.alone = False
        self.shown.append(emotion)
        return EYES[emotion]

    def start_alone(self):
        self.alone = True


class FakeSpeaker:
    def __init__(self):
        self.jobs = []

    def react(self, emotion, line):
        self.jobs.append((emotion, line))


class PetTest(unittest.TestCase):
    def test_reaction_reaches_face_and_speaker(self):
        face, speaker = FakeFace(), FakeSpeaker()
        pet = Pet(Memory(), face, speaker)
        pet.handle(Event("approach"))
        self.assertEqual(face.shown, ["curious"])
        self.assertEqual(speaker.jobs, [("curious", "Oh, hi.")])

    def test_leave_does_not_start_the_alone_scenes(self):
        face, speaker = FakeFace(), FakeSpeaker()
        pet = Pet(Memory(), face, speaker)
        pet.handle(Event("leave"))
        self.assertEqual(face.shown, [])
        self.assertFalse(face.alone)
        self.assertEqual(speaker.jobs, [(None, None)])


class SlowSounds:
    def __init__(self, seconds):
        self.seconds = seconds
        self.played = []

    def play(self, emotion):
        time.sleep(self.seconds)
        self.played.append(emotion)


class FakeEar:
    def __init__(self):
        self.muted = False
        self.log = []

    def mute(self):
        self.muted = True
        self.log.append("mute")

    def unmute(self):
        self.muted = False
        self.log.append("unmute")


class FakeMouth:
    def __init__(self, ear=None):
        self.ear = ear
        self.said = []
        self.muted_while_talking = []

    def warm_up(self):
        pass

    def say(self, text):
        self.said.append(text)
        if self.ear is not None:
            self.muted_while_talking.append(self.ear.muted)


class SpeakerTest(unittest.TestCase):
    def test_does_not_block(self):
        speaker = Speaker(SlowSounds(0.3), FakeMouth())
        start = time.monotonic()
        speaker.react("happy", "Hi.")
        self.assertLess(time.monotonic() - start, 0.05)
        self.assertTrue(speaker.wait(5))

    def test_plays_sound_then_line(self):
        sounds, mouth = SlowSounds(0), FakeMouth()
        speaker = Speaker(sounds, mouth)
        speaker.react("happy", "Thanks.")
        self.assertTrue(speaker.wait(5))
        self.assertEqual(sounds.played, ["happy"])
        self.assertEqual(mouth.said, ["Thanks."])

    def test_skips_old_reactions_when_busy(self):
        sounds, mouth = SlowSounds(0.3), FakeMouth()
        speaker = Speaker(sounds, mouth)
        speaker.react("curious", "Oh, hi.")
        time.sleep(0.1)
        speaker.react("hurt", "Hey.")
        speaker.react("angry", "Stop that.")
        self.assertTrue(speaker.wait(5))
        self.assertEqual(sounds.played, ["curious", "angry"])
        self.assertEqual(mouth.said, ["Oh, hi.", "Stop that."])

    def test_mic_is_muted_while_talking(self):
        ear = FakeEar()
        mouth = FakeMouth(ear)
        speaker = Speaker(SlowSounds(0), mouth)
        speaker.react("happy", "Thanks.")
        self.assertTrue(speaker.wait(5))
        self.assertEqual(mouth.muted_while_talking, [True])
        self.assertEqual(ear.log, ["mute", "unmute"])

    def test_error_does_not_kill_the_thread(self):
        class BadSounds:
            def play(self, emotion):
                raise RuntimeError("no speaker")

        mouth = FakeMouth()
        speaker = Speaker(BadSounds(), mouth)
        speaker.react("happy", "one")
        self.assertTrue(speaker.wait(5))
        speaker.react(None, "two")
        self.assertTrue(speaker.wait(5))
        self.assertEqual(mouth.said, ["two"])

    def test_nothing_to_say(self):
        sounds = SlowSounds(0)
        speaker = Speaker(sounds, FakeMouth())
        speaker.react(None, None)
        self.assertTrue(speaker.wait(1))
        self.assertEqual(sounds.played, [])


class CountingDisplay:
    def __init__(self):
        self.draws = 0

    def image(self, image, rotation):
        self.draws += 1


def pillow_missing():
    try:
        import PIL
    except ImportError:
        return True
    return False


@unittest.skipIf(pillow_missing(), "Pillow not installed")
class LiveFace(unittest.TestCase):
    def face(self):
        display = CountingDisplay()
        face = Face(display)
        face._next_blink = 1e9
        return face, display

    def test_poke_flinches_even_when_already_angry(self):
        face, display = self.face()
        face.show("angry", "poke", now=10.0)
        face.show("angry", "poke", now=11.0)
        self.assertEqual(display.draws, 2)
        self.assertEqual(face.reacting, "poke")
        face.tick(11.1)
        self.assertEqual(display.draws, 2)
        face.tick(11.3)
        self.assertEqual(display.draws, 3)
        self.assertIsNone(face.reacting)

    def test_pet_squints(self):
        face, display = self.face()
        face.show("happy", "pet", now=10.0)
        self.assertEqual(face.reacting, "pet")
        face.tick(10.7)
        self.assertIsNone(face.reacting)

    def test_eyes_follow_the_hand(self):
        face, display = self.face()
        face.tick(1.0, attention=0.0)
        self.assertEqual(display.draws, 0)
        face.tick(1.1, attention=0.6)
        self.assertEqual(face.focus, 2)
        face.tick(1.2, attention=0.62)
        self.assertEqual(display.draws, 1)
        face.tick(1.3, attention=1.0)
        self.assertEqual(face.focus, 3)
        face.tick(1.4, attention=0.0)
        self.assertEqual(face.focus, 0)
        self.assertEqual(display.draws, 3)

    def test_wary_eyes_are_the_same_size(self):
        from mimo.expression import draw_face

        for scheme, left, right in (
            ("pitft", (78, 58), (162, 58)),
            ("hct", (320, 236), (480, 236)),
        ):
            image = draw_face("wary", blink=False, scheme=scheme)
            gap = sum(abs(image.getpixel(left)[i] - image.getpixel(right)[i]) for i in range(3))
            self.assertLess(gap, 40, scheme)

    def test_leaving_plays_different_beats(self):
        from mimo.expression import ALONE_SCENE_S, draw_face, idle_pose

        face, display = self.face()
        face.start_alone(now=10.0)
        self.assertTrue(face.alone)
        self.assertGreaterEqual(display.draws, 1)
        first = idle_pose("look", 0.1)["gaze"]
        later = idle_pose("chase", 0.5)
        self.assertNotEqual(first, later["gaze"])
        self.assertEqual(later["prop"][0], "butterfly")
        yawn = idle_pose("yawn", 0.5)
        self.assertGreater(yawn["lid"], 0.5)
        face.show("curious", "approach", now=30.0)
        self.assertFalse(face.alone)
        held = display.draws
        face.tick(30.2)
        self.assertEqual(display.draws, held)
        big = draw_face("idle", False, scheme="hct", pose=idle_pose("chase", 0.4))
        self.assertEqual(big.size, (800, 480))
        self.assertEqual(face._scene(10.0 + ALONE_SCENE_S)[0], "hum")

    def test_no_redraw_when_nothing_changes(self):
        face, display = self.face()
        for n in range(100):
            face.tick(1.0 + n * 0.05, attention=0.02)
        self.assertEqual(display.draws, 0)

    def test_every_size_draws(self):
        from mimo.expression import draw_face

        for emotion in EYES:
            for focus in range(4):
                for blink in (False, True):
                    for smile in (False, True):
                        self.assertEqual(draw_face(emotion, blink, focus, smile).size, (240, 135))


class FaceTest(unittest.TestCase):
    def test_blinks_then_opens(self):
        face = Face()
        drawn = []
        face._draw = lambda: drawn.append(face._blink)
        start = time.monotonic()
        face._next_blink = start + 4.0
        face.tick(start + 1.0)
        self.assertNotIn(True, drawn)
        face.tick(start + 4.05)
        self.assertIn(True, drawn)
        self.assertFalse(face._blink)
        self.assertAlmostEqual(face._next_blink, start + 4.05 + 1.4)

    def test_every_emotion_draws(self):
        try:
            import PIL
        except ImportError:
            self.skipTest("Pillow not installed")
        from mimo.expression import draw_face

        for emotion in EYES:
            for blink in (False, True):
                image = draw_face(emotion, blink)
                self.assertEqual(image.size, (240, 135))


class SoundFiles(unittest.TestCase):
    def test_a_sound_for_every_emotion(self):
        for emotion in EYES:
            if emotion == "idle":
                continue
            path = SOUNDS / f"{emotion}.wav"
            self.assertTrue(path.is_file(), f"missing {path.name}, run make_sounds.py")
            with wave.open(str(path)) as f:
                self.assertGreater(f.getnframes(), 0)

    def test_missing_sound_is_skipped(self):
        Sounds().play("no-such-emotion")


if __name__ == "__main__":
    unittest.main()
