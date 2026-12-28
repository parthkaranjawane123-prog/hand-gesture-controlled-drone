# `state.py`

Defines the thread-safe shared state dictionary used to exchange data between the three concurrent threads:

1. **Main Vision & HUD Thread** (`main.py`) — writes hand positions, stabilized gestures, and calibration centers; reads armed state, RC telemetry, alerts, and loop rate.
2. **Keyboard Listener Thread** (`keyboard_control.py`) — writes `W`/`A`/`S`/`D` press states.
3. **Drone Control Thread** (`drone_controller.py`) — reads gestures, hand positions, keyboard state, and calibration; writes armed/landed state, RC channel values, safety alerts, and loop frequency.

## Exports

- `PYNPUT_AVAILABLE` (`bool`): `True` if `pynput` can be imported for `WASD` fallback control.
- `lock` (`threading.Lock`): Mutex guarding all reads and writes to `shared`.
- `shared` (`dict`): Central state store containing gesture, hand coordinate, RC channel, calibration, safety, keyboard, and lifecycle keys.

## Usage Rule

Always acquire `lock` before reading or mutating `shared`:

```python
with lock:
    shared["armed"] = True
```
