"""Answers questions with a small AI model running on the Pi (Ollama)."""

from __future__ import annotations

import json
import re

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
MODEL = "qwen3:0.6b"  # the local AI model
NUM_PREDICT = 60  # most tokens per answer
MAX_WORDS = 30  # longest answer MIMO says
KEEP_ALIVE = "24h"  # keep the model loaded all day
MAKERS = "two students in an interactive device design class"  # used to answer "who made you?"
# MIMO's personality and rules for the model
SYSTEM = (
    "You are MIMO, a cheerful robot desk pet who is 10 years old. "
    "You see people with a camera, turn your head to follow them, and love pats. "
    f"You were made by {MAKERS}. "
    "Answer in one short sentence that a child can understand. "
    "Give the real answer when you know it, and a specific cheerful guess when you are unsure. "
    "Never say you do not know, never say you lack information, and never ask the person to repeat. "
    "Use plain words only, with no emoji or symbols. "
    "Do not mention being a language model.\n"
    "Examples:\n"
    "Q: How many legs does a dog have? A: A dog has four legs.\n"
    "Q: What can you do? A: I can watch you, turn my head to follow you, and chat with you!"
)
# the model can't tell jokes, so MIMO has its own
JOKES = (
    "Why did the cat sit on the computer? To keep an eye on the mouse!",
    "What do you call a pile of kittens? A meow-ntain!",
    "What is a cat's favorite color? Purr-ple!",
    "Why did the robot go on holiday? It needed to recharge its batteries!",
    "What do you call a cat that loves to bowl? An alley cat!",
    "Why don't robots ever get scared? They have nerves of steel!",
)
_JOKE = re.compile(r"\bjokes?\b", re.IGNORECASE)
_THINK = re.compile(r"<think>.*?</think>", re.DOTALL)
_NEXT_Q = re.compile(r"\s*\bQ:")
_A_LABEL = re.compile(r"\bA:\s*")
_DODGE = re.compile(
    r"\b(don't know|do not know|don't have|do not have|no information|"
    r"more information|could you please|can you please|let me know if)\b",
    re.IGNORECASE,
)
_GUESS = (
    "Give one specific cheerful answer in a single sentence. "
    "Do not refuse and do not ask a question."
)
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


class Answerer:
    """Asks the model and cleans up the reply."""
    def __init__(self, poster=None, model: str = MODEL, timeout: float = 45) -> None:
        self.poster = poster
        self.model = model
        self.timeout = timeout
        self._jokes_told = 0

    def ask(self, question: str) -> str:
        question = question.strip()
        if _JOKE.search(question):
            joke = JOKES[self._jokes_told % len(JOKES)]
            self._jokes_told += 1
            return joke
        text = self._once(question)
        if _DODGE.search(text):
            text = self._once(f"{question}\n{_GUESS}")
        if _DODGE.search(text) or not text:
            text = "I think it is something small and nice."
        return text

    def warm_up(self) -> None:
        if self.poster is not None:
            return
        try:
            import requests

            requests.post(
                OLLAMA_URL,
                json={"model": self.model, "prompt": "", "keep_alive": KEEP_ALIVE},
                timeout=self.timeout,
            )
        except Exception as exc:
            print(f"could not load the local model yet: {exc}")

    def _once(self, prompt: str) -> str:
        poster = self.poster or _post
        payload = {
            "model": self.model,
            "system": SYSTEM,
            "prompt": prompt,
            "think": False,
            "stream": True,
            "keep_alive": KEEP_ALIVE,
            "options": {"temperature": 0.4, "num_predict": NUM_PREDICT},
        }
        try:
            reply = poster(OLLAMA_URL, payload, self.timeout)
        except Exception as exc:
            print(f"could not ask the local model: {exc}")
            return ""
        return short(speakable(_tidy(reply or "")))


def _tidy(reply: str) -> str:
    reply = _THINK.sub("", reply)
    reply = _NEXT_Q.split(reply)[0]
    return _A_LABEL.sub("", reply)


def speakable(text: str) -> str:
    """Remove emoji and symbols the voice can't say."""
    text = text.replace("\u2019", "'").replace("\u2018", "'")
    kept = re.sub(r"[^\w\s.,!?'\-]", " ", text, flags=re.UNICODE)
    return " ".join(kept.split())


def short(text: str) -> str:
    """Keep one sentence, or two for a joke."""
    text = " ".join(text.split())
    if not text:
        return ""
    parts = _SENTENCE_END.split(text)
    line = " ".join(parts[:_how_many(parts)])
    words = line.split()
    if len(words) > MAX_WORDS:
        return _close(" ".join(words[:MAX_WORDS]))
    if line[-1] not in ".!?":
        return _close(line)
    return line


def _how_many(parts: list[str]) -> int:
    count = 1
    while count < len(parts) and (
        parts[count - 1].endswith("?") or len(" ".join(parts[:count]).split()) < 4
    ):
        count += 1
    return count


def _close(line: str) -> str:
    comma = line.rfind(",")
    if comma > len(line) // 2:
        line = line[:comma]
    return line.rstrip(" ,;:-") + "."


def _enough(text: str) -> bool:
    if _NEXT_Q.search(text):
        return True
    text = " ".join(_tidy(text).split())
    parts = _SENTENCE_END.split(text)
    if len(parts) > _how_many(parts):
        return True
    return len(text.split()) > MAX_WORDS + 5


def _post(url: str, payload: dict, timeout: float) -> str:
    import requests

    text = ""
    with requests.post(url, json=payload, timeout=timeout, stream=True) as response:
        response.raise_for_status()
        if not payload.get("stream"):
            return response.json().get("response", "")
        for line in response.iter_lines():
            if not line:
                continue
            piece = json.loads(line)
            text += piece.get("response", "")
            if piece.get("done") or _enough(text):
                break
    return text
