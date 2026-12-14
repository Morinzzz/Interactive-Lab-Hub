"""Turns light sensor readings into events: someone near, a pat, a poke, leaving."""

from __future__ import annotations

import time

from mimo.memory import Event

HAND_ON = 40  # hand about 4-5 cm away
HAND_OFF = 20  # hand moved away
TOUCH_LEVEL = 200  # hand touching the sensor
RELEASE = 0.5  # pulling back this much counts as letting go
NEAR_HOLD_S = 0.4  # hand nearby this long means someone is there
HAND_SAMPLES = 2  # readings in a row before a hand counts
PET_HOLD_S = 1.0  # a pet lasts longer than a tap
STROKE_S = 0.35  # shorter than this is a poke
PET_REPEAT_S = 2.0  # time between pets while the hand stays
PET_MAX = 4  # most pets per hold
HAND_MAX_S = 30.0  # close this long means an object, not a hand
PROX_TOP = 255  # highest proximity reading

SHADOW_ON = 0.75  # darker than 75% of normal means someone is near
SHADOW_OFF = 0.88  # back above 88% means they left
SHADOW_HOLD_S = 0.4  # a shadow must last this long
DIM_MAX_S = 60.0  # dim this long means the room got darker
MIN_LIGHT = 30  # too dark to see shadows

LEAVE_HOLD_S = 1.0  # gone this long means they left
IGNORE_AFTER_S = 60.0  # alone this long means MIMO is ignored

# how fast MIMO learns the room's normal light and distance
LEARN_FAST_S = 1.0
LEARN_SLOW_S = 10.0


def _blend(dt: float, seconds: float) -> float:
    return min(1.0, dt / seconds)


