"""Background keyboard listener providing WASD fallback for throttle and yaw."""

import time

from state import PYNPUT_AVAILABLE, lock, shared

if PYNPUT_AVAILABLE:
    from pynput import keyboard as pkb
else:
    print("[Keyboard] pynput not installed — WASD throttle/yaw disabled.")
    print("[Keyboard] Install with: pip install pynput")


def keyboard_thread():
    """Listen globally for W/A/S/D key presses and update shared state."""
    if not PYNPUT_AVAILABLE:
        return

    def _set(key, value):
        try:
            k = key.char.lower()
        except AttributeError:
            return
        if k in ("w", "a", "s", "d"):
            with lock:
                shared["keys"][k] = value

    listener = pkb.Listener(
        on_press=lambda k: _set(k, True),
        on_release=lambda k: _set(k, False),
    )
    listener.start()
    try:
        while True:
            with lock:
                if not shared["running"]:
                    break
            time.sleep(0.1)
    finally:
        listener.stop()
        with lock:
            shared["keys"] = {"w": False, "a": False, "s": False, "d": False}
