# MIMO: a desk pet that notices you

**Team:** Mig (Sirapop Umnakkittikul, su97) and Morin (Feiyu Zhou, fz283)

![MIMO on the desk](docs/photos/mimo_front.jpg)

**Video:** [MIMO being tested (78 s)](https://drive.google.com/file/d/1joJaAHJbDKclMF_dCqwd3ZfaugE8nCiB/view?usp=sharing)

MIMO is a small desk pet. Its face is a 7 inch screen. It notices when someone comes close, turns its head to follow them, likes pats, gets grumpy when it is poked, and answers questions in a small cartoon voice. It also remembers how it has been treated: the same poke means something different after a few pats. Everything runs on one Raspberry Pi 5, with no internet needed.

**Contents**

1. [Project plan](#1-project-plan)
2. [The functioning project](#2-the-functioning-project)
3. [Design process](#3-design-process)
4. [Archive: code and design files](#4-archive-code-and-design-files)
5. [Video and testing](#5-video-and-testing)
6. [Who did what](#6-who-did-what)
7. [Reflections](#7-reflections)

---

## 1. Project plan

### Big idea

MIMO is a small desk pet that responds to human interactions. It can recognize when someone approaches, touches, or ignores it, and shows different emotions through its eyes, its movement, and sounds.

MIMO also has a simple memory system. Gentle interactions make it more friendly, while repeated poking makes it annoyed. We wanted to explore how these interactions can make a device feel more alive.

### Timeline

| When | What |
|---|---|
| Nov 11 to 15 | Finalize the design and get parts |
| Nov 16 to 22 | Get the sensor, the face, the sounds, and the voice working separately |
| Nov 23 to 29 | Build the memory and emotions, combine everything into a working prototype, and design the 3D printed body |
| Nov 30 to Dec 6 | Print and assemble the body, add head turning, test, and refine |
| Dec 7 | Final presentation |
| Dec 8 to 14 | Final testing, video, and documentation |

### Parts

What we planned and what we used:

| Planned | Used |
|---|---|
| Raspberry Pi | Raspberry Pi 5 and its power supply |
| Sensor to detect when someone approaches | APDS-9960 light and proximity sensor (Qwiic), in the top bar. It also detects pats and pokes. |
| Touch sensor | Not needed. The APDS-9960 does it. |
| Screen(s) for the eyes | HMTECH 7 inch HDMI screen (800 x 480) for the face, plus the Adafruit Mini PiTFT for status |
| Small motors for the ears | One 9 g servo on a SparkFun Servo pHAT turns the whole head. The ears are drawn on the screen. |
| Speaker | USB mini speaker |
| Power supply | Pi power supply, plus a 5 V USB-C supply for the Servo pHAT |
| Wires and breadboard | Qwiic cable, micro HDMI cable, USB cables. No breadboard. |
| Materials for MIMO's body | 7 printed PLA parts |
| (not planned) | USB webcam: it sees faces, and its microphone hears speech |

### Fall-back plan

If we ran out of time or a part did not work, we would focus on the core: detecting approach and touch, showing emotions through the eyes, and the memory system. The moving ears and sounds would be added after that core was working.

The core worked first, as planned. We then added sounds, a turning head instead of moving ears, a camera, and a voice.

---

## 2. The functioning project

### What you can do with MIMO

| You | MIMO |
|---|---|
| Come close and look at it | Big curious eyes, says "I see you.", and turns its head to follow you |
| Hold a hand over the top sensor (a pat) | Squints happily, says "Mmm.", sways its head. Its mood goes up. |
| Pat it more than five times in a row | "That's enough." and shakes its head |
| Tap it quickly (a poke) | Hurt eyes and "Hey." if it likes you. Angry eyes, "Stop that.", and a head shake if it does not. |
| Pat it while it is angry | Forgives you right away |
| Say "Hey MIMO", then a question | "I'm listening.", then answers in a cartoon voice |
| "Can you tell me a joke?" | A short cat or robot joke |
| "How are you?" | "I'm happy.", "I'm okay.", or "I'm annoyed.", depending on its mood |
| "Thank you", "You're cute", "Sorry" | Its mood goes up |
| "Stop!" or "Bad MIMO" | It takes it like a poke |
| Walk away for about a minute | "Hey. You still there?", then it plays by itself: looks around, hums, yawns, chases a butterfly, dozes, and stretches |

The mood is a score from -5 to +5. Pats and kind words raise it, pokes and scolding lower it. MIMO is friendly at +2 and above and annoyed at -2 and below. After it gets upset it calms down by itself in about 20 seconds.

### The faces

<table>
<tr>
<td align="center"><img src="docs/faces/idle.png" width="200"><br>idle</td>
<td align="center"><img src="docs/faces/curious.png" width="200"><br>curious</td>
<td align="center"><img src="docs/faces/happy.png" width="200"><br>happy</td>
<td align="center"><img src="docs/faces/sleepy.png" width="200"><br>sleepy</td>
</tr>
<tr>
<td align="center"><img src="docs/faces/wary.png" width="200"><br>wary</td>
<td align="center"><img src="docs/faces/hurt.png" width="200"><br>hurt</td>
<td align="center"><img src="docs/faces/angry.png" width="200"><br>angry</td>
<td></td>
</tr>
</table>

### How it works

```mermaid
flowchart LR
  L["Light sensor<br/>approach, pats, pokes"] --> S[Senses]
  C["Webcam camera<br/>faces"] --> S
  M["Webcam mic<br/>speech to text"] --> S
  S --> Mem["Memory and mood"]
  Mem --> F["Face on the 7 inch screen"]
  Mem --> V["Sounds and cartoon voice"]
  Mem --> H["Head servo"]
  Mem -->|questions| Q["Small AI model on the Pi"]
  Q --> V
```

- **Seeing:** OpenCV finds a face in the webcam picture. The head turns until the face is in the middle.
- **Touch:** the APDS-9960 reads light and proximity. A hand that stays for a moment is a pat. A quick jab is a poke.
- **Hearing:** the webcam microphone. Parakeet, a speech-to-text model, turns speech into text on the Pi. MIMO only listens to a voice that is clearly louder than the room, and only when it has seen a face in the last 10 seconds, so the crowd behind the visitor is ignored. "Hey MIMO" always gets through.
- **Thinking:** rules in `mimo/memory.py` decide what each event means. Real questions go to `qwen3:0.6b`, a small language model running on the Pi through Ollama.
- **Speaking:** Piper turns text into speech. MIMO raises the pitch to make the voice sound like a cartoon cat, and squeezes it so it carries in a loud room.

---

## 3. Design process

### How the design changed from the plan

| Plan | Final | Why |
|---|---|---|
| Separate approach and touch sensors | One APDS-9960 sensor for approach, pats, and pokes | Fewer parts and wires. The proximity reading tells a pat from a poke by how long the hand stays. |
| Screens for the eyes | One 7 inch screen for the whole face, plus a small status screen | A whole face shows emotion better than eyes alone, and the screen also draws the ears. |
| Small motors for the ears | A servo turns the whole head | A turning head that follows people feels more alive than moving ears. |
| Approach, touch, ignore | Also faces and voice | A webcam gave us both face detection and a microphone. |
| Body material | 3D printed body with a rolling head | The head rolls on 10 printed rollers so the small servo can turn the heavy screen. |

### Iterations

We went through many rounds of design and printing so that everything works with the parts we already had, without buying extra materials.

| Area | What we improved |
|---|---|
| Printing | Every sideways hole has a pointed top and every ledge a slope, so all parts print cleanly. The design script checks for this automatically. |
| Servo horn | A printed horn set in six hole sizes, so MIMO can be built even without the servo's own horn |
| Hearing | Switched speech recognition from Vosk to Parakeet. It is much more accurate and reads a 3 second question in about 0.3 s on the Pi. |
| Answers | We tuned the AI model's instructions on 16 typical visitor questions, and answers always end on a complete sentence. |
| Jokes | People often ask for a joke, so MIMO has its own set of short cat and robot jokes. |
| Voice | The voice is pitched up into a cartoon cat voice that suits a pet. |
| Busy rooms | MIMO listens only to the person in front of it: a close voice that is clearly louder than the room, while the camera sees a face. "Hey MIMO" always works. The speaker is louder and the voice carries well. |

### Early concepts

Before MIMO, Mig wrote two other concepts. We chose MIMO instead, but ideas from both carried over: MIMO uses the Talking Plant's speech-to-reply loop (speech to text, a language model, and text to speech) and Hum to Fly's webcam and microphone.

<details>
<summary><b>Concept 1: Hum to Fly</b></summary>

**Big idea**
An arcade-style game where you steer a flying character by humming: higher pitch flies up, lower pitch dips down. The webcam captures the player's face and uses it as the character. The core technical piece is real-time pitch detection that moves the character with very little delay.

**Parts needed**
- Raspberry Pi
- USB microphone (or the webcam's built-in mic)
- USB webcam
- HDMI monitor (to borrow)
- Speaker (optional)
- Cardboard for the enclosure
- Software: Python, pygame, aubio, OpenCV, MediaPipe

**Timeline**
- Nov 9–15: Pitch detection working on the Pi; humming moves a shape up and down
- Nov 16–22: Full game (obstacles, scoring, calibration); first user test
- Nov 23–29: Face-as-character; improvements from testing
- Dec 1–4: Functional check-off; second user test
- Dec 5–7: Enclosure and polish; final presentation
- Dec 8–14: Documentation and video

**Fall-back plan**
- If pitch detection is too slow or unreliable, use loudness to control height instead.
- If live face tracking is too slow on the Pi, take one photo of the player at the start.
- If face capture fails, use a default drawn character.

</details>

<details>
<summary><b>Concept 2: Talking Plant</b></summary>

**Big idea**
A houseplant you can talk to. You touch the pot to talk, and it replies out loud in its own personality. Sensors let it know whether it is getting light, when it is touched, and what color objects you show it. The core technical piece is the speech-to-reply loop: speech-to-text, an LLM response, and text-to-speech within a few seconds.

**Parts needed**
- Raspberry Pi
- USB microphone
- Speaker
- Light sensor
- Touch sensor with copper tape
- Color sensor
- Plant and pot
- Software: Python, speech-to-text (Vosk or a cloud API), an LLM API, text-to-speech (Piper or a cloud voice)

**Timeline**
- Nov 9–15: Speech-to-reply loop working on the Pi
- Nov 16–22: Wizard-of-Oz user test (someone secretly types the replies); add touch to talk
- Nov 23–29: Add light and color sensors; refine the personality
- Dec 1–4: Functional check-off; second user test
- Dec 5–7: Hide electronics in the pot and polish; final presentation
- Dec 8–14: Documentation and video

**Fall-back plan**
- If replies are slow, play a "thinking" sound and keep replies short.
- If the internet or LLM is unreliable, use pre-written lines triggered by sensors and keywords.
- If speech recognition is poor, the plant reacts only to touch, light, and color.

</details>

---

## 4. Archive: code and design files

Everything needed to build MIMO again is in this folder.

| Folder or file | What is in it |
|---|---|
| [`mimo/`](mimo/) | The program. `python -m mimo --pi --voice` runs MIMO on the Pi. |
| [`tests/`](tests/) | 143 automated tests: `python -m unittest discover -s tests` |
| [`body/`](body/) | The 3D printed body: STL and 3MF print files, ready-to-print files for a Bambu X1 Carbon, the design script, pictures, and the assembly guide. See [`body/README.md`](body/README.md). |
| [`SETUP.md`](SETUP.md) | How to set up the Pi, install the speech models, and run MIMO, with every setting explained |
| [`sounds/`](sounds/) | The short sound for each mood, made by `make_sounds.py` |
| `setup_models.sh` | Downloads the speech models |
| `requirements-pi.txt` | Python packages |
| [`docs/`](docs/) | The video, photos, and face pictures used on this page |

### To build it again

1. **Print the body:** 7 PLA parts. Settings, the parts list, and the order of assembly are in [`body/README.md`](body/README.md).
2. **Wire it:**

   | Cable | From | To |
   |---|---|---|
   | Micro HDMI | Pi HDMI 0 | 7 inch screen |
   | USB | Pi | 7 inch screen power |
   | Qwiic, 500 mm | APDS-9960 sensor | Servo pHAT |
   | Servo cable | servo | Servo pHAT channel 0 (brown or black wire to GND) |
   | USB-C, 5 V | wall or a Pi USB port | Servo pHAT (powers the servo) |
   | USB | webcam | Pi |
   | USB | speaker | Pi |

   The Mini PiTFT sits on the Pi's pins.
3. **Set up the Pi:** turn on I2C, then follow [`SETUP.md`](SETUP.md): make a virtualenv, install `requirements-pi.txt`, run `bash setup_models.sh`, and install Ollama with `ollama pull qwen3:0.6b`.
4. **Run it:** `python -m mimo --pi --voice`. `python -m mimo --body` checks the screens, servo, sensor, and camera first.

### Software used

Python 3.11, pygame, OpenCV, sherpa-onnx (Parakeet speech to text), Piper (text to speech), Ollama with `qwen3:0.6b`, and the Adafruit libraries for the sensor and the Mini PiTFT. The body was designed in Python with manifold3d (`body/mimo_body.py`), and its pictures drawn with numpy and Pillow (`body/render.py`).

---

## 5. Video and testing

**[Watch the video (78 s)](https://drive.google.com/file/d/1joJaAHJbDKclMF_dCqwd3ZfaugE8nCiB/view?usp=sharing)**

A copy is also in [`docs/mimo_testing_video.mp4`](docs/mimo_testing_video.mp4).

![MIMO set up for testing](docs/photos/mimo_setup.jpg)

In the video:

1. MIMO is asleep until it hears my voice and sees me on its camera. Then it wakes up and turns its head to look at me.
2. When I pet it, it is happy. When I pet it too much, it gets mad.
3. I ask it "What's the biggest planet?" and it answers "Jupiter".

### Testing with people

**What we wanted to learn:** do people know how to interact with MIMO, and do its reactions (happy, mad, talking back) come across clearly?

**How we tested:** we let people pet MIMO and talk to it, and watched how it reacted. Then we improved MIMO and tested again.

**Round 1:** at the final presentation on December 7, classmates and a TA tried MIMO. They petted it and talked to it to see how it would react.

<table>
<tr>
<td><img src="docs/photos/testing_1.jpg" width="400"></td>
<td><img src="docs/photos/testing_2.jpg" width="400"></td>
</tr>
<tr>
<td><img src="docs/photos/testing_3.jpg" width="400"></td>
<td><img src="docs/photos/testing_4.jpg" width="400"></td>
</tr>
</table>

| When and where | Who | What they did | What we saw | What we changed |
|---|---|---|---|---|
| Round 1: Dec 7, final presentation in class | Classmates and a TA | Petted MIMO and talked to it | Petting got an instant happy face. The room was loud, so talking to MIMO was harder than in a quiet room. | We tuned MIMO's hearing to pick out the person right in front of it, even in a loud room. |
| Round 2: Dec 13, after the changes (the video) | Mig | Woke MIMO up by talking, petted it, and asked it a question | MIMO woke up to the voice and turned to look. It was happy when petted and mad when petted too much, and it answered "Jupiter" to "What's the biggest planet?" | See the next steps below. |

### Next steps

- A separate USB microphone pointed at the visitor, for even better hearing in very loud rooms
- A powered speaker, for a louder voice
- The Pi 5 Active Cooler, to keep the Pi cool during long sessions
- A larger AI model, for more accurate answers

---

## 6. Who did what

| Person | Part |
|---|---|
| Mig | Sensing and memory: `mimo/senses.py` and `mimo/memory.py`. Detecting approach, touch, and being ignored, and the memory that makes MIMO friendlier or more annoyed. |
| Morin | Expressions: `mimo/expression.py`, the faces, the sounds, and the face previews |
| Both | Connecting everything (`mimo/app.py`, `mimo/voice.py`, `mimo/ask.py`, `mimo/vision.py`), testing, and documentation |

The 3D printed body: Mig designed it, and Morin printed and assembled it.

---

## 7. Reflections

- **Start simple.** We planned separate sensors for approach and touch, but one light and proximity sensor handled approach, pats, and pokes. Fewer parts made MIMO easier to build and to fix.
- **Small details make it feel alive.** The turning head, the blinking eyes, the cartoon voice, and remembering how it was treated made people treat MIMO like a pet, not a machine.
- **Test where it will be used.** MIMO understood speech well in a quiet room, but the presentation room was loud. We wish we had tested in a noisy room earlier. Next time we would use a separate microphone close to the person.
- **The body takes longer than you think.** Designing, printing, fitting, and routing cables took many rounds. Designing around the parts we already had meant we did not need to buy anything extra.
