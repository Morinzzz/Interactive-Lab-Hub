"""Finds faces with the webcam."""

from __future__ import annotations

import threading
import time

from mimo.memory import Event


GONE_HOLD_S = 8.0  # no face this long before greeting again
ALONE_AFTER_S = 60.0  # play alone after no one for this long
FACE_WEIGHT = 2.0  # minimum face detector confidence
SURE_PERCENT = 50  # share of frames with a face to say "I see you"
SURE_WINDOW = 8  # frames looked at
SURE_HOLD_PERCENT = 25  # small dips don't count as leaving
LEAVE_LOWS = 6  # frames without a face before they left


class PortraitSense:
    """Turns face counts into "face appeared" and "face gone" events."""
    def __init__(self) -> None:
        self.seen = False
        self.missing_since: float | None = None

    def update(self, count: int, now: float | None = None) -> list[Event]:
        now = time.monotonic() if now is None else now
        present = int(count) > 0
        if present:
            self.missing_since = None
            if not self.seen:
                self.seen = True
                return [Event("portrait", str(int(count)))]
            return []
        if not self.seen:
            return []
        if self.missing_since is None:
            self.missing_since = now
            return []
        if now - self.missing_since >= GONE_HOLD_S:
            self.seen = False
            self.missing_since = None
            return [Event("portrait_gone")]
        return []


def is_sure(hits: list[bool], percent: int = SURE_PERCENT, window: int = SURE_WINDOW) -> bool:
    if len(hits) < window:
        return False
    recent = hits[-window:]
    return int(round(100 * sum(recent) / window)) >= percent


def sure_percent(hits: list[bool], window: int = SURE_WINDOW) -> int:
    if len(hits) < window:
        return 0
    recent = hits[-window:]
    return int(round(100 * sum(recent) / window))


class AloneClock:
    """Tells when MIMO has been alone for a while."""
    def __init__(self, wait: float = ALONE_AFTER_S) -> None:
        self.wait = wait
        self.seen_at: float | None = None

    def update(self, sure: bool, now: float) -> str:
        if self.seen_at is None:
            self.seen_at = now
        if sure:
            self.seen_at = now
            return "here"
        if now - self.seen_at >= self.wait:
            return "alone"
        return "wait"


def frame_face(frame, cascade) -> float | None:
    """Where the face is in the picture: -1 left, 0 middle, 1 right."""
    import cv2

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    gray = cv2.equalizeHist(gray)
    found, _levels, weights = cascade.detectMultiScale3(
        gray,
        scaleFactor=1.1,
        minNeighbors=3,
        minSize=(30, 30),
        outputRejectLevels=True,
    )
    if found is None or len(found) == 0:
        return None
    width = float(frame.shape[1] or 1)
    best = None
    best_area = -1
    weighed = weights is not None and len(weights) > 0
    for index, (x, y, w, h) in enumerate(found):
        if weighed and float(weights[index]) < FACE_WEIGHT:
            continue
        area = int(w) * int(h)
        if area <= best_area:
            continue
        best_area = area
        center = (float(x) + float(w) / 2.0) / width
        best = max(-1.0, min(1.0, (center - 0.5) * 2.0))
    return best


def frame_is_person(frame, cascade) -> bool:
    return frame_face(frame, cascade) is not None


class FaceCamera:
    """Reads the webcam and finds faces in the background."""
    def __init__(self, device: str = "/dev/video0") -> None:
        self.device = device
        self._count = 0
        self._hits: list[bool] = []
        self._sure = False
        self._percent = 0
        self._told = False
        self._low = 0
        self._where: float | None = None
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self.ready = False
        self.note = ""

    def start(self) -> None:
        threading.Thread(target=self._run, name="mimo-eyes", daemon=True).start()

    def count(self) -> int:
        with self._lock:
            return self._count

    def sure(self) -> bool:
        with self._lock:
            return self._sure

    def percent(self) -> int:
        with self._lock:
            return self._percent

    def look(self) -> float | None:
        with self._lock:
            return self._where

    def record(self, hit: bool, where: float | None = None) -> None:
        with self._lock:
            self._hits.append(bool(hit))
            if len(self._hits) > SURE_WINDOW:
                self._hits = self._hits[-SURE_WINDOW:]
            percent = sure_percent(self._hits)
            if self._sure:
                if len(self._hits) >= SURE_WINDOW and percent >= SURE_HOLD_PERCENT:
                    self._low = 0
                    sure = True
                else:
                    self._low += 1
                    sure = self._low < LEAVE_LOWS
            else:
                self._low = 0
                sure = is_sure(self._hits)
            became = sure and not self._sure
            lost = self._sure and not sure
            self._percent = percent
            self._sure = sure
            self._count = 1 if sure else 0
            if hit and where is not None:
                if self._where is None:
                    self._where = where
                else:
                    self._where = self._where * 0.35 + where * 0.65
            else:
                self._where = None
            first = not self._told and len(self._hits) >= SURE_WINDOW
            if first:
                self._told = True
        if first:
            print(f"camera: on, {percent}% person")
        elif became:
            print(f"camera: {percent}% sure this is a person")
        elif lost:
            print("camera: person left the frame")

    def close(self) -> None:
        self._stop.set()

    def _run(self) -> None:
        try:
            import cv2
        except ImportError:
            self.note = "opencv is not installed, so MIMO cannot see faces"
            print(self.note)
            return
        folder = cv2.data.haarcascades
        cascades = []
        for name in ("haarcascade_frontalface_default.xml", "haarcascade_frontalface_alt2.xml"):
            cascade = cv2.CascadeClassifier(folder + name)
            if not cascade.empty():
                cascades.append(cascade)
        if not cascades:
            self.note = "face model missing"
            print(self.note)
            return
        cap = cv2.VideoCapture(self.device)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        if not cap.isOpened():
            self.note = f"camera did not open: {self.device}"
            print(self.note)
            return
        self.ready = True
        print(f"Watching for a face on {self.device}")
        for _ in range(5):
            cap.read()
        try:
            while not self._stop.is_set():
                ok, frame = cap.read()
                if not ok:
                    time.sleep(0.2)
                    continue
                where = None
                for cascade in cascades:
                    found = frame_face(frame, cascade)
                    if found is not None:
                        where = found
                        break
                self.record(where is not None, where)
                time.sleep(0.1)
        except Exception as exc:
            self.note = f"camera stopped: {exc}"
            print(self.note)
        cap.release()
