"""GestureGlide v0.3 — Transparent Desktop Overlay (AR HUD).

Usage:
    python main.py

Controls:
    - Point (index extended): Glide cursor
    - Pinch (thumb + index): Left click
    - Right pinch (thumb + middle): Right click
    - Open palm + move up/down: Scroll
    - Closed fist: Drag & drop
    - Peace sign (V): Precision mode (fine cursor control)
    - Press ESC or 'q' in debug window or Ctrl+C in terminal to quit
"""

import sys
import threading
import time
import cv2

# Reconfigure stdout/stderr for UTF-8 support on Windows terminals
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import config
from hand_tracker import HandTracker
from gesture import get_diagnostics
from mouse_control import MouseController
from gesture_engine import GestureEngine
from actions import ActionDispatcher
from overlay_state import OverlayState
from overlay import TransparentOverlay


def draw_hud(
    frame,
    status: str,
    cursor_pos: tuple[int, int] | None,
    actions: dict,
    diag: dict | None,
    fps: float,
):
    """Draw rich HUD overlay on the debug frame."""
    h, w = frame.shape[:2]

    # 1. Draw Active Interaction Region Box
    pad_x = int(getattr(config, "CAMERA_PADDING_X", 0.15) * w)
    pad_y = int(getattr(config, "CAMERA_PADDING_Y", 0.15) * h)
    cv2.rectangle(
        frame,
        (pad_x, pad_y),
        (w - pad_x, h - pad_y),
        (180, 180, 180),
        1,
        lineType=cv2.LINE_AA,
    )
    cv2.putText(
        frame,
        "Screen Boundary",
        (pad_x + 6, pad_y + 16),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.4,
        (180, 180, 180),
        1,
    )

    # 2. Draw Fingertip / Palm Crosshair
    if diag is not None:
        tip_x_px = int(diag["tip_pos"][0] * w)
        tip_y_px = int(diag["tip_pos"][1] * h)
        ring_color = (0, 255, 0)
        if actions.get("precision"):
            ring_color = (255, 200, 0)
        elif status == "FIST":
            ring_color = (0, 140, 255)
        elif status == "PALM":
            ring_color = (255, 255, 0)
        cv2.circle(frame, (tip_x_px, tip_y_px), 14, ring_color, 2, lineType=cv2.LINE_AA)
        cv2.circle(frame, (tip_x_px, tip_y_px), 3, ring_color, -1)

    # 3. Top Status Bar (semi-transparent)
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (w, 72), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)

    # Status text & color
    if status in ("POINT", "CLICK", "RCLICK", "PALM", "FIST", "PEACE"):
        status_color = (0, 255, 0)
    elif status == "HAND DETECTED":
        status_color = (0, 200, 255)
    else:
        status_color = (0, 0, 255)

    cv2.putText(
        frame,
        f"Gesture: {status}",
        (12, 28),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        status_color,
        2,
    )

    # FPS counter
    cv2.putText(
        frame,
        f"FPS: {fps:.0f}",
        (w - 90, 28),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (255, 255, 255),
        1,
    )

    # Secondary info line
    if diag is not None:
        fingers_txt = f"Fingers: {diag.get('extended_finger_count', 0)}"
        idx_txt = f"Idx: {diag['index_ratio']:.2f}"
        pinch_txt = f"Pinch: {diag['pinch_dist']:.3f}"
        r_pinch_txt = f"RPinch: {diag.get('right_click_dist', 0.0):.3f}"
        sub_text = f"{fingers_txt} | {idx_txt} | {pinch_txt} | {r_pinch_txt}"
        cv2.putText(
            frame,
            sub_text,
            (12, 54),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.42,
            (220, 220, 220),
            1,
        )

        if cursor_pos is not None:
            pos_text = f"Cursor: ({cursor_pos[0]}, {cursor_pos[1]})"
            cv2.putText(
                frame,
                pos_text,
                (w - 240, 54),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                (0, 255, 255),
                1,
            )

    # Action badge indicators in header
    badge_x = w - 260
    if actions.get("clicked"):
        cv2.circle(frame, (badge_x, 22), 9, (0, 0, 255), -1)
        cv2.putText(frame, "CLICK", (badge_x + 14, 27), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 255), 2)
    elif actions.get("right_clicked"):
        cv2.circle(frame, (badge_x, 22), 9, (255, 0, 255), -1)
        cv2.putText(frame, "R-CLICK", (badge_x + 14, 27), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 0, 255), 2)
    elif actions.get("scrolled"):
        cv2.putText(frame, "SCROLL", (badge_x, 27), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 0), 2)
    elif actions.get("drag_started") or status == "FIST":
        cv2.putText(frame, "DRAGGING", (badge_x, 27), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 165, 255), 2)
    elif actions.get("precision"):
        cv2.putText(frame, "PRECISION", (badge_x, 27), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 200, 0), 2)


