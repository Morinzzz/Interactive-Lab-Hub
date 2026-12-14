"""Tests for the light sensor events."""

import unittest

from mimo import senses as S
from mimo.senses import DeskSenses

STEP = 0.05
REST = 28
ROOM = 2600


class FakeSensor:
    def __init__(self, scene):
        self.scene = scene
        self.t = 0.0
        self.i = 0

    def read(self):
        self.i += 1
        prox, light = self.scene(self.t)
        prox += (self.i * 7) % 9 - 4
        light += (self.i * 5) % 7 - 3
        return max(0, min(255, int(prox))), max(0, int(light))


def run(scene, seconds, start=0.0, senses=None, sensor=None):
    sensor = sensor or FakeSensor(scene)
    senses = senses or DeskSenses(sensor)
    senses.last_interaction = start
    events = []
    steps = int(round(seconds / STEP))
    for n in range(steps):
        t = start + n * STEP
        sensor.t = t
        for e in senses.poll(t):
            events.append((round(t, 2), e.kind))
    return senses, events


def kinds(events):
    return [k for _, k in events]


def quiet(t):
    return REST, ROOM


def between(t, a, b):
    return a <= t < b


class QuietDesk(unittest.TestCase):
    def test_nothing_happens(self):
        _, events = run(quiet, 120)
        self.assertEqual(events, [])

    def test_no_idle_before_anyone_came(self):
        _, events = run(quiet, 60)
        self.assertNotIn("idle", kinds(events))

    def test_slow_drift_is_not_a_hand(self):
        _, events = run(lambda t: (REST + t * 32 / 120, ROOM), 120)
        self.assertEqual(events, [])

    def test_sunset_is_not_a_person(self):
        _, events = run(lambda t: (REST, ROOM * (1 - 0.4 * t / 300)), 300)
        self.assertEqual(events, [])

    def test_lights_turning_on_is_nothing(self):
        _, events = run(lambda t: (REST, ROOM * (2 if t > 5 else 1)), 30)
        self.assertEqual(events, [])

    def test_no_sensor(self):
        senses = DeskSenses(None)
        self.assertEqual(senses.poll(1.0), [])


class Shadow(unittest.TestCase):
    def test_lean_over_then_leave(self):
        scene = lambda t: (REST, ROOM * (0.5 if between(t, 2, 8) else 1))
        _, events = run(scene, 12)
        self.assertEqual(kinds(events), ["approach", "leave"])
        approach_t, leave_t = events[0][0], events[1][0]
        self.assertAlmostEqual(approach_t, 2 + S.SHADOW_HOLD_S, delta=0.11)
        self.assertAlmostEqual(leave_t, 8 + S.LEAVE_HOLD_S, delta=0.11)

    def test_walking_past_is_ignored(self):
        scene = lambda t: (REST, ROOM * (0.5 if between(t, 2, 2.25) else 1))
        _, events = run(scene, 10)
        self.assertEqual(events, [])

    def test_small_shadow_is_ignored(self):
        scene = lambda t: (REST, ROOM * (0.85 if between(t, 2, 8) else 1))
        _, events = run(scene, 12)
        self.assertEqual(events, [])

    def test_shadow_that_flickers_stays_one_visit(self):
        scene = lambda t: (REST, ROOM * ((0.6 if int(t * 4) % 2 else 0.8) if between(t, 2, 10) else 1))
        _, events = run(scene, 14)
        self.assertEqual(kinds(events), ["approach", "leave"])

    def test_lights_off_becomes_the_new_normal(self):
        def scene(t):
            light = ROOM * (0.5 if t >= 2 else 1)
            if between(t, 80, 85):
                light *= 0.5
            return REST, light

        _, events = run(scene, 90)
        self.assertEqual(kinds(events), ["approach", "leave", "approach", "leave"])
        self.assertAlmostEqual(events[1][0], 2 + S.DIM_MAX_S + S.LEAVE_HOLD_S, delta=0.2)

    def test_too_dark_for_shadows(self):
        scene = lambda t: (REST, 10 * (0.3 if between(t, 2, 8) else 1))
        _, events = run(scene, 12)
        self.assertEqual(events, [])


