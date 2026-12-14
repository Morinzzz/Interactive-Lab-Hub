"""MIMO's mood: what each event and sentence means."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass


# mood score range
SCORE_MIN = -5
SCORE_MAX = 5


@dataclass(frozen=True)
class Event:
    """Something that happened: a pat, a poke, speech, and so on."""
    kind: str
    text: str = ""


@dataclass(frozen=True)
class Reaction:
    """What MIMO does about it."""
    emotion: str | None
    line: str | None
    mood: str
    score: int
    ask: bool = False
    question: str = ""
    gesture: str | None = None


_QUESTION_WORDS = ("what", "who", "why", "where", "when", "which", "whose", "how")  # words that start a question
_QUESTION_PHRASES = (
    "can you", "could you", "tell me", "do you",
    "what's", "whats", "where's", "wheres",
)


def asks_question(text: str) -> bool:
    """True for a real question."""
    if "?" in text:
        return True
    said = " ".join(text.lower().split())
    if not said:
        return False
    if said.split()[0] in _QUESTION_WORDS:
        return True
    return any(said == phrase or said.startswith(phrase + " ") for phrase in _QUESTION_PHRASES)


_GREET = {"hi", "hey", "hello", "high", "hay"}  # hello words, and ways the name MIMO gets misheard
_NAME = {
    "mimo", "memo", "mino", "meemo", "nemo", "nimo", "milo", "mio",
    "momo", "mama", "nano", "neemo", "me", "mo", "mow",
    "more", "mom", "mine", "mind", "man", "mean", "men", "may", "my",
    "mah", "ma", "mim", "meme", "know", "now", "name", "meow", "no",
    "jaime", "jamie", "jimmy", "hymie", "mime",
}
_NAME_PAIR = {
    ("my", "mo"), ("me", "mo"), ("my", "mow"), ("me", "mow"),
    ("my", "more"), ("me", "more"), ("my", "memo"), ("me", "memo"),
    ("my", "mimo"), ("me", "mimo"),
}
_NOT_NAME = {
    "how", "are", "you", "what", "who", "why", "where", "when", "which",
    "whose", "can", "could", "would", "will", "do", "does", "did", "is",
    "the", "a", "to", "please", "there", "good", "nice", "stop", "sorry",
    "not", "never", "dont", "don't",
}
LISTEN_FOR_S = 15.0  # after "hey MIMO", listen this long
# leftover sounds right after the name
_NOT_A_QUESTION = {
    "now", "know", "not", "no", "me", "my", "a", "the", "mom", "man",
    "ma", "uh", "um", "by", "but", "boy", "jaime", "jamie", "jimmy", "meow",
}
# single words that are usually just noise
_NOISE = {
    "by", "but", "boy", "bear", "uh", "um", "ah", "eh", "hmm",
    "the", "a", "an", "and", "it", "to", "of", "right", "yeah", "ya",
}
CUTE_PATS = 5  # pats before "That's enough."
PAT_GAP_S = 12.0  # a break this long resets the pat count
CALM_AFTER_S = 20.0  # calm down after being upset
GREET_AGAIN_S = 8.0  # say hi again after someone was gone this long


def _strip_wake(text: str) -> str | None:
    """Find "hey MIMO" and return what was said after it."""
    words = re.findall(r"[a-z']+", text.lower())
    if not words:
        return None
    squashed = "".join(words)
    for head in ("hello", "high", "hey", "hay", "hi"):
        for name in ("mimo", "memo", "mino", "meemo", "nemo", "nimo", "milo"):
            token = head + name
            at = squashed.find(token)
            if at < 0:
                continue
            return _followup(" ".join(words[_words_after(words, at + len(token)):]))
    for index, word in enumerate(words):
        if word not in _GREET:
            continue
        rest = words[index + 1:]
        if not rest:
            return None
        if len(rest) >= 2 and (rest[0], rest[1]) in _NAME_PAIR:
            return _followup(" ".join(rest[2:]))
        if _like_name(rest[0]):
            return _followup(" ".join(rest[1:]))
    if _name_only(words):
        return ""
    return None


def is_noise(text: str) -> bool:
    words = re.findall(r"[a-z']+", text.lower())
    return len(words) == 1 and words[0] in _NOISE


def _followup(rest: str) -> str:
    words = rest.split()
    while words and words[0] in _NOT_A_QUESTION:
        words.pop(0)
    text = " ".join(words)
    if not text:
        return ""
    if asks_question(text) or len(words) >= 3:
        return text
    return ""


def _name_only(words: list[str]) -> bool:
    if not words or len(words) > 4:
        return False
    interesting = [word for word in words if word not in {"im", "i'm", "am", "a", "oh"} and word not in _GREET]
    if not interesting:
        return False
    named = [word for word in interesting if _like_name(word)]
    if not named:
        return False
    return all(_like_name(word) or word in _NOT_A_QUESTION for word in interesting)


def _like_name(word: str) -> bool:
    if word in _NOT_NAME or word in _GREET:
        return False
    if word in _NAME:
        return True
    return 1 <= len(word) <= 5 and word[0] in "mn"


def bare_hey(text: str) -> bool:
    words = re.findall(r"[a-z']+", text.lower())
    return words in (["hey"], ["hay"])


def _words_after(words: list[str], chars: int) -> int:
    used = 0
    for index, word in enumerate(words):
        used += len(word)
        if used >= chars:
            return index + 1
    return len(words)


def _has(text: str, phrases: tuple[str, ...]) -> bool:
    padded = f" {text.lower().strip()} "
    return any(f" {phrase} " in padded for phrase in phrases)


_SCOLD_ANYWHERE = ("stop", "go away", "quit it", "cut it out", "leave me alone", "bad mimo")  # scolding words
_SCOLD_START = {"no", "bad", "dont", "don't", "quit"}
_NOT_SCOLDING = {"no problem", "no worries", "no thanks", "no thank you", "no way"}


def scolds(text: str) -> bool:
    """True for scolding words like "stop" or "bad MIMO"."""
    words = re.findall(r"[a-z']+", text.lower())
    said = " ".join(words)
    if _has(said, _SCOLD_ANYWHERE):
        return True
    return 0 < len(words) <= 3 and words[0] in _SCOLD_START and said not in _NOT_SCOLDING


class Memory:
    """Keeps the mood score and decides each reaction."""
    def __init__(self) -> None:
        self.score = 0
        self.listening = False
        self.listen_until = 0.0
        self.pats = 0
        self.last_pat = 0.0
        self.last_touch = 0.0
        self.calm_at = 0.0
        self.last_greet = 0.0
        self.talking_until = 0.0

    @property
    def mood(self) -> str:
        if self.score >= 2:
            return "friendly"
        if self.score <= -2:
            return "annoyed"
        return "neutral"

    def react(self, event: Event) -> Reaction:
        self._relax()
        kind = event.kind
        if kind == "approach":
            return self._look()
        if kind == "leave":
            return self._snapshot()
        if kind == "touch":
            return self._pat(True)
        if kind == "pet":
            return self._pat(False)
        if kind == "poke":
            return self._poke("Hey." if self.score > 0 else "Stop that.")
        if kind == "idle":
            self._drift()
            return self._face("sleepy", "Hey. You still there?")
        if kind == "portrait":
            now = time.monotonic()
            if now - self.last_greet < GREET_AGAIN_S:
                return self._snapshot()
            self.last_greet = now
            emotion = "curious" if self.score >= 0 else "wary"
            return self._face(emotion, "I see you.")
        if kind == "portrait_gone":
            return self._snapshot()
        if kind == "speech":
            return self._speech(event.text)
        return self._snapshot()

    def _speech(self, text: str) -> Reaction:
        said = text.lower().strip()
        if not said:
            return self._snapshot()
        now = time.monotonic()
        if self.listening and now > self.listen_until:
            self.listening = False
        if is_noise(said):
            return self._snapshot()
        heard = _strip_wake(said)
        if heard is None and bare_hey(said):
            heard = ""
        if heard is not None:
            self.listening = True
            self.listen_until = now + LISTEN_FOR_S
            if heard:
                self.listening = False
                return self._ask(heard)
            return self._face("curious", "I'm listening.")
        if _has(said, ("sorry", "my bad")):
            self._add(1)
            if self.score >= 0:
                return self._face("happy", "Okay.")
            return self._face("wary", "Okay.")
        if scolds(said):
            line = "Okay, I'll stop." if _has(said, ("stop",)) else None
            return self._poke(line or ("Hey." if self.score > 0 else "Stop that."))
        if self.listening:
            self.listening = False
            return self._ask(said)
        if _has(said, ("how are you", "how're you", "how do you feel")):
            return {
                "friendly": self._face("happy", "I'm happy."),
                "neutral": self._face("curious", "I'm okay."),
                "annoyed": self._face("angry", "I'm annoyed."),
            }[self.mood]
        words = said.split()
        if words and words[0] in _GREET and asks_question(" ".join(words[1:])):
            return self._ask(" ".join(words[1:]))
        if _has(said, ("hello", "hi", "hey", "good morning", "good evening")):
            if self.score >= 0:
                return self._face("curious", "Hi.")
            return self._face("wary", "Hi.")
        if asks_question(text):
            return self._ask(said)
        if _has(said, ("good", "nice", "cute", "i like you", "thank you", "thanks")):
            self._add(1)
            return self._face("happy", "Thanks.")
        if len(words) >= 4 and now < self.talking_until:
            return self._ask(said)
        if len(words) <= 2:
            return self._snapshot()
        if self.score >= 0:
            return self._face("curious", "I heard you.")
        return self._face("wary", "I heard you.")

    def _pat(self, new_contact: bool) -> Reaction:
        now = time.monotonic()
        if self.score < 0:
            self.pats = 0
            self.calm_at = 0.0
            self.score = 1
        if now - self.last_pat > PAT_GAP_S:
            self.pats = 0
        same_pat = (not new_contact) and (now - self.last_touch) < PAT_GAP_S
        if not same_pat:
            self.pats += 1
            self.last_pat = now
        if new_contact:
            self.last_touch = now
        if self.pats > CUTE_PATS:
            self._upset()
            line = "That's enough." if self.pats == CUTE_PATS + 1 else None
            return Reaction("wary", line, self.mood, self.score, gesture="shake")
        self._add(1)
        line = "Mmm." if self.pats == 1 else None
        return Reaction("happy", line, self.mood, self.score, gesture="pet")

    def _ask(self, question: str) -> Reaction:
        self.talking_until = time.monotonic() + 30.0
        emotion = "curious" if self.score >= 0 else "wary"
        return Reaction(emotion, None, self.mood, self.score, True, question)

    def _look(self) -> Reaction:
        if self.score >= 0:
            return self._face("curious", "Oh, hi.")
        return self._face("wary", "Oh. You again.")

    def _poke(self, line: str) -> Reaction:
        before = self.score
        self._add(-1)
        if before > 0:
            return self._face("hurt", line)
        self._upset()
        return self._face("angry", line)

    def _upset(self) -> None:
        if not self.calm_at:
            self.calm_at = time.monotonic() + CALM_AFTER_S

    def _relax(self) -> None:
        if self.calm_at and time.monotonic() >= self.calm_at:
            self.pats = 0
            self.calm_at = 0.0
            if self.score < 1:
                self.score = 1

    def _face(self, emotion: str, line: str | None) -> Reaction:
        return Reaction(emotion, line, self.mood, self.score)

    def _snapshot(self) -> Reaction:
        return Reaction(None, None, self.mood, self.score)

    def _add(self, delta: int) -> None:
        self.score = max(SCORE_MIN, min(SCORE_MAX, self.score + delta))

    def _drift(self) -> None:
        if self.score > 0:
            self.score -= 1
        elif self.score < 0:
            self.score += 1