def tracking_thread_fn(state: OverlayState | None, stop_event: threading.Event):
    """Runs the webcam capture, MediaPipe inference, mouse control, and state updates."""
    tracker = HandTracker()
    mouse = MouseController()
    engine = GestureEngine()
    dispatcher = ActionDispatcher(mouse)

    cap = cv2.VideoCapture(config.CAMERA_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAMERA_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAMERA_HEIGHT)

    if not cap.isOpened():
        print("ERROR: Could not open webcam! Please check CAMERA_INDEX in config.py.")
        stop_event.set()
        return

    show_opencv = getattr(config, "SHOW_OPENCV_DEBUG", False) or getattr(config, "SHOW_DEBUG_WINDOW", False)
    if show_opencv:
        cv2.namedWindow(config.DEBUG_WINDOW_NAME, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(config.DEBUG_WINDOW_NAME, config.CAMERA_WIDTH, config.CAMERA_HEIGHT)
        if getattr(config, "DEBUG_WINDOW_TOPMOST", True):
            try:
                cv2.setWindowProperty(config.DEBUG_WINDOW_NAME, cv2.WND_PROP_TOPMOST, 1)
            except Exception:
                pass

    print("\nTracking loop started.")
    last_log_time = 0.0
    frame_count = 0
    fps_start_time = time.time()
    current_fps = 0.0

    try:
        while not stop_event.is_set():
            ret, frame = cap.read()
            if not ret:
                time.sleep(0.01)
                continue

            now = time.time()

            # FPS calculation
            frame_count += 1
            if now - fps_start_time >= 1.0:
                current_fps = frame_count / (now - fps_start_time)
                frame_count = 0
                fps_start_time = now

            # Flip frame horizontally for intuitive mirror view
            frame = cv2.flip(frame, 1)

            # Process with MediaPipe HandLandmarker
            results = tracker.process(frame)
            landmarks = tracker.get_landmarks(results)

            status = "NO HAND"
            cursor_pos = None
            diag = None
            actions = {
                "moved": False,
                "clicked": False,
                "right_clicked": False,
                "scrolled": False,
                "drag_started": False,
                "drag_stopped": False,
                "precision": False,
                "cursor_pos": None,
                "gesture_name": "none",
            }

            if landmarks is not None:
                diag = get_diagnostics(landmarks)
                event = engine.update(landmarks)
                actions = dispatcher.dispatch(event, now)

                gesture_name = event.gesture.value.upper()
                status = gesture_name if gesture_name != "NONE" else "HAND DETECTED"
                cursor_pos = actions.get("cursor_pos") or mouse.current_pos
            else:
                event = engine.update(None)
                actions = dispatcher.dispatch(event, now)

            # Terminal log
            if now - last_log_time >= config.TERMINAL_LOG_INTERVAL:
                last_log_time = now
                timestamp = time.strftime("%H:%M:%S")

                if landmarks is None:
                    print(f"[{timestamp}] ❌ [NO HAND] Hand not seen by camera...")
                else:
                    action_str = ""
                    if actions["clicked"]:
                        action_str += " | 🖱️ LEFT CLICK"
                    if actions["right_clicked"]:
                        action_str += " | 🖱️ RIGHT CLICK"
                    if actions["scrolled"]:
                        action_str += " | 📜 SCROLL"
                    if actions["drag_started"]:
                        action_str += " | ✊ DRAG START"
                    if actions["drag_stopped"]:
                        action_str += " | 🖐️ DRAG END"
                    if actions["precision"]:
                        action_str += " | 🎯 PRECISION"

                    fingers_cnt = diag.get("extended_finger_count", 0) if diag else 0
                    print(
                        f"[{timestamp}] 🟢 [{status}] Fingers: {fingers_cnt} "
                        f"-> Cursor: {cursor_pos} | FPS: {current_fps:.0f}{action_str}"
                    )

            # Update thread-safe overlay state
            if state is not None:
                is_dragging = getattr(dispatcher, "is_dragging", False) or actions.get("drag_started", False)
                is_scrolling = actions.get("scrolled", False)
                is_clicking = actions.get("clicked", False) or actions.get("right_clicked", False)
                pinch_dist = diag.get("pinch_dist", 0.0) if diag else 0.0
                index_ratio = diag.get("index_ratio", 0.0) if diag else 0.0

                state.update(
                    cursor_pos=cursor_pos,
                    status=status,
                    gesture_name=status if status != "HAND DETECTED" else "TRACKING",
                    fps=current_fps,
                    is_clicking=is_clicking,
                    is_dragging=is_dragging,
                    is_scrolling=is_scrolling,
                    pinch_dist=pinch_dist,
                    index_ratio=index_ratio,
                    landmarks=landmarks,
                )

            # Legacy / Optional OpenCV Debug HUD
            if show_opencv:
                tracker.draw_landmarks(frame, results)
                draw_hud(frame, status, cursor_pos, actions, diag, current_fps)
                cv2.imshow(config.DEBUG_WINDOW_NAME, frame)
                key = cv2.waitKey(1) & 0xFF
                if key == 27 or key == ord("q"):
                    stop_event.set()
                    break

        if not show_opencv:
            time.sleep(0.001)

    finally:
        cap.release()
        tracker.release()
        if show_opencv:
            cv2.destroyAllWindows()
        print("Webcam released.")


def main():
    print("=" * 65)
    print("  GestureGlide v0.3 — Transparent Desktop Overlay (AR HUD)")
    print("=" * 65)
    print("  [Gesture Controls]")
    print("    - Point (Index extended)         -> Glide cursor")
    print("    - Pinch (Thumb + Index)          -> Left Click")
    print("    - Right Pinch (Thumb + Middle)   -> Right Click")
    print("    - Open Palm (Move Up/Down)       -> Scroll")
    print("    - Closed Fist                    -> Drag & Drop")
    print("    - Peace Sign (V)                 -> Precision Mode (0.3x speed)")
    print("    - Press ESC or 'q' in debug window or Ctrl+C to quit")
    print("=" * 65)

    if getattr(config, "ENABLE_OVERLAY", True):
        state = OverlayState()
        stop_event = threading.Event()
        t_thread = threading.Thread(
            target=tracking_thread_fn,
            args=(state, stop_event),
            daemon=True,
        )
        t_thread.start()

        overlay = TransparentOverlay(state)

        # Allow cleanly closing overlay window when stop_event is set
        def check_stop():
            if stop_event.is_set():
                overlay.close()
            else:
                overlay.root.after(100, check_stop)

        overlay.root.after(100, check_stop)

        try:
            overlay.start()
        except KeyboardInterrupt:
            pass
        finally:
            stop_event.set()
            overlay.close()
            t_thread.join(timeout=1.0)
            print("Overlay and tracking shut down cleanly.")
    else:
        # Run in standalone thread without overlay
        stop_event = threading.Event()
        try:
            tracking_thread_fn(None, stop_event)
        except KeyboardInterrupt:
            stop_event.set()


if __name__ == "__main__":
    main()
