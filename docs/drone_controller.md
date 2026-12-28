# `drone_controller.py`

Manages the drone Wi-Fi connection, level-surface safety check, gesture state machine, keyboard fallback mixing, emergency panic reset, and 50 Hz RC command transmission loop.

## Functions

### `check_level_surface(drone, retries, threshold)`
Reads the drone's roll and pitch attitude multiple times and returns `(is_level, roll_deg, pitch_deg)`. Arming is blocked if either axis exceeds `±LEVEL_THRESHOLD_DEG` (`±10°`).

### `drone_thread()`
1. Connects to the drone via the flight controller SDK and marks `shared["drone_connected"]`.
2. Creates a `FlightLogger` session log.
3. Reads stabilized gestures, hand coordinates, calibration centers, and keyboard state on every tick (`CONTROL_LOOP_DT = 0.02s`, ~50 Hz).
4. Enforces the flight state machine:
   - `THUMBS_UP` → Arm (after pre-flight setup + level check)
   - `TWO_FINGERS_UP` → Takeoff (when armed and landed)
   - `THUMBS_DOWN` (1st) → Land (when armed and airborne)
   - `THUMBS_DOWN` (2nd) → Disarm (when armed and landed)
   - `PINCH` → Hover Hold (locks pitch, roll, yaw)
   - Hold `THUMBS_DOWN` for `PANIC_RESET_HOLD_SEC` (`3.0s`) → Force land & disarm
5. Applies IIR filtering and ramp-rate limiting to height-based throttle, exponential smoothing to pitch/roll/yaw, and sends RC commands after `TAKEOFF_GRACE_SEC`.
6. On exit (`finally`), automatically lands and disarms if still armed, and closes the flight log.
