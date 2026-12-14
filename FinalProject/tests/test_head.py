"""Tests for the head movement."""

import unittest

from mimo.app import Pet
from mimo.expression import EYES
from mimo.head import CENTER, LIMIT, RETURN_AFTER_S, HeadMotion
from mimo.memory import Event, Memory
from mimo.vision import FaceCamera


def _roll(head: HeadMotion, seconds: float, offset) -> float:
    start = 0.0 if head._last is None else head._last
    if head._last is None:
        head.see(offset, start)
        head.step(start)
    t = start
    end = start + seconds
    angle = head.angle
    while t < end - 1e-9:
        t = min(end, t + 0.05)
        head.see(offset, t)
        angle = head.step(t)
    return angle


class Aiming(unittest.TestCase):
    def test_a_face_on_the_right_stops_at_the_limit(self):
        head = HeadMotion()
        self.assertEqual(_roll(head, 1.0, 1.0), CENTER + LIMIT)

    def test_a_face_on_the_left_turns_the_other_way(self):
        head = HeadMotion()
        angle = _roll(head, 0.4, -1.0)
        self.assertLess(angle, CENTER - 10)
        self.assertGreaterEqual(angle, CENTER - LIMIT)

    def test_a_small_offset_does_not_twitch(self):
        head = HeadMotion()
        self.assertEqual(_roll(head, 1.0, 0.05), CENTER)

    def test_the_head_waits_then_returns_to_center(self):
        head = HeadMotion()
        turned = _roll(head, 0.5, 1.0)
        self.assertGreater(turned, CENTER + 10)
        self.assertEqual(_roll(head, 2.0, None), turned)
        self.assertEqual(_roll(head, RETURN_AFTER_S + 1.5, None), CENTER)

    def test_a_refusal_shakes_and_a_pat_is_slower(self):
        shake = HeadMotion()
        sway = HeadMotion()
        shake.gesture("shake", 0.0)
        sway.gesture("sway", 0.0)
        shake.step(0.0)
        sway.step(0.0)
        self.assertGreater(abs(shake.step(0.15) - CENTER), abs(sway.step(0.15) - CENTER) + 4)

    def test_a_shake_stays_inside_the_range(self):
        head = HeadMotion()
        head.angle = CENTER + LIMIT
        head.gesture("shake", 0.0)
        for i in range(40):
            angle = head.step(i * 0.05)
            self.assertGreaterEqual(angle, CENTER - LIMIT)
            self.assertLessEqual(angle, CENTER + LIMIT)


class WhatMovesTheNeck(unittest.TestCase):
    def test_a_pat_sways_and_a_poke_shakes(self):
        neck = _Neck()
        pet = Pet(Memory(), _Face(), _Speaker(), head=neck)
        pet.handle(Event("touch"))
        pet.handle(Event("poke"))
        self.assertEqual(neck.calls, ["sway"])
        pet.handle(Event("poke"))
        self.assertEqual(neck.calls, ["sway", "shake"])

    def test_too_many_pats_shake(self):
        neck = _Neck()
        pet = Pet(Memory(), _Face(), _Speaker(), head=neck)
        for _ in range(6):
            pet.handle(Event("touch"))
        self.assertEqual(neck.calls, ["sway", "sway", "sway", "sway", "sway", "shake"])


class WhereTheyAre(unittest.TestCase):
    def test_the_camera_reports_which_side_and_clears_it(self):
        camera = FaceCamera()
        camera.record(True, 0.4)
        camera.record(True, 0.8)
        self.assertAlmostEqual(camera.look(), 0.4 * 0.35 + 0.8 * 0.65)
        camera.record(False)
        self.assertIsNone(camera.look())


class _Neck:
    def __init__(self) -> None:
        self.calls = []

    def gesture(self, name, now) -> None:
        self.calls.append(name)


class _Face:
    def show(self, emotion, event=None):
        return EYES[emotion]


class _Speaker:
    def react(self, emotion, line) -> None:
        return None
