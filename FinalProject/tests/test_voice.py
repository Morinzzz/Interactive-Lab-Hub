"""Tests for the voice, loudness, and hearing."""

import unittest

try:
    import numpy as np
except ImportError:
    np = None

from mimo.app import SEEN_FOR_S, for_mimo
from mimo.ask import JOKES, Answerer, _enough, short, speakable
from mimo.audio import WINDOW, NearVoice, cartoon, level_db, louder

MIC = 16000


def tone(freq, seconds, rate, db):
    t = np.arange(int(seconds * rate)) / rate
    return (10 ** (db / 20) * np.sqrt(2) * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def noise(seconds, rate, db, seed=0):
    rng = np.random.default_rng(seed)
    return (10 ** (db / 20) * rng.standard_normal(int(seconds * rate))).astype(np.float32)


def voice(seconds, db, room_db, seed=1):
    return tone(220, seconds, MIC, db) + noise(seconds, MIC, room_db, seed)


def listen(near, samples, speech=True):
    heard = []
    for start in range(0, len(samples) - WINDOW + 1, WINDOW):
        found = near.feed(samples[start:start + WINDOW], speech)
        if found is not None:
            heard.append(found)
    return heard


@unittest.skipIf(np is None, "numpy is not installed")
class CartoonVoice(unittest.TestCase):
    def test_pitch_goes_up_and_the_clip_gets_shorter(self):
        out = cartoon(tone(200, 1.0, 22050, -10), 22050, pitch=1.5, out_rate=48000)
        self.assertAlmostEqual(len(out) / 48000, 1.1 / 1.5, places=2)
        loudest = np.argmax(np.abs(np.fft.rfft(out))) * 48000 / len(out)
        self.assertAlmostEqual(loudest, 300, delta=3)

    def test_bass_is_cut(self):
        low = cartoon(tone(60, 1.0, 22050, -10), 22050, pitch=1.0, out_rate=22050)
        high = cartoon(tone(1000, 1.0, 22050, -10), 22050, pitch=1.0, out_rate=22050)
        self.assertLess(level_db(low), level_db(high) - 15)


@unittest.skipIf(np is None, "numpy is not installed")
class Loudness(unittest.TestCase):
    def test_quiet_parts_come_up_and_the_peak_is_safe(self):
        loud = tone(300, 0.5, 48000, -6)
        quiet = tone(300, 0.5, 48000, -30)
        out = louder(np.concatenate([loud, quiet]), 48000)
        half = len(loud)
        self.assertLessEqual(float(np.abs(out).max()), 0.98)
        gap_after = level_db(out[:half]) - level_db(out[half:])
        self.assertLess(gap_after, 24 - 10)

    def test_silence_stays_silent(self):
        out = louder(np.zeros(1000, dtype=np.float32), 48000)
        self.assertEqual(float(np.abs(out).max()), 0.0)


@unittest.skipIf(np is None, "numpy is not installed")
class HearingInALoudRoom(unittest.TestCase):
    def test_hears_the_person_at_mimo_over_a_crowd(self):
        near = NearVoice(MIC)
        self.assertEqual(listen(near, noise(25, MIC, -35)), [])
        heard = listen(near, np.concatenate([voice(1.5, -20, -35), noise(2, MIC, -35, seed=2)]))
        self.assertEqual(len(heard), 1)
        self.assertAlmostEqual(heard[0].seconds, 1.5 + 0.3 + 0.2, delta=0.25)
        self.assertGreater(heard[0].over_db, 10)

    def test_ignores_a_voice_across_the_hall(self):
        near = NearVoice(MIC)
        listen(near, noise(25, MIC, -35))
        far = np.concatenate([voice(2.0, -31, -35), noise(2, MIC, -35, seed=2)])
        self.assertEqual(listen(near, far), [])

    def test_a_quiet_room_still_hears_normal_talk(self):
        near = NearVoice(MIC)
        listen(near, noise(5, MIC, -70))
        heard = listen(near, np.concatenate([voice(1.0, -40, -70), noise(1, MIC, -70, seed=2)]))
        self.assertEqual(len(heard), 1)

    def test_a_whisper_far_away_in_a_silent_room_is_not_talk(self):
        near = NearVoice(MIC)
        listen(near, noise(5, MIC, -70))
        self.assertEqual(listen(near, np.concatenate([voice(1.0, -50, -70), noise(1, MIC, -70)])), [])

    def test_a_loud_sound_that_is_not_speech_is_ignored(self):
        near = NearVoice(MIC)
        listen(near, noise(5, MIC, -60), speech=False)
        self.assertEqual(listen(near, voice(1.0, -20, -60), speech=False), [])

    def test_nothing_counts_while_it_is_still_measuring_the_room(self):
        near = NearVoice(MIC)
        self.assertEqual(listen(near, np.concatenate([noise(0.9, MIC, -30), noise(1, MIC, -70)])), [])

    def test_reset_drops_half_a_sentence(self):
        near = NearVoice(MIC)
        listen(near, noise(5, MIC, -60))
        listen(near, voice(0.8, -25, -60))
        self.assertTrue(near.hearing)
        near.reset()
        self.assertEqual(listen(near, noise(1, MIC, -60, seed=3)), [])

    def test_a_quieter_voice_behind_them_does_not_stretch_their_sentence(self):
        near = NearVoice(MIC)
        listen(near, noise(5, MIC, -50))
        heard = listen(near, np.concatenate([
            voice(1.5, -20, -50),
            tone(330, 3.0, MIC, -33) + noise(3.0, MIC, -50, seed=4),
            noise(1, MIC, -50, seed=5),
        ]))
        self.assertGreaterEqual(len(heard), 1)
        self.assertLess(heard[0].seconds, 2.5)

    def test_a_close_voice_counts_even_when_the_room_is_very_loud(self):
        near = NearVoice(MIC)
        self.assertEqual(listen(near, noise(25, MIC, -14)), [])
        heard = listen(near, np.concatenate([voice(1.5, -6, -14), noise(2, MIC, -14, seed=2)]))
        self.assertEqual(len(heard), 1)

    def test_endless_talk_is_cut_at_ten_seconds(self):
        near = NearVoice(MIC)
        listen(near, noise(5, MIC, -60))
        heard = listen(near, np.concatenate([voice(12, -25, -60), noise(1, MIC, -60, seed=3)]))
        self.assertGreaterEqual(len(heard), 1)
        self.assertLessEqual(heard[0].seconds, 10.01)


class OnlyThePersonAtMimo(unittest.TestCase):
    def test_anything_counts_while_a_face_is_there(self):
        self.assertTrue(for_mimo("let's meet the others near the entrance", 100.0, 103.0))

    def test_chatter_with_nobody_in_front_is_ignored(self):
        now = 100.0 + SEEN_FOR_S + 1
        self.assertFalse(for_mimo("let's meet the others near the entrance", 100.0, now))
        self.assertFalse(for_mimo("what is the capital of france?", None, now))

    def test_hi_mimo_always_counts(self):
        self.assertTrue(for_mimo("Hi, Mimo. What is the biggest planet?", None, 500.0))
        self.assertTrue(for_mimo("hey", None, 500.0))

    def test_without_a_camera_mimo_hears_everyone(self):
        self.assertTrue(for_mimo("what is the capital of france?", None, 500.0, camera_ready=False))


class QuestionsAfterTheName(unittest.TestCase):
    def test_the_whole_question_reaches_the_model(self):
        from mimo.memory import Event, Memory

        for said, question in (
            ("Hi, Mimo. What is the biggest planet?", "what is the biggest planet"),
            ("hey mimo can you tell me a joke", "can you tell me a joke"),
            ("hi mimo is it not raining today", "is it not raining today"),
            ("hi me now what is my name", "what is my name"),
        ):
            reaction = Memory().react(Event("speech", said))
            self.assertTrue(reaction.ask, said)
            self.assertEqual(reaction.question, question)


class ShortAnswers(unittest.TestCase):
    def test_one_sentence(self):
        self.assertEqual(
            short("The capital of France is Paris. It is very pretty."),
            "The capital of France is Paris.",
        )

    def test_a_joke_keeps_its_punchline(self):
        self.assertEqual(
            short("Why did the cat sit on the computer? To keep an eye on the mouse! Ha."),
            "Why did the cat sit on the computer? To keep an eye on the mouse!",
        )

    def test_sure_is_not_the_whole_answer(self):
        self.assertEqual(short("Sure! Jupiter is the biggest. It is big."), "Sure! Jupiter is the biggest.")

    def test_a_cut_off_answer_ends_cleanly(self):
        self.assertEqual(
            short("The sky is blue because sunlight bounces off the air, and blue light"),
            "The sky is blue because sunlight bounces off the air.",
        )

    def test_a_decimal_point_is_not_the_end_of_a_sentence(self):
        self.assertEqual(short("Pi is about 3.14 and it never ends. Wow."), "Pi is about 3.14 and it never ends.")

    def test_a_curly_apostrophe_is_kept(self):
        self.assertEqual(speakable("It\u2019s a duck"), "It's a duck")

    def test_labels_copied_from_the_examples_are_dropped(self):
        def poster(url, payload, timeout):
            return "A: A spider has eight legs. Q: What about ants? A: Six."

        self.assertEqual(Answerer(poster=poster).ask("how many legs does a spider have"),
                         "A spider has eight legs.")

    def test_jokes_come_from_the_list_and_change(self):
        def poster(url, payload, timeout):
            raise AssertionError("the model is not asked for jokes")

        answerer = Answerer(poster=poster)
        first = answerer.ask("can you tell me a joke?")
        second = answerer.ask("another joke")
        self.assertIn(first, JOKES)
        self.assertIn(second, JOKES)
        self.assertNotEqual(first, second)

    def test_the_stream_stops_once_the_answer_is_whole(self):
        self.assertFalse(_enough("The biggest planet is Jupiter."))
        self.assertTrue(_enough("The biggest planet is Jupiter. It"))
        self.assertFalse(_enough("Why did the cat sit on the computer? To"))
        self.assertTrue(_enough("A dog has four legs. Q:"))


if __name__ == "__main__":
    unittest.main()
