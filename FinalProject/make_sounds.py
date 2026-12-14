"""Makes the short sound for each mood in sounds/."""

import math
import struct
import wave
from pathlib import Path

RATE = 22050
FOLDER = Path(__file__).resolve().parent / "sounds"

# each sound is a list of notes: (start Hz, end Hz, seconds, volume)
SOUNDS = {
    "curious": [(500, 900, 0.18, 0.5)],
    "happy": [(700, 1100, 0.09, 0.5), (0, 0, 0.04, 0), (900, 1400, 0.12, 0.5)],
    "hurt": [(1300, 600, 0.22, 0.6)],
    "angry": [(220, 160, 0.18, 0.6), (0, 0, 0.05, 0), (200, 140, 0.25, 0.6)],
    "wary": [(520, 520, 0.12, 0.4), (0, 0, 0.06, 0), (440, 440, 0.16, 0.4)],
    "sleepy": [(600, 250, 0.6, 0.3)],
}


def note(start, end, seconds, volume):
    count = int(RATE * seconds)
    samples = []
    phase = 0.0
    for i in range(count):
        t = i / count
        pitch = start + (end - start) * t
        phase += 2 * math.pi * pitch / RATE
        fade = min(1.0, i / (RATE * 0.01), (count - i) / (RATE * 0.01))
        value = math.sin(phase) + 0.3 * math.sin(2 * phase)
        samples.append(volume * fade * value / 1.3)
    return samples


def main():
    """Write one .wav file per mood."""
    FOLDER.mkdir(exist_ok=True)
    for name, notes in SOUNDS.items():
        samples = []
        for n in notes:
            samples += note(*n)
        path = FOLDER / f"{name}.wav"
        with wave.open(str(path), "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(RATE)
            f.writeframes(b"".join(struct.pack("<h", int(s * 32767)) for s in samples))
        print("wrote", path.name, f"{len(samples) / RATE:.2f} s")


if __name__ == "__main__":
    main()
