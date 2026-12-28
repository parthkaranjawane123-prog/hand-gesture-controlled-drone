"""Real-time drone flight control loop, safety checks, and gesture state machine."""

import math
import time

from plutocontrol import Pluto as _DroneSDK

from config import (
    ARM_BLOCK_COOLDOWN,
    CMD_GESTURE_SET,
    CONTROL_LOOP_DT,
    GESTURE_COOLDOWN,
    LEFT_ZONE_CENTER_X,
    LEVEL_CHECK_RETRIES,
    LEVEL_THRESHOLD_DEG,
    MAX_THROTTLE_OFFSET,
    PANIC_RESET_HOLD_SEC,
    RC_MAX,
    RC_MID,
    RC_MIN,
    RIGHT_ZONE_CENTER_X,
    RIGHT_ZONE_CENTER_Y_DEFAULT,
    TAKEOFF_GRACE_SEC,
    THROTTLE_FLIGHT,
    THROTTLE_HEIGHT_MAX,
    THROTTLE_HEIGHT_MIN,
    THROTTLE_HOVER,
    THROTTLE_IIR,
    THROTTLE_OFFSET_RATE_PER_SEC,
    THROTTLE_RAMP_RATE,
    YAW_DEFLECTION,
)
from flight_logger import FlightLogger
from gestures import (
    hand_to_rc_circular,
    hand_to_yaw,
    height_to_throttle_target,
    smooth,
)
from state import lock, shared


def check_level_surface(drone, retries=LEVEL_CHECK_RETRIES, threshold=LEVEL_THRESHOLD_DEG):
    """Verify the drone's roll and pitch angles are within the level safety threshold."""
    roll = pitch = 0.0
    for _ in range(retries):
        try:
            roll = drone.get_roll()
            pitch = drone.get_pitch()
        except Exception:
            return False, roll, pitch
        if abs(roll) > threshold or abs(pitch) > threshold:
            return False, roll, pitch
        time.sleep(0.02)
    return True, roll, pitch


