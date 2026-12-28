"""Timestamped flight session logger."""

import time


class FlightLogger:
    """Writes flight events and durations to a per-session log file."""

    def __init__(self, path=None):
        self.path = path or f"flight_log_{time.strftime('%Y%m%d_%H%M%S')}.txt"
        self.arm_time = None
        self.takeoff_time = None
        self.land_time = None
        self.session_count = 0
        self._write(f"=== Flight session started {time.strftime('%Y-%m-%d %H:%M:%S')} ===")

    def _write(self, line):
        print(f"[LOG] {line}")
        try:
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except OSError as e:
            print(f"[LOG] Warning: {e}")

    @staticmethod
    def _fmt(seconds):
        m, s = divmod(int(seconds), 60)
        return f"{m}m {s}s"

    def log_arm(self):
        self.arm_time = time.time()
        self.takeoff_time = None
        self.session_count += 1
        self._write(f"[{time.strftime('%H:%M:%S')}] ARMED (session #{self.session_count})")

    def log_arm_blocked(self, roll, pitch):
        self._write(
            f"[{time.strftime('%H:%M:%S')}] ARM BLOCKED (roll={roll:.1f}° pitch={pitch:.1f}°)"
        )

    def log_takeoff_blocked(self, reason):
        self._write(f"[{time.strftime('%H:%M:%S')}] TAKEOFF BLOCKED — {reason}")

    def log_panic_reset(self):
        self._write(f"[{time.strftime('%H:%M:%S')}] PANIC RESET")
        self.arm_time = self.takeoff_time = self.land_time = None

    def log_takeoff(self):
        self.takeoff_time = time.time()
        self._write(f"[{time.strftime('%H:%M:%S')}] TAKEOFF")

    def log_land(self):
        self.land_time = time.time()
        self._write(f"[{time.strftime('%H:%M:%S')}] LANDED")

    def log_disarm(self):
        t = time.time()
        self._write(f"[{time.strftime('%H:%M:%S')}] DISARMED")
        if self.takeoff_time:
            end = self.land_time or t
            self._write(f"    Flight: {self._fmt(end - self.takeoff_time)}")
        if self.arm_time:
            self._write(f"    Armed:  {self._fmt(t - self.arm_time)}")
        self.arm_time = self.takeoff_time = self.land_time = None

    def close(self):
        self._write(f"=== Session ended {time.strftime('%Y-%m-%d %H:%M:%S')} ===\n")