class DeskSenses:
    """Learns the room and reports events from the light sensor."""
    def __init__(self, sensor) -> None:
        self.sensor = sensor
        self.rest: float | None = None
        self.normal: float | None = None
        self.last_time: float | None = None
        self.reading = (0, 0)

        self.hand = False
        self.touched = False
        self.touching = False
        self.hand_count = 0
        self.hand_since = 0.0
        self.pets = 0
        self.peak = 0.0
        self.valley = 0.0
        self.near = False
        self.near_since: float | None = None

        self.shadow = False
        self.dark_since: float | None = None
        self.dim_since: float | None = None

        self.present = False
        self.clear_since: float | None = None
        self.was_engaged = False
        self.idle_sent = False
        self.last_interaction = time.monotonic()
        self.high_since: float | None = None
        self._warned = False
        self._warned_high = False

    def poll(self, now: float | None = None) -> list[Event]:
        now = time.monotonic() if now is None else now
        if self.sensor is None:
            return []
        try:
            prox, light = self.sensor.read()
        except Exception as exc:
            self._warn(exc)
            return []
        self.reading = (prox, light)
        dt = 0.0 if self.last_time is None else now - self.last_time
        self.last_time = now

        events: list[Event] = []
        events.extend(self._hand(now, prox, dt))
        self._check_rest(now)
        self._shadow(now, light, dt)
        events.extend(self._presence(now))
        if (
            self.was_engaged
            and not self.present
            and not self.idle_sent
            and now - self.last_interaction >= IGNORE_AFTER_S
        ):
            self.idle_sent = True
            events.append(Event("idle"))
        return events

    def attention(self) -> float:
        if self.rest is None or self.normal is None:
            return 0.0
        prox, light = self.reading
        hand = (prox - self.rest) / max(1.0, PROX_TOP - self.rest)
        shade = 0.0
        if self.normal >= MIN_LIGHT:
            shade = (1 - light / self.normal) / 0.5
        return max(0.0, min(1.0, max(hand, shade)))

    def _hand(self, now: float, prox: int, dt: float) -> list[Event]:
        if self.rest is None:
            self.rest = float(prox)
        level = prox - self.rest

        if level < HAND_OFF:
            self.near_since = None
        elif self.near_since is None:
            self.near_since = now
        self.near = self.near_since is not None and now - self.near_since >= NEAR_HOLD_S

        if not self.hand:
            if level >= max(HAND_ON, self.valley + HAND_ON):
                self.hand_count += 1
                if self.hand_count == 1:
                    self.hand_since = now
                if self.hand_count >= HAND_SAMPLES:
                    self.hand = True
                    self.pets = 0
                    self.peak = level
                    self.touched = False
                    return self._touch(now, level)
                return []
            self.hand_count = 0
            self.touching = False
            self.valley = min(self.valley, level)
            seconds = LEARN_FAST_S if level < 0 else LEARN_SLOW_S
            self.rest += (prox - self.rest) * _blend(dt, seconds)
            return []

        self.peak = max(self.peak, level)
        if level < HAND_OFF or level < self.peak * RELEASE:
            was_touch = self.touched
            self.hand = False
            self.touching = False
            self.touched = False
            self.hand_count = 0
            self.valley = max(0.0, level)
            if self.pets == 0 and not was_touch:
                self._notice(now)
                held = now - self.hand_since
                if held >= STROKE_S:
                    return [Event("touch")]
                return [Event("poke")]
            return []

        held = now - self.hand_since
        if held >= HAND_MAX_S:
            self.rest = float(prox)
            self.hand = False
            self.touching = False
            self.touched = False
            self.hand_count = 0
            self.valley = 0.0
            return []
        events = self._touch(now, level)
        if self.pets < PET_MAX and held >= PET_HOLD_S + self.pets * PET_REPEAT_S:
            self.pets += 1
            self._notice(now)
            events.append(Event("pet"))
        return events

    def _shadow(self, now: float, light: int, dt: float) -> None:
        if self.normal is None:
            self.normal = float(light)
        if self.normal < MIN_LIGHT:
            self.shadow = False
            self.dark_since = None
            self.dim_since = None
            self.normal += (light - self.normal) * _blend(dt, LEARN_FAST_S)
            return

        ratio = light / self.normal
        if ratio >= SHADOW_OFF:
            self.shadow = False
            self.dark_since = None
            self.dim_since = None
            if not self.present:
                seconds = LEARN_FAST_S if ratio > 1 else LEARN_SLOW_S
                self.normal += (light - self.normal) * _blend(dt, seconds)
            return

        if self.dim_since is None:
            self.dim_since = now
        if ratio < SHADOW_ON and self.dark_since is None:
            self.dark_since = now
        if self.dark_since is not None and now - self.dark_since >= SHADOW_HOLD_S:
            self.shadow = True

        if now - self.dim_since >= DIM_MAX_S and not self.hand:
            self.normal = float(light)
            self.shadow = False
            self.dark_since = None
            self.dim_since = None

    def _presence(self, now: float) -> list[Event]:
        if self.hand or self.near or self.shadow:
            self.clear_since = None
            if not self.present:
                self.present = True
                if not self.hand:
                    self._notice(now)
                    return [Event("approach")]
            return []
        if not self.present:
            return []
        if self.clear_since is None:
            self.clear_since = now
        if now - self.clear_since >= LEAVE_HOLD_S:
            self.present = False
            self.clear_since = None
            self.last_interaction = now
            return [Event("leave")]
        return []

    def _check_rest(self, now: float) -> None:
        if self.rest < PROX_TOP - HAND_ON:
            self.high_since = None
            return
        if self.high_since is None:
            self.high_since = now
        elif now - self.high_since >= 5.0 and not self._warned_high:
            self._warned_high = True
            print(
                f"Proximity stays at {self.rest:.0f} with no hand, so MIMO can't feel a hand. "
                "Uncover the sensor, or lower PROX_GAIN in mimo/hardware.py."
            )

    def _touch(self, now: float, level: float) -> list[Event]:
        self.touching = level >= TOUCH_LEVEL
        if not self.touching or self.touched:
            return []
        self.touched = True
        self._notice(now)
        return [Event("touch")]

    def _notice(self, now: float) -> None:
        self.was_engaged = True
        self.idle_sent = False
        self.last_interaction = now

    def _warn(self, exc: Exception) -> None:
        if self._warned:
            return
        self._warned = True
        print(f"light sensor read failed: {exc}")
