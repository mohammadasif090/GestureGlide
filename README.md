# GestureGlide 🖐️✨

> **Glide your mouse cursor through the air using real-time hand tracking and computer vision.**

GestureGlide is a lightweight Python application that transforms your standard laptop webcam into a spatial mouse controller. Point and move your index finger in front of the camera to smoothly glide your OS cursor, and pinch your thumb and index finger together to click.

---

## 📸 Demonstration

https://github.com/user-attachments/assets/5d2527dc-dfd5-4fbd-a0c2-17d34ea56411


*Real-time spatial tracking HUD showing 21-point joint skeleton, fingertip crosshair, active boundary box, and live telemetry (FPS, index ratio, pinch distance, cursor coordinates).*



<p align="center">
  <a href="https://github.com/mohammadasif090/GestureGlide/raw/main/assets/demo.mp4">
    ▶️ <b>Download / Watch Full 1080p Video Recording (assets/demo.mp4)</b>
  </a>
</p>

---

## ✨ Features

- **Transparent Desktop AR Overlay (v0.3)**: Native Windows click-through, always-on-top transparent AR HUD. Floating cursor reticle, real-time gesture badges, and corner hand radar without obscuring desktop workflow or stealing clicks.
- **Zero Extra Hardware**: Works with any standard integrated or USB webcam (no leap motion or depth sensors required).
- **Sub-millisecond Cursor Control**: Uses native Windows `SetCursorPos` with automatic fallback to PyAutoGUI for near-zero latency.
- **Adaptive EMA Smoothing**: Exponential Moving Average (EMA) filtering combined with dead-zone thresholding prevents hand tremor and micro-jitter while keeping cursor motion responsive.
- **Active Area Mapping**: Automatically scales the inner 70% of the camera frame to span 100% of your screen, meaning you never have to strain or move your hand off-camera to reach screen corners.
- **Full Gesture Vocabulary**: Point, left-pinch click, right-pinch click, open-palm scroll, closed-fist drag & drop, and peace-sign precision mode.
- **Thread-Safe Architecture**: Asynchronous tracking pipeline runs MediaPipe and webcam capture on a dedicated worker thread while Tkinter delivers a silky ~60 FPS AR overlay.

---

## 🚀 Quickstart

### 1. Clone the repository
```bash
git clone https://github.com/mohammadasif090/GestureGlide.git
cd GestureGlide
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

> **Note**: On the first run, GestureGlide will automatically download the official MediaPipe `hand_landmarker.task` model bundle (~7.5 MB) if not already present.

### 3. Run GestureGlide
```bash
python main.py
```

---

## 🎮 Controls & Gesture Vocabulary

| Gesture / Action | Result |
| :--- | :--- |
| **Point (Index extended)** | Glides mouse cursor across your desktop |
| **Pinch (Thumb + Index)** | Performs a standard left mouse click (💥 visual badge) |
| **Right Pinch (Thumb + Middle)** | Performs a right mouse click (opens context menus) |
| **Open Palm (Move Up/Down)** | Smooth vertical scroll (📜 visual badge) |
| **Closed Fist** | Grabs and drags objects / windows (✊ visual badge) |
| **Peace Sign (V)** | Precision Mode (reduces cursor speed to 0.3x for fine targeting) |
| **Press `ESC` / `q` or `Ctrl+C`** | Closes camera feed and overlay cleanly |

---

## 🛠️ Project Structure

```
GestureGlide/
├── assets/
│   ├── demo.gif         # Auto-playing demonstration preview
│   ├── demo.mp4         # Full demonstration video recording
│   └── demo.png         # Live demonstration screenshot
├── overlay.py           # Win32 click-through transparent AR desktop overlay
├── overlay_state.py     # Thread-safe state container between tracking and UI
├── main.py              # Main orchestration loop, threading, and camera feed
├── gesture_engine.py    # Temporal state machine for stable gesture classification
├── actions.py           # Action dispatcher translating gestures to OS-level events
├── hand_tracker.py      # MediaPipe Tasks HandLandmarker wrapper & auto-downloader
├── gesture.py           # Geometric landmark calculations & pose diagnostics
├── mouse_control.py     # OS mouse movement, EMA smoothing & Win32/PyAutoGUI bindings
├── config.py            # Centralized settings (thresholds, smoothing, overlay, camera)
├── requirements.txt     # Python package dependencies
├── .gitignore           # Git ignore rules
└── README.md            # Documentation
```

---

## ⚙️ Configuration

Tune parameters in `config.py` to match your environment and preference:

```python
# --- Transparent Overlay (v0.3) ---
ENABLE_OVERLAY = True                 # If True, shows AR desktop overlay
SHOW_OPENCV_DEBUG = False             # If True, also keeps the legacy OpenCV window
OVERLAY_TRANSPARENT_COLOR = "#010101" # Color keyed out as 100% transparent
OVERLAY_THEME_COLOR = "#00FF66"        # Bright neon green accent
OVERLAY_ACCENT_COLOR = "#00D4FF"       # Cyan accent for secondary indicators
OVERLAY_RADAR_WIDTH = 200              # Mini hand radar width (pixels)
OVERLAY_RADAR_HEIGHT = 150             # Mini hand radar height (pixels)
OVERLAY_RADAR_CORNER = "bottom-right"  # "bottom-right", "top-right", "bottom-left"

# --- Mouse Dynamics ---
SMOOTHING_ALPHA = 0.35                 # 0.0 (heavy smoothing) to 1.0 (instant/raw motion)
DEAD_ZONE_RADIUS = 3                   # Pixels of jitter to ignore
PINCH_THRESHOLD = 0.055                # Normalized distance between thumb and index to trigger click
CLICK_COOLDOWN = 0.4                   # Seconds between consecutive clicks (debounce)
```

---

## 📜 License

MIT License. Free to use, modify, and distribute.
