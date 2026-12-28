"""Thread-safe shared state between vision, keyboard, and drone control threads."""

import threading

try:
    from pynput import keyboard as _pkb  # noqa: F401
    PYNPUT_AVAILABLE = True
except ImportError:
    PYNPUT_AVAILABLE = False

lock = threading.Lock()

shared = {
    "gesture": "NONE",
    "lx": 0.5,
    "ly": 0.5,
    "gesture_left": "NONE",
    "left_present": False,
    "left_clench": 0.0,
    "rx": 0.5,
    "ry": 0.5,
    "gesture_right": "NONE",
    "right_present": False,
    "armed": False,
    "landed": True,
    "running": True,
    "throttle_target": 1500,
    "rc_pitch": 1500,
    "rc_roll": 1500,
    "rc_throttle": 1500,
    "rc_yaw": 1500,
    "drone_connected": False,
    "loop_hz": 0.0,
    "level_ok": True,
    "roll_deg": 0.0,
    "pitch_deg": 0.0,
    "arm_blocked": False,
    "takeoff_blocked": False,
    "takeoff_block_reason": "",
    "keys": {"w": False, "a": False, "s": False, "d": False},
    "keyboard_active": PYNPUT_AVAILABLE,
    "panic_progress": 0.0,
    "rhand_calibrating": False,
    "rhand_calibrated": False,
    "rhand_center_x": 0.75,
    "rhand_center_y": 0.5,
    "lhand_calibrating": False,
    "lhand_calibrated": False,
    "lhand_center_x": 0.25,
    # Pre-flight setup state
    "setup_complete": False,
    "setup_left_ok": False,
    "setup_right_ok": False,
    "setup_progress": 0.0,
}
