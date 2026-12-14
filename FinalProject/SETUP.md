# MIMO: set up and run

The write-up is in [README.md](README.md). This page is how to run MIMO and what it does in detail.

Senses and a short memory decide a mood. The mood drives the eyes, a short
sound, and the voice. Run the story on this computer before the Pi is connected.

Everything MIMO senses comes from one APDS-9960 light sensor and the USB
webcam. A hand that lands on the sensor is a touch. A face in the camera is
a portrait. The ears are not part of the project anymore. A servo on the
Servo pHAT turns the head left and right (`mimo/head.py`), and the body is 3D printed.

The voice path follows [desktoprobo](https://github.com/IRL-CT/desktoprobo):
Parakeet hears a finished sentence, a rule parser decides what it meant, and
Piper speaks the reply in a small cartoon voice. A real question goes to the
small Qwen model already running on the Pi (Ollama, `qwen3:0.6b`). MIMO has no
wheels and does not call Claude. Vosk small is kept as a fallback.

## Folders

| Folder or file | What is in it |
|---|---|
| `mimo/` | The program. `python -m mimo` runs it. |
| `tests/` | `python -m unittest discover -s tests` |
| `sounds/` | The short beep for each mood, made by `make_sounds.py` |
| `body/` | The 3D printed body: print files, pictures, and the assembly guide. See [`body/README.md`](body/README.md). |
| `docs/` | Pictures used in the write-up |
| `setup_models.sh` | Gets the speech models onto the Pi |
| `requirements-pi.txt` | Python packages for the Pi |

The speech models, the virtualenv, and `preview/` (made by `--demo`) are not in git.

## On this computer

```bash
cd "Final Project"
python -m mimo --demo
python -m mimo
python -m unittest discover tests
```

`--demo` plays the mood story and checks it. The tests play fake sensor
readings through the sensing code. With no flags, type:

```
a  someone comes close
l  they leave
p  a pet (hand held over MIMO)
k  a poke (quick tap)
t  a touch
f  a face appears
i  they have ignored MIMO
s  print the mood
q  quit
```

Any other line is treated as speech. Try `hello`, then `k` a few times, then
`how are you`. A question such as `what is a raspberry pi` is answered by the
local model when Ollama is running, and by "I don't know." when it is not.

## How MIMO senses with one light sensor

The APDS-9960 gives two numbers about 18 times a second. Proximity goes up
when a hand is within about 6 cm. Light is how bright the room is, and it
drops when someone leans over MIMO.

| What happens | What the sensor sees | Event |
|---|---|---|
| Someone comes close | light drops below 75% of normal, or a hand waits about 5 cm away, for 0.4 s | approach |
| Someone pets MIMO | a hand stays within about 4 cm for 1 s (another pet every 2 s it stays) | pet |
| Someone pokes MIMO | a hand comes close and pulls back faster than that | poke |
| Someone touches MIMO | proximity climbs about 200 above its rest (a reading near 255) | touch |
| They go away | no shadow and nothing near for 1 s | leave |
| They ignore MIMO | a minute with nothing new after someone was there | idle |

MIMO learns the normal room light and the resting proximity by itself, so it
keeps working when the lights change. A room that stays darker for a minute
becomes the new normal. Something left on top of the sensor stops counting as
a pet after 4 pets, and after 30 s it becomes the new resting value.

All the numbers are at the top of `mimo/senses.py`. To see what the sensor
sees while you tune them (and again after the 3D printed body is on):

```bash
python -m mimo --tune
```

## Model files to put on the Pi

`setup_models.sh` gets these. If Lab 3 already downloaded a file, MIMO uses
Lab 3's copy and nothing is downloaded again.

| Purpose | File | Where it goes |
|---|---|---|
| Hearing (Parakeet, run by `sherpa-onnx`) | the whole `sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8` folder (about 630 MB) | `Lab 3/models/` or `~/voice_models/` |
| Speaking (Piper, lessac) | `en_US-lessac-medium.onnx` | `~/voice_models/piper/` or `Lab 3/voices/` |
| Speaking, sidecar | `en_US-lessac-medium.onnx.json` | next to the `.onnx` |
| Hearing fallback only (Vosk small English) | `vosk-model-small-en-us-0.15` | `~/voice_models/vosk/` |

Parakeet: https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8.tar.bz2

Parakeet reads a 3 second question in about 0.3 s on the Pi 5. It takes about
12 s to load when MIMO starts. faster-whisper and Claude are not used.

On the Pi, with this folder's virtualenv:

```bash
cd ~/Interactive-Lab-Hub/Final\ Project
source .venv/bin/activate
bash setup_models.sh
python -m mimo --check-models
```

`--check-models` exits 0 only when a hearing model and the Piper voice are found.

## On the Pi

Wiring: the Mini PiTFT sits on the GPIO header. The APDS-9960 plugs into the
Qwiic port under the screen. A HCTG070V.P01 on HDMI (800x480) is recognised
from its EDID name or from that mode, and MIMO draws a different face on it.
With no HDMI panel, the Mini PiTFT gets the wide sticker face.

```bash
python -m mimo --demo    # writes preview/pitft and preview/hct
```

The webcam microphone can hear. It cannot play sound. Playback goes to the
USB or Bluetooth speaker, whichever is the default output.

```bash
python -m mimo --pi            # light, touch, face, eyes, sounds
python -m mimo --pi --voice    # that, plus listening, questions, and speaking
python -m mimo --tune          # print the sensor readings and events
python -m mimo --body          # move the head, show the IP, check the camera and sensor
```

Questions, faces, and touch:

- `what`, `why`, `who`, `where`, `when`, `how` (except "how are you"), or a line with `?` is sent to `qwen3:0.6b`. The answer stops at the end of its first sentence (two for a joke-style question and answer), so it is never cut off halfway. A request for a joke gets one of the cat and robot jokes in `mimo/ask.py`, because the small model cannot tell one. Put your names in `MAKERS` in `mimo/ask.py` for "who made you?".
- While someone is here the eyes stay the same size, blink, and glance around. A wary look is a side glance, and it relaxes after a couple of seconds.
- MIMO plays with itself after about a minute with no confident person: looking around, humming, yawning, chasing a butterfly, dozing, then stretching. The 7 inch panel draws the butterfly, the notes, and the Zs. The Mini PiTFT plays the same beats in a smaller picture.
- The USB camera looks for a frontal face and prints `camera: on`. "I see you" waits until about half of the last second looks like a person. A small dip does not count as leaving. After they have really left, the next time they are seen is another hello.
- A hand that stays for a moment is a pat: squint and nod. A quick jab is still a poke. The first five pats stay cute. One pat also clears a bad mood.
- "Hey. You still there?" waits until MIMO has been alone for a minute.
- Say "hey MIMO" or "hi MIMO", then the next sentence. MIMO answers that sentence, including "can you answer my question". Old Vosk mishearings of the name ("hi me", "hey me now", "i'm a mom") still start listening. One-word noise such as "by" or "but" is ignored. "Hi" by itself is only a greeting. A question on its own, with no wake word, is still answered.

### Loud rooms (exhibitions)

- **Only the person at MIMO counts.** Speech must be `NEAR_DB` (10 dB) louder than the room, or louder than `LOUD_ENOUGH_DB` (-9 dB), whichever is easier (`mimo/audio.py`). The webcam mic tops out around -6 dB, so in a busy room the 10 dB rule alone would ask for more than it can record. The room level follows the hall as it fills up. Once someone starts talking, quieter voices behind them cannot stretch their sentence. Loudness alone decides what is talk: a speech detector (Silero VAD) missed close voices through this webcam, so it is not used.
- **Only when someone is there.** MIMO ignores speech unless the camera saw a face in the last 10 seconds (`LISTEN_WHEN_SEEN` in `mimo/app.py`). "Hi MIMO" always gets through. Ignored speech prints `heard, but no face at MIMO, so ignored`.
- **Tuning at the venue.** Every sentence prints `ear: 2.1 s of voice, +18 dB over the room`. Watch a few visitors and a few passers-by. If visitors show about +20 and the crowd about +14, set `NEAR_DB` to about 17. If MIMO misses visitors, lower it.
- **Louder voice.** MIMO sets the speaker to 80% at start (`SPEAKER_VOLUME` in `mimo/voice.py`, where 1.0 is the loudest). It used to be 60%. The voice is compressed so quiet syllables are as loud as loud ones, and the bass the small speaker cannot play is cut.
- **Hardware helps most.** A directional USB mic at the front of the base, pointing at the visitor, beats any software. Pass it with `--mic`. A bigger powered speaker is louder than the USB mini speaker.

### The voice

`PITCH` and `PACE` at the top of `mimo/audio.py` set the voice. Piper reads
slowly, then the clip is played faster, which raises the pitch and makes the
voice small like a cartoon animal. 1.0 is Piper's own adult voice, 1.3 is a
kid, 1.45 is a cartoon cat (the default), 1.6 is a tiny kitten, and above 1.7
it becomes a chipmunk that is hard to understand.

Sounds and speech play on their own thread, so MIMO keeps watching the sensor
while it talks.

`piscreen.service` is stopped when the eyes open, because it owns the Mini PiTFT.
If that stop fails:

```bash
sudo systemctl stop piscreen.service --now
```

The beeps in `sounds/` (`happy.wav`, `angry.wav`, and so on) are placeholders
made by `python make_sounds.py`. Replace any of them with a real sound. A
missing clip is skipped.

## Who owns what

- Mig: `mimo/senses.py`, `mimo/memory.py`
- Morin: `mimo/expression.py`, the sounds, and the eye previews from `--demo`
- Both: `mimo/app.py`, `mimo/voice.py`, `mimo/ask.py`, and `mimo/vision.py`
