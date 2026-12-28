# `config.py`

Central configuration module containing every tunable constant for vision, gesture detection, RC signal mapping, safety limits, camera capture, and the OpenCV HUD layout.

## Key Sections

| Section | Examples | Purpose |
| :--- | :--- | :--- |
| Pre-flight setup | `SETUP_LEFT_ZONE`, `SETUP_RIGHT_ZONE`, `SETUP_HOLD_DURATION` | Normalized bounding boxes and hold time for hand calibration |
| Gesture stabilization & RC ranges | `STABILITY_WINDOW`, `STABILITY_THRESHOLD`, `RC_MIN`, `RC_MID`, `RC_MAX`, `RC_SMOOTHING` | Majority-vote window and safe RC pulse limits |
| Height-based throttle | `THROTTLE_HEIGHT_MIN`, `THROTTLE_HEIGHT_MAX`, `THROTTLE_ZONE_TOP`, `THROTTLE_ZONE_BOTTOM`, `THROTTLE_RAMP_RATE`, `THROTTLE_IIR` | Analog height-to-throttle mapping and ramp smoothing |
| Landmark thresholds | `FINGER_TIP_MCP`, `FINGER_EXTEND_RATIO`, `PINCH_THRESHOLD` | Geometric thresholds for finger extension and pinch detection |
| Safety & control timing | `CONTROL_LOOP_DT`, `GESTURE_COOLDOWN`, `LEVEL_THRESHOLD_DEG`, `PANIC_RESET_HOLD_SEC`, `TAKEOFF_GRACE_SEC` | 50 Hz loop interval, cooldowns, tilt safety limit, and panic hold duration |
| Stick sensitivity | `RIGHT_STICK_RADIUS`, `RIGHT_STICK_DEADZONE`, `RIGHT_STICK_EXPO`, `YAW_DEFLECTION`, `YAW_DEAD_1D` | Exponential pitch/roll curve and yaw dead-zone tuning |
| Hand identity & MediaPipe | `INVERT_HANDEDNESS`, `MIN_HAND_DETECTION_CONFIDENCE`, `MIN_HAND_PRESENCE_CONFIDENCE`, `MIN_TRACKING_CONFIDENCE` | Handedness flip for mirrored webcams and detector thresholds |
| Camera settings | `CAMERA_INDEX`, `CAMERA_WIDTH`, `CAMERA_HEIGHT`, `CAMERA_USE_MJPG` | Capture device index, resolution, and MJPG toggle |
| UI palette & layout | `WINDOW_TITLE`, `TOP_BAR_H`, `PANEL_W`, `PANEL_H`, `GESTURE_COLORS` | BGR colors, window dimensions, and HUD panel sizing |

## Tuning Tips

- **Oversensitive pitch/roll**: Increase `RIGHT_STICK_RADIUS` or raise `RIGHT_STICK_EXPO` (e.g. `1.8`).
- **Drift near center**: Increase `RIGHT_STICK_DEADZONE` or `YAW_DEAD_1D`.
- **Swapped left/right hands**: Toggle `INVERT_HANDEDNESS`.
- **Blocky webcam video**: Set `CAMERA_USE_MJPG = False`.
