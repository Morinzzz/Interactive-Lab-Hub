from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass

PITCH = 1.45
PACE = 1.1
OUT_RATE = 48000
LOW_CUT_HZ = 180.0
SQUEEZE_DB = -24.0
SQUEEZE_RATIO = 4.0
PEAK = 0.97

WINDOW = 512
NEAR_DB = 10.0
QUIET_DB = -45.0
LOUD_ENOUGH_DB = -9.0
TALKER_DB = 10.0
ROOM_S = 20.0
END_S = 0.6
LONGEST_S = 10.0
BEFORE_S = 0.3
AFTER_S = 0.2


def level_db(samples) -> float:
    import numpy as np

    if len(samples) == 0:
        return -120.0
    rms = float(np.sqrt(np.mean(np.square(samples, dtype=np.float64))))
    return 20.0 * math.log10(max(rms, 1e-6))


def cartoon(samples, rate: int, pitch: float = PITCH, out_rate: int = OUT_RATE,
            low_cut: float = LOW_CUT_HZ):
    import numpy as np

    x = np.asarray(samples, dtype=np.float64)
    pad = np.zeros(int(0.05 * rate))
    x = np.concatenate([pad, x, pad])
    n = len(x)
    n_out = max(2, int(round(n * out_rate / (rate * pitch))))
    spectrum = np.fft.rfft(x)
    keep = n_out // 2 + 1
    if keep <= len(spectrum):
        spectrum = spectrum[:keep]
    else:
        spectrum = np.concatenate([spectrum, np.zeros(keep - len(spectrum), dtype=complex)])
    if low_cut:
        ratio = (np.arange(keep) * out_rate / n_out / low_cut) ** 2
        spectrum = spectrum * (ratio / np.sqrt(1.0 + ratio * ratio))
    out = np.fft.irfft(spectrum, n_out) * (n_out / n)
    return out.astype(np.float32)


def louder(samples, rate: int, squeeze_db: float = SQUEEZE_DB,
           ratio: float = SQUEEZE_RATIO, peak: float = PEAK):
    import numpy as np

    x = np.asarray(samples, dtype=np.float64)
    top = float(np.abs(x).max()) if len(x) else 0.0
    if top <= 0.0:
        return x.astype(np.float32)
    x = x / top
    hop = max(1, int(rate * 0.005))
    frames = -(-len(x) // hop)
    padded = np.zeros(frames * hop)
    padded[:len(x)] = x
    envelope = np.sqrt(np.mean(padded.reshape(frames, hop) ** 2, axis=1))
    edged = np.pad(envelope, 2, mode="edge")
    envelope = np.max(np.stack([edged[i:i + frames] for i in range(5)]), axis=0)
    over = np.maximum(20.0 * np.log10(envelope + 1e-9) - squeeze_db, 0.0)
    wanted = -over * (1.0 - 1.0 / ratio)
    let_go = math.exp(-0.005 / 0.08)
    gain_db = np.empty(frames)
    current = 0.0
    for index, want in enumerate(wanted):
        current = want if want < current else want + (current - want) * let_go
        gain_db[index] = current
    centers = np.arange(frames) * hop + hop / 2
    y = x * 10.0 ** (np.interp(np.arange(len(x)), centers, gain_db) / 20.0)
    y = y / max(float(np.abs(y).max()), 1e-9)
    y = np.tanh(1.6 * y) / math.tanh(1.6)
    return (peak * y).astype(np.float32)


@dataclass
class Heard:
    samples: object
    seconds: float
    over_db: float


class NearVoice:
    START_OF = 5
    START_NEED = 3
    LEAST_NEAR = 6

    def __init__(self, rate: int = 16000, near_db: float = NEAR_DB, quiet_db: float = QUIET_DB,
                 loud_db: float = LOUD_ENOUGH_DB) -> None:
        self.rate = rate
        self.near_db = near_db
        self.quiet_db = quiet_db
        self.loud_db = loud_db
        per_s = rate / WINDOW
        self._room = deque(maxlen=max(1, int(ROOM_S * per_s)))
        self._room_after = max(1, int(per_s))
        self._before = deque(maxlen=max(1, int(BEFORE_S * per_s)))
        self._recent = deque(maxlen=self.START_OF)
        self._end = max(1, int(round(END_S * per_s)))
        self._keep_quiet = int(round(AFTER_S * per_s))
        self._longest = max(1, int(LONGEST_S * per_s))
        self._said: list | None = None
        self._levels: list[float] = []
        self._quiet = 0
        self.room_db: float | None = None

    @property
    def needed_db(self) -> float:
        if self.room_db is None:
            return self.quiet_db
        return min(max(self.room_db + self.near_db, self.quiet_db), self.loud_db)

    @property
    def hearing(self) -> bool:
        return self._said is not None

    def reset(self) -> None:
        self._said = None
        self._levels = []
        self._quiet = 0
        self._before.clear()
        self._recent.clear()

    def feed(self, window, speech: bool = True) -> Heard | None:
        import numpy as np

        level = level_db(window)
        self._room.append(level)
        if len(self._room) >= self._room_after:
            self.room_db = float(np.percentile(self._room, 20))
        if self.room_db is None:
            return None
        needed = self.needed_db
        if self._said is not None and self._levels:
            needed = max(needed, float(np.median(self._levels)) - TALKER_DB)
        near = speech and level >= needed
        if self._said is None:
            self._before.append(window)
            self._recent.append(level if near else None)
            started = [value for value in self._recent if value is not None]
            if len(started) >= self.START_NEED:
                self._said = list(self._before)
                self._levels = started
                self._quiet = 0
            return None
        self._said.append(window)
        if near:
            self._quiet = 0
            self._levels.append(level)
        else:
            self._quiet += 1
        if self._quiet >= self._end or len(self._said) >= self._longest:
            return self._finish()
        return None

    def _finish(self) -> Heard | None:
        import numpy as np

        said, levels = self._said, self._levels
        extra = self._quiet - self._keep_quiet
        if extra > 0:
            said = said[:-extra]
        room = self.room_db if self.room_db is not None else self.quiet_db - self.near_db
        self.reset()
        if len(levels) < self.LEAST_NEAR:
            return None
        samples = np.concatenate(said).astype(np.float32)
        over = float(np.percentile(levels, 90)) - room
        return Heard(samples, len(samples) / self.rate, over)
