# `gestures.py`

Handles hand landmark geometry, gesture classification, persistent left/right hand identity assignment, temporal stabilization, and analog RC stick mapping.

## Functions

### Geometry & Throttle Helpers
- `_dist(a, b)`: Euclidean distance between two normalized landmarks.
- `point_in_zone(x, y, zone)`: Checks whether `(x, y)` lies inside `(x0, y0, x1, y1)`.
- `height_to_throttle_target(ly)`: Maps normalized vertical hand height to `[THROTTLE_HEIGHT_MIN, THROTTLE_HEIGHT_MAX]`.
- `height_ratio(ly)`: Normalized `[0.0, 1.0]` height ratio for the HUD throttle gauge.

### Gesture Classifiers
- `is_extended(landmarks, tip, mcp)`: Ratio-based finger extension check relative to wrist-to-MCP length.
- `is_thumb_up(landmarks)` / `is_thumb_down(landmarks)`: Thumb direction check with other four fingers curled.
- `is_two_fingers_up(landmarks)`: Index and middle extended, ring and pinky curled.
- `is_open_palm(landmarks)`: All four non-thumb fingers extended.
- `is_pinching(landmarks)`: Thumb tip and index tip within `PINCH_THRESHOLD`.
- `classify_gesture_right(landmarks)`: Returns `PINCH`, `THUMBS_UP`, `THUMBS_DOWN`, `TWO_FINGERS_UP`, `OPEN_PALM`, or `NONE`.
- `classify_gesture_left(landmarks)`: Same as right hand, with `PINCH` intentionally omitted.

### Hand Identity & Mapping
- `get_hand_center(landmarks)`: Average of palm landmarks `[0, 5, 9, 13, 17]`.
- `assign_hands(result, prev_left_center, prev_right_center)`: Assigns Left/Right hands using MediaPipe handedness (optionally inverted via `INVERT_HANDEDNESS`) with frame-to-frame proximity tie-breaking so hands can cross freely.
- `hand_to_rc_circular(x, y, x_center, y_center)`: Maps right-hand offset to `(rc_pitch, rc_roll)` using a radial dead-zone and exponential response curve (`RIGHT_STICK_EXPO`).
- `hand_to_yaw(x, x_center)`: Maps left-hand horizontal offset to yaw RC value with 1D dead-zone.
- `smooth(current, target)`: Exponential RC smoothing toward target using `RC_SMOOTHING`.

## Classes

### `GestureStabilizer(window, threshold)`
Sliding-window majority-vote filter. Updates `self.stable` only when a gesture appears at least `threshold` times in the last `window` frames, eliminating transient detection flicker.
