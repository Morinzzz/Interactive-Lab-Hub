from __future__ import annotations

import json
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import wave
from pathlib import Path

from mimo.audio import NEAR_DB, OUT_RATE, PACE, PITCH, WINDOW, NearVoice, cartoon, louder
from mimo.memory import _strip_wake, is_noise
from mimo.models import find_parakeet, find_piper, find_vad, find_vosk

SAMPLE_RATE = 16000
SPEECH_RMS = 450
UNMUTE_AFTER_S = 0.4
SPEAKER_VOLUME = 1.0
CARD_RE = re.compile(r"card \d+: (\w+)", re.IGNORECASE)


class Speaker:
    def __init__(self, sounds, mouth) -> None:
        self.sounds = sounds
        self.mouth = mouth
        self._next = None
        self._busy = False
        self._lock = threading.Lock()
        self._wake = threading.Condition(self._lock)
        threading.Thread(target=self._run, name="mimo-speaker", daemon=True).start()

    def react(self, emotion: str | None, line: str | None) -> None:
        if emotion is None and not line:
            return
        with self._lock:
            self._next = (emotion, line)
            self._wake.notify_all()

    def wait(self, timeout: float = 10.0) -> bool:
        end = time.monotonic() + timeout
        with self._lock:
            while self._busy or self._next is not None:
                left = end - time.monotonic()
                if left <= 0:
                    return False
                self._wake.wait(left)
        return True

    def _run(self) -> None:
        self.mouth.warm_up()
        while True:
            with self._lock:
                while self._next is None:
                    self._wake.wait()
                emotion, line = self._next
                self._next = None
                self._busy = True
            ear = self.mouth.ear
            if ear is not None:
                ear.mute()
            try:
                if emotion:
                    self.sounds.play(emotion)
                if line:
                    self.mouth.say(line)
            except Exception as exc:
                print(f"sound failed: {exc}")
            finally:
                if ear is not None:
                    time.sleep(UNMUTE_AFTER_S)
                    ear.unmute()
                with self._lock:
                    self._busy = False
                    self._wake.notify_all()


class Mouth:
    def __init__(self, ear: MicInput | None = None, pitch: float = PITCH) -> None:
        self.ear = ear
        self.pitch = pitch
        self._piper = None
        self._warned = False
        found = find_piper()
        self.voice_path = found[0] if found else None

    def warm_up(self) -> None:
        set_speaker_volume(SPEAKER_VOLUME)
        if self.voice_path is None or self._piper is not None:
            return
        try:
            self._load()
        except Exception as exc:
            print(f"Piper voice did not load: {exc}")
            self.voice_path = None

    def say(self, text: str) -> None:
        if self.voice_path is None:
            self._warn_once()
            return
        self._speak(text)

    def _load(self):
        from piper import PiperVoice

        if self._piper is None:
            self._piper = PiperVoice.load(str(self.voice_path))
        return self._piper

    def _style(self) -> dict:
        try:
            from piper import SynthesisConfig
        except ImportError:
            return {}
        return {
            "syn_config": SynthesisConfig(
                length_scale=self.pitch / PACE, noise_scale=0.75, noise_w_scale=0.9
            )
        }

    def _speak(self, text: str) -> None:
        import numpy as np

        voice = self._load()
        pieces = []
        rate = SAMPLE_RATE
        for chunk in voice.synthesize(text, **self._style()):
            pieces.append(np.frombuffer(chunk.audio_int16_bytes, dtype=np.int16))
            rate = chunk.sample_rate
        if not pieces:
            return
        audio = np.concatenate(pieces).astype(np.float32) / 32768.0
        play(louder(cartoon(audio, rate, self.pitch), OUT_RATE), OUT_RATE)

    def _warn_once(self) -> None:
        if self._warned:
            return
        self._warned = True
        print("Piper voice not installed, so that line was printed only.")
        print("On the Pi: bash setup_models.sh")


def play(audio, rate: int) -> None:
    import numpy as np

    try:
        import sounddevice as sd

        sd.play(audio, samplerate=rate)
        sd.wait()
        return
    except Exception:
        pass
    if not shutil.which("aplay"):
        return
    path = Path("/tmp/mimo-say.wav")
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes((np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16).tobytes())
    subprocess.run(["aplay", "-q", str(path)], check=False)


def set_speaker_volume(level: float | None) -> None:
    if level is None or not sys.platform.startswith("linux"):
        return
    percent = f"{round(level * 100)}%"
    done = False
    if shutil.which("wpctl"):
        done = _quietly(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{level:.2f}"])
        _quietly(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "0"])
    if not done and shutil.which("amixer"):
        for card in _speaker_cards():
            for control in ("PCM", "Speaker", "Master"):
                if _quietly(["amixer", "-q", "-c", card, "sset", control, percent, "unmute"]):
                    done = True
                    break
    if done:
        print(f"Speaker volume: {percent}")
    else:
        print("Speaker volume: could not set it, so it was left as it was")