class Hand(unittest.TestCase):
    def test_a_slower_stroke_is_a_pat(self):
        scene = lambda t: (180 if between(t, 2, 2.6) else REST, ROOM)
        _, events = run(scene, 6)
        self.assertEqual(kinds(events), ["touch", "leave"])

    def test_quick_tap_is_a_poke(self):
        scene = lambda t: (200 if between(t, 2, 2.25) else REST, ROOM)
        _, events = run(scene, 6)
        self.assertEqual(kinds(events), ["poke", "leave"])

    def test_hold_is_a_pet(self):
        scene = lambda t: (180 if between(t, 2, 3.2) else REST, ROOM)
        _, events = run(scene, 6)
        self.assertEqual(kinds(events), ["pet", "leave"])
        self.assertAlmostEqual(events[0][0], 2 + S.PET_HOLD_S, delta=0.11)

    def test_long_hold_pets_again(self):
        scene = lambda t: (180 if between(t, 2, 7.5) else REST, ROOM)
        _, events = run(scene, 10)
        self.assertEqual(kinds(events), ["pet", "pet", "pet", "leave"])

    def test_object_left_on_top(self):
        import contextlib
        import io

        scene = lambda t: (230 if t >= 2 else REST, ROOM)
        with contextlib.redirect_stdout(io.StringIO()):
            senses, events = run(scene, 120)
        self.assertEqual(kinds(events).count("pet"), S.PET_MAX)
        self.assertEqual(kinds(events).count("touch"), 1)
        self.assertNotIn("poke", kinds(events))
        self.assertFalse(senses.hand)
        self.assertGreater(senses.rest, 200)

    def test_three_quick_taps(self):
        scene = lambda t: (200 if any(between(t, s, s + 0.2) for s in (2, 2.6, 3.2)) else REST, ROOM)
        _, events = run(scene, 7)
        self.assertEqual(kinds(events), ["poke", "poke", "poke", "leave"])

    def test_single_noisy_reading_is_not_a_poke(self):
        sensor = FakeSensor(quiet)
        real_read = sensor.read

        def read():
            prox, light = real_read()
            return (250 if sensor.i == 40 else prox), light

        sensor.read = read
        _, events = run(quiet, 6, sensor=sensor)
        self.assertEqual(events, [])

    def test_hand_with_shadow_is_one_visit(self):
        def scene(t):
            light = ROOM * (0.5 if between(t, 2, 6) else 1)
            prox = 190 if between(t, 3, 4.5) else REST
            return prox, light

        _, events = run(scene, 10)
        self.assertEqual(kinds(events), ["approach", "pet", "leave"])

    def test_poke_while_someone_is_there(self):
        def scene(t):
            light = ROOM * (0.5 if between(t, 2, 6) else 1)
            prox = 200 if between(t, 3, 3.2) else REST
            return prox, light

        _, events = run(scene, 9)
        self.assertEqual(kinds(events), ["approach", "poke", "leave"])

    def test_hand_there_at_start(self):
        scene = lambda t: ((150 if t < 2 else REST) if not between(t, 8, 9.5) else 180, ROOM)
        _, events = run(scene, 12)
        self.assertIn("pet", kinds(events))


