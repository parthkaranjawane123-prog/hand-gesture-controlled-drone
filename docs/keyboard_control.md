# `keyboard_control.py`

Runs a background `pynput` keyboard listener that provides `WASD` fallback control for throttle and yaw when the left hand is not visible.

## Functions

### `keyboard_thread()`
- Returns immediately if `pynput` is not installed (`PYNPUT_AVAILABLE` is `False`).
- Tracks key press/release events for `w`, `a`, `s`, and `d`.
- Updates `shared["keys"]` safely using `state.lock`.
- Exits cleanly when `shared["running"]` becomes `False` and resets all key flags.

## Key Bindings

| Key | Action |
| :--- | :--- |
| `W` | Increase throttle offset |
| `S` | Decrease throttle offset |
| `A` | Yaw left |
| `D` | Yaw right |
