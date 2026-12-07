#!/usr/bin/env bash

set -euo pipefail

ROOT="${HOME}/voice_models"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
LAB3="${REPO}/Lab 3/models"
PARAKEET="sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8"
PARAKEET_URL="https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/${PARAKEET}.tar.bz2"
VAD_URL="https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/silero_vad.onnx"
VOSK_DIR="${ROOT}/vosk/vosk-model-small-en-us-0.15"
PIPER_DIR="${ROOT}/piper"
VOSK_ZIP="${ROOT}/vosk-model-small-en-us-0.15.zip"
VOSK_URL="https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip"
VOICE="en_US-lessac-medium.onnx"

mkdir -p "${ROOT}" "${PIPER_DIR}"

if ! python3 -c "import sherpa_onnx" >/dev/null 2>&1; then
  echo "==> Installing the sherpa-onnx package (runs Parakeet and Silero VAD)"
  python3 -m pip install sherpa-onnx
fi
if ! python3 -c "import piper" >/dev/null 2>&1; then
  echo "==> Installing the piper-tts package (not the voice)"
  python3 -m pip install piper-tts
fi

if [[ -f "${LAB3}/${PARAKEET}/encoder.int8.onnx" || -f "${ROOT}/${PARAKEET}/encoder.int8.onnx" ]]; then
  echo "==> Parakeet already present"
else
  echo "==> Downloading Parakeet (about 630 MB)"
  wget -O "${ROOT}/${PARAKEET}.tar.bz2" "${PARAKEET_URL}"
  tar -xjf "${ROOT}/${PARAKEET}.tar.bz2" -C "${ROOT}"
  rm -f "${ROOT}/${PARAKEET}.tar.bz2"
fi

if [[ -f "${LAB3}/silero_vad.onnx" || -f "${ROOT}/silero_vad.onnx" ]]; then
  echo "==> Silero VAD already present"
else
  echo "==> Downloading Silero VAD"
  wget -O "${ROOT}/silero_vad.onnx" "${VAD_URL}"
fi

if [[ -f "${VOSK_DIR}/am/final.mdl" ]]; then
  echo "==> Vosk model already present (fallback only)"
elif ! python3 -c "import sherpa_onnx" >/dev/null 2>&1; then
  echo "==> sherpa-onnx did not install, so downloading Vosk small English as a fallback"
  python3 -m pip install vosk
  mkdir -p "${ROOT}/vosk"
  wget -O "${VOSK_ZIP}" "${VOSK_URL}"
  python3 -c 'import os, zipfile; zipfile.ZipFile(os.path.expanduser("~/voice_models/vosk-model-small-en-us-0.15.zip")).extractall(os.path.expanduser("~/voice_models/vosk"))'
  rm -f "${VOSK_ZIP}"
fi

if [[ ! -f "${PIPER_DIR}/${VOICE}" ]]; then
  LAB_ONNX="${REPO}/Lab 3/voices/${VOICE}"
  if [[ -f "${LAB_ONNX}" && -f "${LAB_ONNX}.json" ]]; then
    echo "==> Copying the Piper voice already downloaded for Lab 3"
    cp -n "${LAB_ONNX}" "${PIPER_DIR}/${VOICE}"
    cp -n "${LAB_ONNX}.json" "${PIPER_DIR}/${VOICE}.json"
  fi
fi

if [[ ! -f "${PIPER_DIR}/${VOICE}" ]]; then
  echo "==> Downloading Piper voice ${VOICE}"
  python3 -m piper.download_voices en_US-lessac-medium --data-dir "${PIPER_DIR}"
else
  echo "==> Piper voice already present"
fi

echo
(cd "$(dirname "$0")" && python3 -m mimo --check-models) || true