def _quietly(command: list[str]) -> bool:
    try:
        return subprocess.run(command, capture_output=True, timeout=5).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _speaker_cards() -> list[str]:
    if not shutil.which("aplay"):
        return []
    try:
        listing = subprocess.run(["aplay", "-l"], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    cards = []
    for line in listing.splitlines():
        match = CARD_RE.search(line)
        if match and "hdmi" not in line.lower() and match.group(1) not in cards:
            cards.append(match.group(1))
    return cards


class MicInput:
    def __init__(self, device: str | None = None) -> None:
        self.device = device
        self._queue: queue.Queue[str] = queue.Queue()
        self._muted = threading.Event()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._proc: subprocess.Popen | None = None
        self._parakeet: Path | None = None
        self._model_path: Path | None = None

    def start(self) -> None:
        self._parakeet = find_parakeet()
        if self._parakeet is not None and _has_sherpa():
            target = self._run_parakeet
        else:
            model = find_vosk()
            if model is None:
                sys.exit(
                    "No speech model is installed, so MIMO cannot hear yet.\n"
                    "Run: bash setup_models.sh\n"
                    "Then: python -m mimo --check-models"
                )
            if self._parakeet is None:
                print("Parakeet is not installed, so MIMO falls back to Vosk, which mishears a lot.")
                print("Run: bash setup_models.sh")
            else:
                print("sherpa-onnx is missing, so MIMO falls back to Vosk, which mishears a lot.")
                print("Run: pip install sherpa-onnx")
            self._model_path = model
            target = self._run_vosk
        self._thread = threading.Thread(target=target, name="mimo-ear", daemon=True)
        self._thread.start()

    def poll(self) -> list[str]:
        lines = []
        while True:
            try:
                lines.append(self._queue.get_nowait())
            except queue.Empty:
                return lines

    def mute(self) -> None:
        self._muted.set()

    def unmute(self) -> None:
        self._muted.clear()

    def close(self) -> None:
        self._stop.set()
        if self._proc is not None and self._proc.poll() is None:
            self._proc.terminate()

    def _record(self, device: str) -> subprocess.Popen:
        self._proc = subprocess.Popen(
            [
                "arecord", "-q", "-D", device, "-t", "raw",
                "-f", "S16_LE", "-r", str(SAMPLE_RATE), "-c", "1",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        return self._proc

    def _run_parakeet(self) -> None:
        import numpy as np
        import sherpa_onnx

        folder = self._parakeet
        print(f"Loading Parakeet from {folder}")
        reader = sherpa_onnx.OfflineRecognizer.from_transducer(
            encoder=str(folder / "encoder.int8.onnx"),
            decoder=str(folder / "decoder.int8.onnx"),
            joiner=str(folder / "joiner.int8.onnx"),
            tokens=str(folder / "tokens.txt"),
            model_type="nemo_transducer",
            num_threads=4,
        )
        vad = _silero(sherpa_onnx)
        jobs: queue.Queue = queue.Queue(maxsize=2)
        threading.Thread(
            target=self._transcribe, args=(reader, jobs), name="mimo-parakeet", daemon=True
        ).start()
        near = NearVoice(SAMPLE_RATE)
        device = self.device or detect_mic()
        print(f"Microphone: {device}")
        print(f"Listening for a voice at least {NEAR_DB:.0f} dB louder than the room")
        shown = None
        shown_at = 0.0
        while not self._stop.is_set():
            proc = self._record(device)
            assert proc.stdout is not None
            muted = False
            while not self._stop.is_set():
                data = proc.stdout.read(WINDOW * 2)
                if len(data) < WINDOW * 2:
                    break
                if self._muted.is_set():
                    if not muted:
                        near.reset()
                        if vad is not None:
                            vad.reset()
                        muted = True
                    continue
                muted = False
                window = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
                speech = vad.is_speech(window) if vad is not None else True
                heard = near.feed(window, speech)
                if heard is not None:
                    _offer(jobs, heard)
                shown, shown_at = _show_room(near, shown, shown_at)
            if self._stop.is_set():
                break
            print("Microphone stream ended. Restarting in 2 seconds.")
            time.sleep(2.0)

    def _transcribe(self, reader, jobs: queue.Queue) -> None:
        import numpy as np

        tail = np.zeros(int(0.3 * SAMPLE_RATE), dtype=np.float32)
        while not self._stop.is_set():
            heard = jobs.get()
            try:
                started = time.monotonic()
                stream = reader.create_stream()
                stream.accept_waveform(SAMPLE_RATE, np.concatenate([heard.samples, tail]))
                reader.decode_stream(stream)
                text = stream.result.text.strip()
            except Exception as exc:
                print(f"Parakeet failed: {exc}")
                continue
            print(
                f"ear: {heard.seconds:.1f} s of voice, {heard.over_db:+.0f} dB over the room, "
                f"read in {time.monotonic() - started:.1f} s"
            )
            if text and re.search(r"[A-Za-z]", text) and not is_noise(text):
                self._queue.put(text)

    def _keep(self, raw: str) -> None:
        payload = json.loads(raw)
        text = payload.get("text", "").strip()
        if not text or is_noise(text):
            return
        words = payload.get("result") or []
        if words and _strip_wake(text) is None:
            average = sum(float(word.get("conf", 0)) for word in words) / len(words)
            if average < 0.45:
                return
        self._queue.put(text)

    def _run_vosk(self) -> None:
        from vosk import KaldiRecognizer, Model

        print(f"Loading Vosk from {self._model_path}")
        recognizer = KaldiRecognizer(Model(str(self._model_path)), SAMPLE_RATE)
        recognizer.SetWords(True)
        device = self.device or detect_mic()
        print(f"Microphone: {device}")
        spoke = False
        quiet_since = None
        while not self._stop.is_set():
            proc = self._record(device)
            assert proc.stdout is not None
            while not self._stop.is_set():
                data = proc.stdout.read(3200)
                if not data:
                    break
                if self._muted.is_set():
                    continue
                now = time.monotonic()
                if _rms(data) >= SPEECH_RMS:
                    spoke = True
                    quiet_since = None
                elif spoke:
                    if quiet_since is None:
                        quiet_since = now
                else:
                    continue
                if recognizer.AcceptWaveform(data):
                    self._keep(recognizer.Result())
                    spoke = False
                    quiet_since = None
                    continue
                if quiet_since is not None and now - quiet_since >= 0.4:
                    self._keep(recognizer.FinalResult())
                    spoke = False
                    quiet_since = None
                    continue
                partial = json.loads(recognizer.PartialResult()).get("partial", "").strip()
                if partial and _strip_wake(partial) is not None and not is_noise(partial):
                    self._queue.put(partial)
                    recognizer.Reset()
            if self._stop.is_set():
                break
            print("Microphone stream ended. Restarting in 2 seconds.")
            time.sleep(2.0)

    def __del__(self) -> None:
        self.close()


def _has_sherpa() -> bool:
    try:
        import sherpa_onnx
    except ImportError:
        return False
    return True


def _silero(sherpa_onnx):
    path = find_vad()
    if path is None:
        print("Silero VAD is not installed, so loudness alone decides what is speech.")
        return None
    config = sherpa_onnx.VadModelConfig()
    config.silero_vad.model = str(path)
    config.silero_vad.threshold = 0.5
    config.silero_vad.min_speech_duration = 0.06
    config.silero_vad.min_silence_duration = 0.15
    config.silero_vad.window_size = WINDOW
    config.sample_rate = SAMPLE_RATE
    return sherpa_onnx.VadModel.create(config)


def _offer(jobs: queue.Queue, item) -> None:
    try:
        jobs.put_nowait(item)
        return
    except queue.Full:
        pass
    try:
        jobs.get_nowait()
    except queue.Empty:
        pass
    try:
        jobs.put_nowait(item)
    except queue.Full:
        pass


def _show_room(near: NearVoice, shown: float | None, shown_at: float) -> tuple[float | None, float]:
    room = near.room_db
    now = time.monotonic()
    if room is None or now - shown_at < 15.0:
        return shown, shown_at
    if shown is not None and abs(room - shown) < 3.0:
        return shown, shown_at
    print(f"room: {room:.0f} dB, so a voice must reach {near.needed_db:.0f} dB")
    return room, now


def _rms(data: bytes) -> float:
    if len(data) < 2:
        return 0.0
    total = 0
    count = len(data) // 2
    for index in range(0, count * 2, 2):
        sample = int.from_bytes(data[index:index + 2], "little", signed=True)
        total += sample * sample
    return (total / count) ** 0.5


def detect_mic() -> str:
    if not shutil.which("arecord"):
        sys.exit("arecord is not on this machine. Voice input runs on the Pi.")
    listing = subprocess.run(
        ["arecord", "-l"], capture_output=True, text=True, timeout=5
    ).stdout
    preferred = None
    fallback = None
    for line in listing.splitlines():
        match = CARD_RE.search(line)
        if not match:
            continue
        name = match.group(1)
        device = f"plughw:CARD={name},DEV=0"
        lowered = line.lower()
        if any(hint in lowered for hint in ("c270", "webcam", "web cam", "camera")):
            preferred = device
        elif fallback is None:
            fallback = device
    return preferred or fallback or "default"
