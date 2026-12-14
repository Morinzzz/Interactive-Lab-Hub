"""Tests for questions, answers, faces, and touch."""

import time
import unittest

from mimo.app import Pet
from mimo.ask import Answerer
from mimo.expression import EYES
from mimo.memory import Event, Memory
from mimo.vision import PortraitSense


class FakeFace:
    def show(self, emotion, event=None):
        return EYES[emotion]


class FakeSpeaker:
    def __init__(self):
        self.jobs = []

    def react(self, emotion, line):
        self.jobs.append((emotion, line))


class FakeAnswerer:
    def __init__(self, line="Four."):
        self.line = line
        self.asked = []

    def ask(self, question):
        self.asked.append(question)
        return self.line


class Questions(unittest.TestCase):
    def test_how_are_you_stays_a_mood(self):
        reaction = Memory().react(Event("speech", "how are you"))
        self.assertFalse(reaction.ask)
        self.assertEqual(reaction.line, "I'm okay.")

    def test_a_real_question_is_sent_to_the_model(self):
        memory = Memory()
        before = memory.score
        reaction = memory.react(Event("speech", "what is two plus two"))
        self.assertTrue(reaction.ask)
        self.assertIsNone(reaction.line)
        self.assertEqual(reaction.emotion, "curious")
        self.assertEqual(memory.score, before)

    def test_a_question_mark_is_enough(self):
        self.assertTrue(Memory().react(Event("speech", "really?")).ask)

    def test_a_statement_is_not_a_question(self):
        reaction = Memory().react(Event("speech", "the lamp is on"))
        self.assertFalse(reaction.ask)
        self.assertEqual(reaction.line, "I heard you.")

    def test_a_follow_up_plan_is_sent_to_the_model(self):
        memory = Memory()
        memory.react(Event("speech", "can you help me plan my sunday"))
        follow = memory.react(Event("speech", "i would like to finish my homework"))
        self.assertTrue(follow.ask)
        self.assertEqual(follow.question, "i would like to finish my homework")

    def test_pet_speaks_the_models_answer(self):
        answerer = FakeAnswerer("It is four.")
        speaker = FakeSpeaker()
        pet = Pet(Memory(), FakeFace(), speaker, answerer)
        pet.handle(Event("speech", "what is two plus two?"))
        self.assertEqual(answerer.asked, ["what is two plus two?"])
        self.assertEqual(speaker.jobs, [("curious", "It is four.")])


class AnswererTest(unittest.TestCase):
    def test_uses_the_reply(self):
        def poster(url, payload, timeout):
            self_url = url
            assert self_url.endswith("/api/generate")
            assert payload["think"] is False
            assert payload["prompt"] == "why is the sky blue"
            return "  Because of the air.  "

        line = Answerer(poster=poster).ask("why is the sky blue")
        self.assertEqual(line, "Because of the air.")

    def test_drops_a_thinking_trace(self):
        def poster(url, payload, timeout):
            return "<think>long</think>Blue."

        self.assertEqual(Answerer(poster=poster).ask("why"), "Blue.")

    def test_failure_is_a_short_apology(self):
        def poster(url, payload, timeout):
            raise TimeoutError("ollama is slow")

        self.assertEqual(Answerer(poster=poster).ask("why"), "I think it is something small and nice.")

    def test_a_refusal_is_replaced_with_a_real_answer(self):
        replies = iter(["I don't know.", "Sunday morning is for the park."])

        def poster(url, payload, timeout):
            return next(replies)

        self.assertEqual(
            Answerer(poster=poster).ask("plan my sunday"),
            "Sunday morning is for the park.",
        )

    def test_emoji_is_left_out_of_the_answer(self):
        def poster(url, payload, timeout):
            return "I am two. \U0001f43e"

        self.assertEqual(Answerer(poster=poster).ask("how old are you"), "I am two.")


