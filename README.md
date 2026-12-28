# Hand Gesture Controlled Drone

A real-time Python application for flying a Wi-Fi drone using dual-hand computer vision gestures detected via **MediaPipe** and **OpenCV**, complete with a glass-panel flight HUD, pre-flight calibration, keyboard fallback, safety interlocks, and session flight logging.

---

## Architecture Overview

```mermaid
flowchart LR
    Cam["camera.py<br/>CameraStream"] --> Main["main.py<br/>Vision & HUD Loop"]
    Main --> Gest["gestures.py<br/>Classify & Stabilize"]
    Gest --> State["state.py<br/>Thread-Safe Shared State"]
    KB["keyboard_control.py<br/>WASD Listener"] --> State
    State --> Drone["drone_controller.py<br/>50 Hz Control Loop"]
    Drone --> Log["flight_logger.py<br/>Session Logger"]
    State --> HUD["hud_ui.py<br/>Flight HUD Renderer"]
    HUD --> Main
    Cfg["config.py<br/>Constants & Tuning"] -.-> Main
    Cfg -.-> Gest
    Cfg -.-> Drone
    Cfg -.-> HUD
    Cfg -.-> Cam
```

---

## Project Structure

| File | Responsibility | Documentation |
| :--- | :--- | :--- |
| `main.py` | Application entrypoint: MediaPipe setup, pre-flight gate, main loop | [docs/main.md](docs/main.md) |
| `config.py` | All tuning constants, RC ranges, safety limits, camera & UI settings | [docs/config.md](docs/config.md) |
| `state.py` | Thread-safe `shared` dictionary and `threading.Lock` | [docs/state.md](docs/state.md) |
| `camera.py` | Threaded `CameraStream` and MediaPipe model path resolver | [docs/camera.md](docs/camera.md) |
| `gestures.py` | Hand identity assignment, gesture classifiers, stabilizer, RC mapping | [docs/gestures.md](docs/gestures.md) |
| `keyboard_control.py` | Background `pynput` listener for `WASD` throttle/yaw fallback | [docs/keyboard_control.md](docs/keyboard_control.md) |
| `flight_logger.py` | Timestamped flight event & duration logger | [docs/flight_logger.md](docs/flight_logger.md) |
| `drone_controller.py` | 50 Hz drone control loop, level check, state machine, panic reset | [docs/drone_controller.md](docs/drone_controller.md) |
| `hud_ui.py` | OpenCV dark glass-panel flight HUD and pre-flight setup overlay | [docs/hud_ui.md](docs/hud_ui.md) |
| `axis_calib.json` | Saved pitch/roll axis calibration parameters | — |
| `hand_landmarker.task` | MediaPipe Hand Landmarker model weights | — |
| `requirements.txt` | Python package dependencies | — |
| `docs/COMMANDS.md` | Full CLI command reference (setup, run, git, troubleshooting) | [docs/COMMANDS.md](docs/COMMANDS.md) |
| `docs/Hand_Gesture_Controlled_Drone_Guide.pdf` | Illustrated 4-page technical guide (hardware, software & flowcharts) | [Download PDF](docs/Hand_Gesture_Controlled_Drone_Guide.pdf) |

---

## Quick Start

> For all commands across PowerShell, CMD, and macOS/Linux, see [docs/COMMANDS.md](docs/COMMANDS.md).

1. **Create & activate a virtual environment**:
   ```bash
   python -m venv venv
   # Windows PowerShell
   .\venv\Scripts\Activate.ps1
   # macOS / Linux
   source venv/bin/activate
   ```
2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Connect to the drone's Wi-Fi network**, place the drone on a flat level surface, and run:
   ```bash
   python main.py
   ```
4. **Complete Pre-Flight Setup**:
   Hold both hands inside the left and right target boxes for `1.0` second until the progress bar reaches 100%.

---

## Hand Controls

### Right Hand (Flight Commands & Pitch/Roll)

| Gesture | Action | Description |
| :--- | :--- | :--- |
| Thumbs Up | **Arm Drone** | Arms motors (blocked if drone tilt > `±10°`) |
| Two Fingers Up | **Takeoff** | Launches into hover after arming |
| Open Palm | **Pitch & Roll** | Move up/down for pitch, left/right for roll around neutral center |
| Pinch (Thumb + Index) | **Hover Hold** | Locks pitch, roll, and yaw at current values |
| Thumbs Down (1st) | **Land** | Triggers gentle automatic landing |
| Thumbs Down (2nd) | **Disarm** | Disarms motors once landed |

### Left Hand (Throttle & Yaw)

| Position / Motion | Action | Description |
| :--- | :--- | :--- |
| Hand High in Frame | **Throttle Up** | Analog climb toward `THROTTLE_HEIGHT_MAX` (`1700`) |
| Hand Low in Frame | **Throttle Down** | Analog descend toward `THROTTLE_HEIGHT_MIN` (`1300`) |
| Move Left / Right | **Yaw Left / Right** | Proportional rotation relative to calibrated neutral X |

### Keyboard Fallback & Emergency Reset

| Input | Function |
| :--- | :--- |
| `W` / `S` | Throttle Up / Down (when left hand is absent) |
| `A` / `D` | Yaw Left / Right (when left hand is absent) |
| `Q` | Quit safely (auto-lands, disarms, and closes the HUD) |
| Hold Thumbs Down (`3s`) | **Panic Reset** — forces immediate land & disarm |

---

## Safety Features

- **Pre-Flight Calibration Gate**: Arming is blocked until both hands are held steady in their setup zones.
- **Level-Surface Check**: Blocks arming if roll or pitch exceeds `±10°` over 3 consecutive checks.
- **Gesture Stabilization**: Sliding-window majority vote (`6/8` frames) prevents single-frame flicker.
- **Takeoff Grace Window**: Holds neutral RC override for `1.0s` after takeoff before applying stick input.
- **Emergency Panic Reset**: Holding Thumbs Down for `3.0s` forces landing and disarms immediately.
- **Graceful Shutdown**: Closing the app automatically lands and disarms if the drone is armed.

---

## Requirements

- **Python**: 3.8 – 3.11 (3.10 or 3.11 recommended)
- **Hardware**: Wi-Fi drone with Python SDK support, webcam (640×480 minimum), PC/laptop with Wi-Fi
- **Model File**: `hand_landmarker.task` (included in repository; also downloadable from [Google MediaPipe Models](https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task))

---

## Troubleshooting

- **`ARM BLOCKED — SURFACE NOT LEVEL`**: Place the drone on a flat surface (tilt must be within `±10°`).
- **`[Drone] NOT CONNECTED`**: Confirm your PC is connected to the drone's Wi-Fi hotspot and no other client is attached.
- **Choppy / blocky webcam feed**: Set `CAMERA_USE_MJPG = False` in `config.py` to fall back to raw YUV capture.
- **Hands swapped**: Flip `INVERT_HANDEDNESS` in `config.py`.
- **Missing `pynput`**: Install with `pip install pynput` to enable `WASD` fallback controls.
