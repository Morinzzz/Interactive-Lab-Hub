from __future__ import annotations

from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
LAB3_MODELS = REPO / "Lab 3" / "models"
VOICE_MODELS = Path.home() / "voice_models"

PARAKEET_NAME = "sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8"
PARAKEET_FILES = ("encoder.int8.onnx", "decoder.int8.onnx", "joiner.int8.onnx", "tokens.txt")
PARAKEET_DIRS = (
    VOICE_MODELS / PARAKEET_NAME,
    LAB3_MODELS / PARAKEET_NAME,
)
PARAKEET_URL = (
    "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/"
    f"{PARAKEET_NAME}.tar.bz2"
)
VAD_FILES = (
    VOICE_MODELS / "silero_vad.onnx",
    LAB3_MODELS / "silero_vad.onnx",
)
VAD_URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/silero_vad.onnx"

VOSK_DIR = VOICE_MODELS / "vosk" / "vosk-model-small-en-us-0.15"
VOSK_URL = "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip"

PIPER_NAME = "en_US-lessac-medium.onnx"
PIPER_DIRS = (
    VOICE_MODELS / "piper",
    REPO / "Lab 3" / "voices",
)


def find_parakeet() -> Path | None:
    for folder in PARAKEET_DIRS:
        if all((folder / name).is_file() for name in PARAKEET_FILES):
            return folder
    return None


def find_vad() -> Path | None:
    for path in VAD_FILES:
        if path.is_file():
            return path
    return None


def find_vosk() -> Path | None:
    marker = VOSK_DIR / "am" / "final.mdl"
    if marker.is_file():
        return VOSK_DIR
    return None


def _json_for(onnx: Path) -> Path | None:
    beside = Path(str(onnx) + ".json")
    if beside.is_file():
        return beside
    renamed = onnx.with_suffix(".json")
    if renamed.is_file():
        return renamed
    return None


def find_piper() -> tuple[Path, Path] | None:
    for folder in PIPER_DIRS:
        onnx = folder / PIPER_NAME
        sidecar = _json_for(onnx)
        if onnx.is_file() and sidecar is not None:
            return onnx, sidecar
    return None


def models_ready() -> bool:
    hears = find_parakeet() is not None or find_vosk() is not None
    return hears and find_piper() is not None


def _status(found) -> str:
    return f"found {found}" if found else "MISSING"


def report() -> str:
    parakeet = find_parakeet()
    vad = find_vad()
    vosk = find_vosk()
    piper = find_piper()
    lines = [
        "MIMO speech models",
        "",
        "1. Parakeet, so MIMO understands what people say",
        f"   folder: {PARAKEET_NAME}",
        "   looked in:",
    ]
    lines.extend(f"     {folder.parent}" for folder in PARAKEET_DIRS)
    lines += [
        f"   status: {_status(parakeet)}",
        f"   download: {PARAKEET_URL}",
        "",
        "2. Silero VAD, so MIMO knows where speech starts and stops",
        "   file: silero_vad.onnx",
        "   looked in:",
    ]
    lines.extend(f"     {path.parent}" for path in VAD_FILES)
    lines += [
        f"   status: {_status(vad)}",
        f"   download: {VAD_URL}",
        "",
        "3. Vosk small English, only used if Parakeet is missing",
        f"   folder: {VOSK_DIR}",
        f"   status: {_status(vosk)}",
        "",
        "4. Piper voice, so MIMO can speak",
        f"   file: {PIPER_NAME}",
        f"   and:  {PIPER_NAME}.json",
        "   looked in:",
    ]
    lines.extend(f"     {folder}" for folder in PIPER_DIRS)
    if piper:
        lines.append(f"   status: found {piper[0]}")
    else:
        lines.append("   status: MISSING")
        lines.append("   download, from the Lab 3 virtualenv:")
        lines.append(
            "     python3 -m piper.download_voices en_US-lessac-medium "
            "--data-dir ~/voice_models/piper"
        )
    lines.extend(
        [
            "",
            "On the Pi, from this folder, with the virtualenv active:",
            "  bash setup_models.sh",
            "  python -m mimo --check-models",
        ]
    )
    return "\n".join(lines)