class Portrait(unittest.TestCase):
    def test_one_event_when_a_face_appears_and_leaves(self):
        from mimo.vision import GONE_HOLD_S

        sense = PortraitSense()
        self.assertEqual(sense.update(0, now=0), [])
        appeared = sense.update(1, now=1)
        self.assertEqual([e.kind for e in appeared], ["portrait"])
        self.assertEqual(sense.update(2, now=1.2), [])
        self.assertEqual(sense.update(0, now=1.4), [])
        self.assertEqual(sense.update(1, now=1.6), [])
        self.assertEqual(sense.update(0, now=2), [])
        self.assertEqual(sense.update(0, now=8), [])
        self.assertEqual(sense.update(1, now=9), [])
        self.assertEqual(sense.update(0, now=20), [])
        gone = sense.update(0, now=20 + GONE_HOLD_S)
        self.assertEqual([e.kind for e in gone], ["portrait_gone"])

    def test_seeing_someone_does_not_change_the_mood_score(self):
        memory = Memory()
        reaction = memory.react(Event("portrait", "1"))
        self.assertEqual(reaction.line, "I see you.")
        self.assertEqual(memory.score, 0)
        self.assertIsNone(memory.react(Event("portrait_gone")).emotion)
        again = memory.react(Event("portrait", "1"))
        self.assertIsNone(again.line)

    def test_a_small_dip_does_not_forget_the_person(self):
        from mimo.vision import SURE_WINDOW, FaceCamera

        camera = FaceCamera()
        for _ in range(SURE_WINDOW):
            camera.record(True)
        self.assertTrue(camera.sure())
        for _ in range(SURE_WINDOW // 2):
            camera.record(False)
        self.assertTrue(camera.sure())
        for _ in range(SURE_WINDOW):
            camera.record(False)
        self.assertFalse(camera.sure())

    def test_background_flicker_is_not_a_person(self):
        from mimo.vision import SURE_WINDOW, AloneClock, is_sure

        flicker = [True] + [False] * (SURE_WINDOW - 1)
        self.assertFalse(is_sure(flicker))
        steady = [True] * SURE_WINDOW
        self.assertTrue(is_sure(steady))
        mixed = [True] * 10 + [False] * 10
        self.assertFalse(is_sure(mixed))

    def test_idle_waits_about_a_minute_without_a_person(self):
        from mimo.vision import ALONE_AFTER_S, AloneClock

        clock = AloneClock()
        self.assertEqual(clock.update(False, 0), "wait")
        self.assertEqual(clock.update(False, ALONE_AFTER_S - 1), "wait")
        self.assertEqual(clock.update(False, ALONE_AFTER_S), "alone")
        self.assertEqual(clock.update(True, ALONE_AFTER_S + 5), "here")
        self.assertEqual(clock.update(False, ALONE_AFTER_S + 20), "wait")
        self.assertEqual(clock.update(False, ALONE_AFTER_S + 5 + ALONE_AFTER_S), "alone")

    def test_stop_that_wears_off_by_itself(self):
        memory = Memory()
        self.assertEqual(memory.react(Event("poke")).line, "Stop that.")
        started = memory.calm_at
        self.assertEqual(memory.react(Event("poke")).line, "Stop that.")
        self.assertEqual(memory.calm_at, started)
        memory.calm_at = time.monotonic() - 1
        self.assertEqual(memory.react(Event("poke")).line, "Hey.")


class Touch(unittest.TestCase):
    def test_a_few_pats_nod_and_too_many_shake(self):
        memory = Memory()
        first = memory.react(Event("touch"))
        self.assertEqual((first.line, first.gesture, first.emotion), ("Mmm.", "pet", "happy"))
        memory.react(Event("pet"))
        self.assertEqual(memory.pats, 1)
        for _ in range(4):
            later = memory.react(Event("touch"))
            self.assertEqual(later.gesture, "pet")
        shake = memory.react(Event("touch"))
        self.assertEqual((shake.line, shake.gesture, shake.emotion), ("That's enough.", "shake", "wary"))
        self.assertEqual(memory.score, 5)
        again = memory.react(Event("touch"))
        self.assertEqual(again.gesture, "shake")
        self.assertIsNone(again.line)
        started = memory.calm_at
        self.assertEqual(memory.react(Event("touch")).gesture, "shake")
        self.assertEqual(memory.calm_at, started)
        memory.calm_at = time.monotonic() - 1
        calmed = memory.react(Event("touch"))
        self.assertEqual((calmed.line, calmed.gesture), ("Mmm.", "pet"))

    def test_a_pat_forgives_a_bad_mood(self):
        memory = Memory()
        memory.score = -4
        memory.calm_at = time.monotonic() + 30
        reaction = memory.react(Event("touch"))
        self.assertEqual((reaction.emotion, reaction.gesture, reaction.line), ("happy", "pet", "Mmm."))
        self.assertGreaterEqual(memory.score, 1)
        self.assertEqual(memory.calm_at, 0.0)


class Wake(unittest.TestCase):
    def test_hi_alone_is_just_hello(self):
        reaction = Memory().react(Event("speech", "hi"))
        self.assertFalse(reaction.ask)
        self.assertEqual(reaction.line, "Hi.")

    def test_hi_mimo_starts_listening(self):
        memory = Memory()
        reaction = memory.react(Event("speech", "hi mimo"))
        self.assertEqual(reaction.line, "I'm listening.")
        self.assertFalse(reaction.ask)
        self.assertTrue(memory.listening)
        follow = memory.react(Event("speech", "tell me a joke"))
        self.assertTrue(follow.ask)
        self.assertEqual(follow.question, "tell me a joke")
        self.assertFalse(memory.listening)

    def test_a_question_in_the_same_sentence_is_asked_immediately(self):
        reaction = Memory().react(Event("speech", "hey mimo what is two plus two"))
        self.assertTrue(reaction.ask)
        self.assertEqual(reaction.question, "what is two plus two")

    def test_vosk_mishearings_still_wake(self):
        for heard in (
            "hi me", "hey memo", "high me mo", "hi my mo", "hay nemo",
            "hey my", "hey more", "hey mom", "hey mine", "hey know", "hey man",
        ):
            reaction = Memory().react(Event("speech", heard))
            self.assertEqual(reaction.line, "I'm listening.", heard)

    def test_hey_alone_still_wakes_when_the_name_is_dropped(self):
        memory = Memory()
        memory.score = -3
        reaction = memory.react(Event("speech", "hey"))
        self.assertEqual(reaction.line, "I'm listening.")
        self.assertTrue(memory.listening)

    def test_hey_how_are_you_stays_a_mood(self):
        reaction = Memory().react(Event("speech", "hey how are you"))
        self.assertFalse(reaction.ask)
        self.assertEqual(reaction.line, "I'm okay.")

    def test_misheard_hi_mimo_listens_even_when_annoyed(self):
        for heard in ("hi me", "hey me now", "hi me know", "i'm a mom", "jaime mom", "hi jaime not"):
            memory = Memory()
            memory.score = -5
            reaction = memory.react(Event("speech", heard))
            self.assertEqual(reaction.line, "I'm listening.", heard)
            self.assertFalse(reaction.ask)
            self.assertTrue(memory.listening)

    def test_the_question_after_hi_mimo_is_asked(self):
        memory = Memory()
        memory.score = -4
        self.assertEqual(memory.react(Event("speech", "hi me")).line, "I'm listening.")
        follow = memory.react(Event("speech", "can you answer my question"))
        self.assertTrue(follow.ask)
        self.assertEqual(follow.question, "can you answer my question")

    def test_room_noise_does_not_eat_the_question(self):
        memory = Memory()
        memory.react(Event("speech", "hi mimo"))
        ignored = memory.react(Event("speech", "by"))
        self.assertFalse(ignored.ask)
        self.assertIsNone(ignored.line)
        self.assertTrue(memory.listening)
        follow = memory.react(Event("speech", "can you answer my question"))
        self.assertTrue(follow.ask)

    def test_hey_plus_a_question_is_asked_when_the_name_is_dropped(self):
        reaction = Memory().react(Event("speech", "hey what is two plus two"))
        self.assertTrue(reaction.ask)
        self.assertEqual(reaction.question, "what is two plus two")


class ScoldingWords(unittest.TestCase):
    def test_a_short_scolding_is_a_poke(self):
        for said in ("stop it", "Stop!", "don't do that", "don't touch me", "bad mimo", "go away", "no stop"):
            memory = Memory()
            reaction = memory.react(Event("speech", said))
            self.assertEqual(memory.score, -1, said)
            self.assertIn(reaction.emotion, ("hurt", "angry"), said)

    def test_everyday_sentences_are_not_a_scolding(self):
        for said in ("i don't know", "not bad", "no problem", "there is no milk left", "that movie was bad but fun"):
            memory = Memory()
            reaction = memory.react(Event("speech", said))
            self.assertEqual(memory.score, 0, said)
            self.assertNotIn(reaction.emotion, ("hurt", "angry"), said)
