"""Turns MIMO's head with the servo: follow a face, shake, and sway."""

from __future__ import annotations

import math

CHANNEL = 0  # servo plug on the Servo pHAT
CENTER = 100.0  # head facing forward
TRAVEL = 180  # servo position range
LIMIT = 45.0  # how far it turns each way
LOOK_SIGN = 1.0  # set to -1.0 if the head turns away from people
TRACK_DEG_PER_S = 150.0  # turning speed when following
RETURN_AFTER_S = 6.0  # back to center after no face this long
RETURN_DEG_PER_S = 30.0  # speed going back to center
DEADZONE = 0.08  # close enough to the middle, no need to turn
MAX_DT = 0.12  # largest time step per update
# head shake (no) and slow sway (happy)
SHAKE_S = 1.2
SHAKE_AMP = 16.0
SHAKE_HZ = 2.2
SWAY_S = 3.2
SWAY_AMP = 12.0
SWAY_HZ = 0.35


def clamp_angle(angle: float) -> float:
    return max(CENTER - LIMIT, min(CENTER + LIMIT, angle))


def _slew(current: float, target: float, step: float) -> float:
    if current < target:
        return min(target, current + step)
    return max(target, current - step)


class HeadMotion:
    """Works out the head angle over time."""
    def __init__(self) -> None:
        self.angle = CENTER
        self._error: float | None = None
        self._seen: float | None = None
        self._last: float | None = None
        self._gesture: str | None = None
        self._gesture_from = 0.0
        self._gesture_until = 0.0
        self._base = CENTER

    def see(self, offset: float | None, now: float) -> None:
        if offset is None:
            self._error = None
            return
        self._seen = now
        offset = max(-1.0, min(1.0, float(offset)))
        self._error = 0.0 if abs(offset) < DEADZONE else offset

    def gesture(self, name: str, now: float) -> None:
        if name == "shake":
            self._gesture = "shake"
            self._gesture_until = now + SHAKE_S
        elif name == "sway":
            self._gesture = "sway"
            self._gesture_until = now + SWAY_S
        else:
            return
        self._gesture_from = now
        self._base = self.angle

    def step(self, now: float) -> float:
        dt = 0.0 if self._last is None else min(MAX_DT, max(0.0, now - self._last))
        self._last = now
        if self._gesture and now < self._gesture_until:
            elapsed = now - self._gesture_from
            if self._gesture == "shake":
                amp, hz = SHAKE_AMP, SHAKE_HZ
            else:
                amp, hz = SWAY_AMP, SWAY_HZ
            swing = math.sin(elapsed * hz * 2.0 * math.pi) * amp
            self.angle = clamp_angle(self._base + swing)
            return self.angle
        self._gesture = None
        if self._error is not None:
            self.angle = clamp_angle(
                self.angle + LOOK_SIGN * self._error * TRACK_DEG_PER_S * dt
            )
            return self.angle
        if self._seen is None or now - self._seen >= RETURN_AFTER_S:
            self.angle = _slew(self.angle, CENTER, RETURN_DEG_PER_S * dt)
        return self.angle


def _drive(hat) -> None:
    import time

    pca = hat.PCA9685
    pca.set_outdrv_bit(1)
    pca.set_sleep_bit(0)
    time.sleep(0.005)
    mode = pca._i2c.readByte(pca.address, 0x00)
    pca._i2c.writeByte(pca.address, 0x00, mode | 0x80)
    time.sleep(0.005)


class ServoHead:
    """Sends the head angle to the servo."""
    def __init__(self) -> None:
        self.motion = HeadMotion()
        self._hat = None
        self._sent: int | None = None
        self._away = False

    @property
    def angle(self) -> float:
        return self.motion.angle

    def open(self) -> None:
        import pi_servo_hat

        hat = pi_servo_hat.PiServoHat()
        hat.restart()
        hat.set_pwm_frequency(50)
        _drive(hat)
        self._hat = hat
        self._write(CENTER, force=True)
        pca = hat.PCA9685
        print(
            f"Servo: channel {CHANNEL}, center {CENTER:.0f}, "
            f"range {CENTER - LIMIT:.0f}-{CENTER + LIMIT:.0f}, "
            f"sleep {pca.get_sleep_bit()}, pushpull {pca.get_outdrv_bit()}, "
            f"pulse {pca.get_channel_word(CHANNEL, 0)}"
        )

    def sweep(self) -> None:
        print("head: sweep")
        self.glide(CENTER - LIMIT, 1.1)
        self.glide(CENTER + LIMIT, 1.6)
        self.glide(CENTER, 1.1)
        print("head: center")

    def see(self, offset: float | None, now: float) -> None:
        self.motion.see(offset, now)

    def gesture(self, name: str, now: float) -> None:
        self.motion.gesture(name, now)
        if name == "shake":
            print("head: shake")
        elif name == "sway":
            print("head: slow shake")

    def hold(self, angle: float) -> float:
        self.motion.angle = clamp_angle(angle)
        self.motion._gesture = None
        self.motion._error = None
        self._write(self.motion.angle, force=True)
        return self.motion.angle

    def glide(self, angle: float, seconds: float = 0.7) -> None:
        import time

        start = self.motion.angle
        target = clamp_angle(angle)
        began = time.monotonic()
        while True:
            done = min(1.0, (time.monotonic() - began) / seconds)
            self.hold(start + (target - start) * done)
            if done >= 1.0:
                return
            time.sleep(0.05)

    def step(self, now: float) -> float:
        before = self.motion.angle
        angle = self.motion.step(now)
        self._write(angle)
        if self.motion._gesture:
            return angle
        if abs(angle - CENTER) < 1.5 and abs(before - CENTER) >= 1.5:
            print("head: center")
            self._away = False
        elif abs(angle - CENTER) >= 8 and not self._away and not self.motion._gesture:
            print("head: following")
            self._away = True
        return angle

    def _write(self, angle: float, force: bool = False) -> None:
        if self._hat is None:
            return
        commanded = int(round(angle))
        if not force and self._sent is not None and abs(commanded - self._sent) < 1:
            return
        self._hat.move_servo_position(CHANNEL, commanded, TRAVEL)
        self._sent = commanded
