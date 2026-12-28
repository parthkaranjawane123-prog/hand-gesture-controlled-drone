"""Threaded webcam capture and MediaPipe hand landmarker model resolution."""

import threading
from pathlib import Path
import cv2

from config import CAMERA_HEIGHT, CAMERA_INDEX, CAMERA_USE_MJPG, CAMERA_WIDTH


class CameraStream:
    """Background-threaded VideoCapture that always exposes the latest frame."""

    def __init__(
        self,
        src=CAMERA_INDEX,
        width=CAMERA_WIDTH,
        height=CAMERA_HEIGHT,
        use_mjpg=CAMERA_USE_MJPG,
    ):
        self.cap = cv2.VideoCapture(src)
        if use_mjpg:
            self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        try:
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        except Exception:
            pass
        self.lock = threading.Lock()
        self.ret, self.frame = self.cap.read()
        self.running = True
        self._thread = threading.Thread(target=self._update, daemon=True)
        self._thread.start()

    def _update(self):
        while self.running:
            ret, frame = self.cap.read()
            with self.lock:
                self.ret, self.frame = ret, frame

    def read(self):
        """Return (ret, frame_copy) for the most recently captured frame."""
        with self.lock:
            if not self.ret or self.frame is None:
                return self.ret, None
            return self.ret, self.frame.copy()

    def release(self):
        """Stop the capture thread and release the underlying camera device."""
        self.running = False
        self._thread.join(timeout=1.0)
        self.cap.release()


def resolve_hand_model_path():
    """Locate the MediaPipe hand landmarker .task model file."""
    base_dir = Path(__file__).resolve().parent
    candidates = [
        base_dir / "hand_landmarker_full.task",
        base_dir / "hand_landmarker.task",
        Path("hand_landmarker_full.task"),
        Path("hand_landmarker.task"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    raise FileNotFoundError(
        "No hand landmark model file was found. Expected one of: "
        "hand_landmarker_full.task, hand_landmarker.task"
    )
