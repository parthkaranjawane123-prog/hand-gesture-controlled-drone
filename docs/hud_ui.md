# `hud_ui.py`

Renders the dark glass-panel flight HUD and the pre-flight calibration screen using OpenCV drawing primitives.

## Components

| Function | Purpose |
| :--- | :--- |
| `draw_hand_vector(frame, landmarks, color, label)` | Draws an orientation arrow from wrist (`0`) to middle fingertip (`12`) |
| `draw_top_bar(frame, armed, elapsed_str, cam_fps, control_hz, frame_ms)` | Unified status bar with title, timer, `ARMED`/`DISARMED` pill, and perf metrics |
| `draw_alert_banner(frame, kind, **kw)` | Single prioritized alert banner (`level` > `panic` > `hover`) with panic progress bar |
| `draw_left_panel(...)` | Left-hand panel: vertical throttle gauge, horizontal yaw gauge, gesture & `WASD` state |
| `draw_right_panel(...)` | Right-hand panel: circular pitch/roll joystick, RC readouts, active gesture |
| `draw_footer_legend(frame)` | Compact bottom legend of all flight gestures |
| `draw_setup_screen(...)` | Pre-flight calibration boxes and hold-progress bar |

## Internal Drawing Primitives

- `_text` — anti-aliased OpenCV text helper
- `_rounded_rect` — filled or stroked rounded rectangles
- `_blend_panel` — translucent glass panel overlay via `cv2.addWeighted`
- `_corner_brackets` — corner tick accents on HUD panels
- `_glow_dot` — soft neon halo indicator dot