def drone_thread():
    """Connect to the drone and run the 50 Hz gesture-to-RC control loop."""
    drone = _DroneSDK()
    drone.connect()
    if not drone.connected:
        print("[Drone] NOT CONNECTED")
        return

    with lock:
        shared["drone_connected"] = True

    logger = FlightLogger()
    print("[Drone] Connected")
    print(f"{'[RC]':<5} {'Gesture':<14} {'Pitch':>6} {'Roll':>6} {'Throttle':>9} {'Yaw':>6} {'Armed':>7}")
    print("-" * 65)

    armed = False
    landed = True
    last_arm = last_takeoff = last_land = last_disarm = 0.0
    last_arm_block = last_takeoff_block = 0.0
    log_timer = 0.0

    pitch = RC_MID
    roll = RC_MID
    throttle = float(RC_MID)
    yaw = RC_MID
    throttle_offset = 0.0
    throttle_smoothed = float(THROTTLE_HEIGHT_MIN)

    thumbs_down_hold_start = None
    thumbs_down_released = True

    # Neutral points are locked once from the pre-flight setup step.
    rhand_center_x = RIGHT_ZONE_CENTER_X
    rhand_center_y = RIGHT_ZONE_CENTER_Y_DEFAULT
    rhand_calibrated = False

    lhand_center_x = LEFT_ZONE_CENTER_X
    lhand_calibrated = False

    loop_timer = time.time()
    loop_count = 0

    try:
        while True:
            with lock:
                if not shared["running"]:
                    break
                g = shared["gesture"]
                lx = shared["lx"]
                ly_left = shared["ly"]
                rx = shared["rx"]
                ry = shared["ry"]
                g_l = shared["gesture_left"]
                g_r = shared["gesture_right"]
                l_ok = shared["left_present"]
                r_ok = shared["right_present"]
                thr = shared["throttle_target"]
                setup_complete = shared["setup_complete"]
                shared_rhand_calibrated = shared["rhand_calibrated"]
                shared_rhand_center_x = shared["rhand_center_x"]
                shared_rhand_center_y = shared["rhand_center_y"]
                shared_lhand_calibrated = shared["lhand_calibrated"]
                shared_lhand_center_x = shared["lhand_center_x"]

            if not rhand_calibrated and shared_rhand_calibrated:
                rhand_center_x = shared_rhand_center_x
                rhand_center_y = shared_rhand_center_y
                rhand_calibrated = True
            if not lhand_calibrated and shared_lhand_calibrated:
                lhand_center_x = shared_lhand_center_x
                lhand_calibrated = True

            now = time.time()
            target_pitch = RC_MID
            target_roll = RC_MID
            target_yaw_rc = RC_MID

            if g != "THUMBS_UP":
                with lock:
                    shared["arm_blocked"] = False
            if g != "THUMBS_DOWN":
                thumbs_down_released = True

            # ── Arm (requires completed pre-flight setup) ──
            if g == "THUMBS_UP" and not armed and setup_complete and now - last_arm > GESTURE_COOLDOWN:
                is_level, roll_deg, pitch_deg = check_level_surface(drone)
                with lock:
                    shared["level_ok"] = is_level
                    shared["roll_deg"] = roll_deg
                    shared["pitch_deg"] = pitch_deg
                if is_level:
                    drone.arm()
                    armed = True
                    landed = True
                    last_arm = now
                    throttle_smoothed = float(THROTTLE_HEIGHT_MIN)
                    throttle = float(THROTTLE_HOVER)
                    with lock:
                        shared["armed"] = True
                        shared["arm_blocked"] = False
                        shared["throttle_target"] = THROTTLE_HOVER
                    logger.log_arm()
                elif now - last_arm_block > ARM_BLOCK_COOLDOWN:
                    last_arm_block = now
                    logger.log_arm_blocked(roll_deg, pitch_deg)
                    with lock:
                        shared["arm_blocked"] = True

            # ── Takeoff ──
            elif g == "TWO_FINGERS_UP" and armed and landed and now - last_takeoff > GESTURE_COOLDOWN:
                drone.take_off()
                landed = False
                last_takeoff = now
                logger.log_takeoff()
                with lock:
                    shared["throttle_target"] = THROTTLE_FLIGHT
                    shared["landed"] = False

            elif (
                g == "TWO_FINGERS_UP"
                and not (armed and landed)
                and now - last_takeoff_block > ARM_BLOCK_COOLDOWN
            ):
                last_takeoff_block = now
                reason = "NOT ARMED" if not armed else "ALREADY AIRBORNE"
                logger.log_takeoff_blocked(reason)
                with lock:
                    shared["takeoff_blocked"] = True
                    shared["takeoff_block_reason"] = reason

            # ── Land (1st thumbs-down) ──
            elif (
                g == "THUMBS_DOWN"
                and armed
                and not landed
                and thumbs_down_released
                and now - last_land > GESTURE_COOLDOWN
            ):
                drone.land()
                landed = True
                last_land = now
                thumbs_down_released = False
                throttle_offset = 0.0
                logger.log_land()
                with lock:
                    shared["throttle_target"] = THROTTLE_HOVER
                    shared["landed"] = True

            # ── Disarm (2nd thumbs-down) ──
            elif (
                g == "THUMBS_DOWN"
                and armed
                and landed
                and thumbs_down_released
                and now - last_disarm > GESTURE_COOLDOWN
            ):
                drone.disarm()
                armed = False
                last_disarm = now
                thumbs_down_released = False
                throttle_offset = 0.0
                logger.log_disarm()
                with lock:
                    shared["armed"] = False

            # ── Hover hold (right PINCH) ──
            elif armed and g == "PINCH":
                target_pitch = pitch
                target_roll = roll
                target_yaw_rc = yaw

            # ── Normal flight ──
            else:
                left_flying = armed and l_ok and g_l not in CMD_GESTURE_SET

                if left_flying:
                    raw_target = height_to_throttle_target(ly_left)
                    throttle_smoothed = (
                        throttle_smoothed * (1 - THROTTLE_IIR) + raw_target * THROTTLE_IIR
                    )
                    max_delta = THROTTLE_RAMP_RATE * CONTROL_LOOP_DT
                    diff = throttle_smoothed - throttle
                    if abs(diff) > max_delta:
                        throttle += math.copysign(max_delta, diff)
                    else:
                        throttle = throttle_smoothed
                    throttle = max(THROTTLE_HEIGHT_MIN, min(THROTTLE_HEIGHT_MAX, throttle))

                    if lhand_calibrated:
                        target_yaw_rc = hand_to_yaw(lx, lhand_center_x)
                else:
                    with lock:
                        keys = dict(shared["keys"])

                    if armed:
                        if keys["w"] and not keys["s"]:
                            throttle_offset = min(
                                MAX_THROTTLE_OFFSET,
                                throttle_offset + THROTTLE_OFFSET_RATE_PER_SEC * CONTROL_LOOP_DT,
                            )
                        elif keys["s"] and not keys["w"]:
                            throttle_offset = max(
                                -MAX_THROTTLE_OFFSET,
                                throttle_offset - THROTTLE_OFFSET_RATE_PER_SEC * CONTROL_LOOP_DT,
                            )
                        else:
                            throttle_offset = 0.0

                        wasd_yaw = RC_MID
                        if keys["a"] and not keys["d"]:
                            wasd_yaw = RC_MID - YAW_DEFLECTION
                        elif keys["d"] and not keys["a"]:
                            wasd_yaw = RC_MID + YAW_DEFLECTION

                        throttle = max(RC_MIN, min(RC_MAX, thr + throttle_offset))
                        throttle_smoothed = throttle
                        if target_yaw_rc == RC_MID:
                            target_yaw_rc = wasd_yaw
                    else:
                        throttle_offset = 0.0

                if armed and r_ok and g_r == "OPEN_PALM" and rhand_calibrated:
                    target_pitch, target_roll = hand_to_rc_circular(
                        rx, ry, rhand_center_x, rhand_center_y
                    )

            # ── Emergency panic reset (hold thumbs-down) ──
            if g == "THUMBS_DOWN":
                if thumbs_down_hold_start is None:
                    thumbs_down_hold_start = now
                elif armed and now - thumbs_down_hold_start > PANIC_RESET_HOLD_SEC:
                    drone.land()
                    drone.disarm()
                    armed = False
                    landed = True
                    throttle_offset = 0.0
                    throttle_smoothed = float(THROTTLE_HEIGHT_MIN)
                    thumbs_down_hold_start = now
                    logger.log_panic_reset()
                    with lock:
                        shared["armed"] = False
                        shared["throttle_target"] = THROTTLE_HOVER
                with lock:
                    shared["panic_progress"] = min(
                        1.0, (now - thumbs_down_hold_start) / PANIC_RESET_HOLD_SEC
                    )
            else:
                thumbs_down_hold_start = None
                with lock:
                    shared["panic_progress"] = 0.0

            pitch = smooth(pitch, target_pitch)
            roll = smooth(roll, target_roll)
            yaw = smooth(yaw, target_yaw_rc)

            if armed and now - last_takeoff > TAKEOFF_GRACE_SEC:
                drone.rcPitch = int(pitch)
                drone.rcRoll = int(roll)
                drone.rcThrottle = int(throttle)
                drone.rcYaw = int(yaw)

            with lock:
                shared["rc_pitch"] = int(pitch)
                shared["rc_roll"] = int(roll)
                shared["rc_throttle"] = int(throttle)
                shared["rc_yaw"] = int(yaw)

            if now - log_timer > 0.5:
                print(
                    f"[RC]  {g:<14} Pitch={int(pitch):4d}  Roll={int(roll):4d}  "
                    f"Throttle={int(throttle):4d}  Yaw={int(yaw):4d}  Armed={armed}"
                )
                log_timer = now

            loop_count += 1
            if now - loop_timer >= 1.0:
                with lock:
                    shared["loop_hz"] = loop_count / (now - loop_timer)
                loop_count = 0
                loop_timer = now

            time.sleep(CONTROL_LOOP_DT)

    finally:
        if armed:
            drone.land()
            drone.disarm()
            logger.log_disarm()
        logger.close()
