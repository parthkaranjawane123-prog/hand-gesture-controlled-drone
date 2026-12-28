# `flight_logger.py`

Records timestamped flight lifecycle events to a dedicated log file per session and echoes each line to stdout.

## Class: `FlightLogger(path=None)`

By default, writes to `flight_log_YYYYMMDD_HHMMSS.txt` in the working directory.

| Method | Description |
| :--- | :--- |
| `log_arm()` | Increments session count, starts arm timer, logs `ARMED` |
| `log_arm_blocked(roll, pitch)` | Logs tilt angles when arming is blocked |
| `log_takeoff_blocked(reason)` | Logs blocked takeoff reason (`NOT ARMED` or `ALREADY AIRBORNE`) |
| `log_takeoff()` | Starts flight timer and logs `TAKEOFF` |
| `log_land()` | Captures landing timestamp and logs `LANDED` |
| `log_disarm()` | Logs `DISARMED` along with total flight and armed durations |
| `log_panic_reset()` | Logs `PANIC RESET` and resets session timers |
| `close()` | Writes the session end banner |