class RealHands(unittest.TestCase):
    def test_taps_that_only_pull_back_a_little(self):
        def scene(t):
            for start in (2.0, 2.5, 3.0):
                if between(t, start, start + 0.2):
                    return 255, ROOM * 0.5
                if between(t, start + 0.2, start + 0.5):
                    return 100, ROOM
            return REST, ROOM

        _, events = run(scene, 6)
        self.assertEqual(kinds(events), ["touch", "touch", "touch", "leave"])

    def test_a_pat_on_the_sensor_is_not_a_poke(self):
        scene = lambda t: (255 if between(t, 2, 2.7) else REST, ROOM)
        _, events = run(scene, 5)
        self.assertEqual(kinds(events), ["touch", "leave"])

    def test_steady_hold_that_wobbles(self):
        scene = lambda t: ((150 if int(t * 10) % 3 == 0 else 255) if between(t, 2, 5.5) else REST, ROOM)
        _, events = run(scene, 7)
        self.assertEqual(kinds(events), ["touch", "pet", "pet", "leave"])

    def test_hovering_nearby_after_a_tap_does_nothing_more(self):
        def scene(t):
            if between(t, 2, 2.2):
                return 255, ROOM
            if between(t, 2.2, 6):
                return 75, ROOM
            if between(t, 6, 7.5):
                return 255, ROOM
            return REST, ROOM

        _, events = run(scene, 10)
        self.assertEqual(kinds(events), ["touch", "touch", "pet", "leave"])

    def test_hand_that_reflects_light_does_not_fool_the_room_light(self):
        def scene(t):
            if between(t, 2, 4):
                return 255, ROOM * 1.2
            if between(t, 15, 18):
                return REST, ROOM * 0.6
            return REST, ROOM

        _, events = run(scene, 22)
        self.assertEqual(kinds(events), ["touch", "pet", "leave", "approach", "leave"])


class Attention(unittest.TestCase):
    def test_nothing_there(self):
        senses, _ = run(quiet, 3)
        self.assertLess(senses.attention(), 0.1)

    def test_hand_touching(self):
        senses, _ = run(lambda t: (255 if t > 2 else REST, ROOM), 3)
        self.assertGreater(senses.attention(), 0.95)

    def test_deep_shadow(self):
        senses, _ = run(lambda t: (REST, ROOM * (0.5 if t > 2 else 1)), 3)
        self.assertGreater(senses.attention(), 0.95)

    def test_light_shadow_is_half(self):
        senses, _ = run(lambda t: (REST, ROOM * (0.75 if t > 2 else 1)), 3)
        self.assertAlmostEqual(senses.attention(), 0.5, delta=0.05)

    def test_before_any_reading(self):
        self.assertEqual(DeskSenses(None).attention(), 0.0)


class Ignored(unittest.TestCase):
    def test_idle_after_they_go_quiet(self):
        scene = lambda t: (200 if between(t, 2, 2.2) else REST, ROOM)
        _, events = run(scene, 90)
        self.assertEqual(kinds(events), ["poke", "leave", "idle"])
        leave_t = events[1][0]
        self.assertAlmostEqual(events[2][0], leave_t + S.IGNORE_AFTER_S, delta=0.11)

    def test_standing_there_is_not_ignoring_mimo(self):
        scene = lambda t: (REST, ROOM * (0.5 if between(t, 2, 40) else 1))
        _, events = run(scene, 45)
        self.assertEqual(kinds(events), ["approach", "leave"])

    def test_idle_only_once(self):
        scene = lambda t: (200 if between(t, 2, 2.2) else REST, ROOM)
        _, events = run(scene, 200)
        self.assertEqual(kinds(events).count("idle"), 1)

    def test_idle_again_after_new_interaction(self):
        scene = lambda t: (200 if between(t, 2, 2.2) or between(t, 90, 90.2) else REST, ROOM)
        _, events = run(scene, 180)
        self.assertEqual(kinds(events).count("idle"), 2)

    def test_petting_keeps_it_awake(self):
        scene = lambda t: (180 if between(t, 2, 10) else REST, ROOM)
        _, events = run(scene, 25)
        self.assertNotIn("idle", kinds(events))


class SensorErrors(unittest.TestCase):
    def test_warns_when_proximity_sits_at_the_top(self):
        import contextlib
        import io

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            _, events = run(lambda t: (250, ROOM), 10)
        self.assertEqual(events, [])
        self.assertEqual(buf.getvalue().count("can't feel a hand"), 1)

    def test_no_warning_normally(self):
        import contextlib
        import io

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            run(quiet, 30)
        self.assertEqual(buf.getvalue(), "")

    def test_read_error_is_reported_once(self):
        class Broken:
            def read(self):
                raise OSError("I/O error")

        senses = DeskSenses(Broken())
        out = []
        import contextlib
        import io

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            for n in range(20):
                out += senses.poll(n * STEP)
        self.assertEqual(out, [])
        self.assertEqual(buf.getvalue().count("read failed"), 1)


if __name__ == "__main__":
    unittest.main()
