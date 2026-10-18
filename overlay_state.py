"""Thread-safe state container passing tracking metrics to the overlay."""

import threading
import time
from typing import Optional, List, Tuple


class OverlayState:
    """Thread-safe snapshot of what the overlay needs to draw."""

    def __init__(self):
        self._lock = threading.Lock()
        self.cursor_pos: Optional[Tuple[int, int]] = None
        self.status: str = "NO HAND"
        self.gesture_name: str = "NONE"
        self.fps: float = 0.0
        self.is_clicking: bool = False
        self.is_dragging: bool = False
        self.is_scrolling: bool = False
        self.pinch_dist: float = 0.0
        self.index_ratio: float = 0.0
        self.landmarks: Optional[List[Tuple[float, float, float]]] = None
        self.last_update_time: float = time.time()

    def update(
        self,
        cursor_pos: Optional[Tuple[int, int]],
        status: str,
        gesture_name: str,
        fps: float,
        is_clicking: bool = False,
        is_dragging: bool = False,
        is_scrolling: bool = False,
        pinch_dist: float = 0.0,
        index_ratio: float = 0.0,
        landmarks: Optional[List[Tuple[float, float, float]]] = None,
    ):
        with self._lock:
            self.cursor_pos = cursor_pos
            self.status = status
            self.gesture_name = gesture_name
            self.fps = fps
            self.is_clicking = is_clicking
            self.is_dragging = is_dragging
            self.is_scrolling = is_scrolling
            self.pinch_dist = pinch_dist
            self.index_ratio = index_ratio
            self.landmarks = landmarks
            self.last_update_time = time.time()

    def snapshot(self) -> dict:
        with self._lock:
            return {
                "cursor_pos": self.cursor_pos,
                "status": self.status,
                "gesture_name": self.gesture_name,
                "fps": self.fps,
                "is_clicking": self.is_clicking,
                "is_dragging": self.is_dragging,
                "is_scrolling": self.is_scrolling,
                "pinch_dist": self.pinch_dist,
                "index_ratio": self.index_ratio,
                "landmarks": list(self.landmarks) if self.landmarks else None,
                "age": time.time() - self.last_update_time,
            }
