"""Windows Transparent Click-Through Overlay for GestureGlide."""

import ctypes
import sys
import tkinter as tk
import config
from overlay_state import OverlayState

# Win32 Constants
GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOPMOST = 0x00000008
LWA_COLORKEY = 0x00000001


class TransparentOverlay:
    """Creates and manages an always-on-top, click-through transparent desktop canvas."""

    def __init__(self, state: OverlayState):
        self.state = state
        # Enable Per-Monitor DPI awareness on Windows before creating Tkinter root
        if sys.platform == "win32":
            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except Exception:
                pass

        self.root = tk.Tk()

        # Fullscreen borderless window
        self.screen_w = self.root.winfo_screenwidth()
        self.screen_h = self.root.winfo_screenheight()
        self.root.geometry(f"{self.screen_w}x{self.screen_h}+0+0")
        self.root.overrideredirect(True)
        self.root.wm_attributes("-topmost", True)

        # Set transparent key
        self.trans_color = config.OVERLAY_TRANSPARENT_COLOR
        self.root.config(bg=self.trans_color)
        self.root.wm_attributes("-transparentcolor", self.trans_color)

        # Canvas for AR drawing
        self.canvas = tk.Canvas(
            self.root,
            width=self.screen_w,
            height=self.screen_h,
            bg=self.trans_color,
            highlightthickness=0,
        )
        self.canvas.pack(fill="both", expand=True)

        self._running = True
        self._setup_radar_coords()

        # Apply Win32 Click-Through Styles after window is mapped
        self.root.update_idletasks()
        self._apply_click_through()

    def _apply_click_through(self):
        """Invoke Win32 API to make window transparent to input events."""
        if sys.platform != "win32":
            return
        hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
        if not hwnd:
            hwnd = self.root.winfo_id()
        style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        # Add WS_EX_LAYERED and WS_EX_TRANSPARENT
        ctypes.windll.user32.SetWindowLongW(
            hwnd, GWL_EXSTYLE, style | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOPMOST
        )

    def _setup_radar_coords(self):
        """Calculate screen position for the corner radar HUD."""
        rw = config.OVERLAY_RADAR_WIDTH
        rh = config.OVERLAY_RADAR_HEIGHT
        pad = 24
        corner = config.OVERLAY_RADAR_CORNER

        if corner == "bottom-right":
            self.rx0 = self.screen_w - rw - pad
            self.ry0 = self.screen_h - rh - pad
        elif corner == "top-right":
            self.rx0 = self.screen_w - rw - pad
            self.ry0 = pad
        elif corner == "bottom-left":
            self.rx0 = pad
            self.ry0 = self.screen_h - rh - pad
        else:  # top-left
            self.rx0 = pad
            self.ry0 = pad
        self.rx1 = self.rx0 + rw
        self.ry1 = self.ry0 + rh

    def draw_radar(self, landmarks, status: str, fps: float):
        """Draw the corner radar HUD displaying the mini hand skeleton."""
        # Radar background plate (dark high-tech backing)
        self.canvas.create_rectangle(
            self.rx0, self.ry0, self.rx1, self.ry1,
            fill="#0a0a0a", outline="#00FF66", width=1, dash=(4, 4)
        )
        # Radar header
        header_text = f"GestureGlide [{status}] | {fps:.0f} FPS"
        self.canvas.create_text(
            self.rx0 + 10, self.ry0 - 14,
            text=header_text, fill=config.OVERLAY_THEME_COLOR,
            anchor="w", font=("Consolas", 10, "bold")
        )

        if not landmarks:
            self.canvas.create_text(
                (self.rx0 + self.rx1) // 2, (self.ry0 + self.ry1) // 2,
                text="Waiting for hand...", fill="#888888",
                font=("Consolas", 10, "italic")
            )
            return

        # Mini skeleton landmark drawing
        rw = self.rx1 - self.rx0
        rh = self.ry1 - self.ry0

        # Hand connections (MediaPipe index pairs)
        connections = [
            (0, 1), (1, 2), (2, 3), (3, 4),        # Thumb
            (0, 5), (5, 6), (6, 7), (7, 8),        # Index
            (5, 9), (9, 10), (10, 11), (11, 12),   # Middle
            (9, 13), (13, 14), (14, 15), (15, 16), # Ring
            (13, 17), (17, 18), (18, 19), (19, 20),# Pinky
            (0, 17)                                # Palm base
        ]

        # Auto-center and fit hand within the radar box
        xs = [pt[0] for pt in landmarks]
        ys = [pt[1] for pt in landmarks]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        span_x = max(max_x - min_x, 0.05)
        span_y = max(max_y - min_y, 0.05)

        # 15px inner padding
        pad_box = 15
        draw_w = rw - 2 * pad_box
        draw_h = rh - 2 * pad_box
        scale = min(draw_w / span_x, draw_h / span_y)

        mid_x = (min_x + max_x) / 2
        mid_y = (min_y + max_y) / 2
        box_cx = (self.rx0 + self.rx1) / 2
        box_cy = (self.ry0 + self.ry1) / 2

        pts = {}
        for idx, (lx, ly, _) in enumerate(landmarks):
            px = int(box_cx + (lx - mid_x) * scale)
            py = int(box_cy + (ly - mid_y) * scale)
            pts[idx] = (px, py)

        for a, b in connections:
            if a in pts and b in pts:
                self.canvas.create_line(
                    pts[a][0], pts[a][1], pts[b][0], pts[b][1],
                    fill="#00AA44", width=2
                )

        # Draw joints
        for idx, (px, py) in pts.items():
            r = 4 if idx in (4, 8, 12, 16, 20) else 2.5
            joint_color = config.OVERLAY_ACCENT_COLOR if idx == 8 else config.OVERLAY_THEME_COLOR
            self.canvas.create_oval(
                px - r, py - r, px + r, py + r,
                fill=joint_color, outline=""
            )

    def draw_cursor_elements(self, data: dict):
        """Draw cursor aura, reticle, and gesture badge pill."""
        cursor_pos = data["cursor_pos"]
        if not cursor_pos:
            return

        cx, cy = cursor_pos
        r = config.OVERLAY_RETICLE_RADIUS

        color = config.OVERLAY_THEME_COLOR
        if data["is_clicking"]:
            color = config.OVERLAY_CLICK_COLOR
            r += 6
        elif data["is_dragging"]:
            color = "#FFAA00"
        elif data["is_scrolling"]:
            color = config.OVERLAY_ACCENT_COLOR

        # Outer ring
        self.canvas.create_oval(
            cx - r, cy - r, cx + r, cy + r,
            outline=color, width=2
        )
        # Center dot
        self.canvas.create_oval(
            cx - 2, cy - 2, cx + 2, cy + 2,
            fill=color, outline=""
        )

        # Floating gesture label pill
        gesture = data["gesture_name"]
        if gesture and gesture != "NONE":
            pill_text = f" {gesture.upper()} "
            if data["is_clicking"]:
                pill_text = " 💥 CLICK "
            elif data["is_dragging"]:
                pill_text = " ✊ DRAGGING "
            elif data["is_scrolling"]:
                pill_text = " 📜 SCROLL "

            self.canvas.create_text(
                cx, cy - r - 12,
                text=pill_text, fill=color,
                font=("Consolas", 10, "bold")
            )

    def render_frame(self):
        """Periodic UI render step triggered via Tkinter after()."""
        if not self._running:
            return

        try:
            self.canvas.delete("all")
            data = self.state.snapshot()

            # If data is stale (> FADE_TIMEOUT), do not draw cursor elements
            if data["age"] <= config.OVERLAY_FADE_TIMEOUT:
                self.draw_cursor_elements(data)

            # Always draw radar HUD
            self.draw_radar(data["landmarks"], data["status"], data["fps"])

            # Schedule next render at ~60 Hz (16 ms)
            if self._running:
                self.root.after(16, self.render_frame)
        except (tk.TclError, Exception):
            self._running = False

    def start(self):
        """Start the overlay loop."""
        self.root.after(16, self.render_frame)
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            self.close()

    def close(self):
        """Shut down overlay cleanly."""
        self._running = False
        try:
            self.root.destroy()
        except Exception:
            pass
