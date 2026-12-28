"""Main entrypoint for the Hand Gesture Controlled Drone application."""

import threading
import time
import cv2
import mediapipe as mp

from camera import CameraStream, resolve_hand_model_path
from config import (
    CAMERA_HEIGHT,
    CAMERA_INDEX,
    CAMERA_USE_MJPG,
    CAMERA_WIDTH,
    CMD_GESTURES,
    MIN_HAND_DETECTION_CONFIDENCE,
    MIN_HAND_PRESENCE_CONFIDENCE,
    MIN_TRACKING_CONFIDENCE,
    SETUP_HOLD_DURATION,
    SETUP_LEFT_ZONE,
    SETUP_RIGHT_ZONE,
    WINDOW_HEIGHT,
    WINDOW_TITLE,
    WINDOW_WIDTH,
)
from drone_controller import drone_thread
from gestures import (
    GestureStabilizer,
    assign_hands,
    classify_gesture_left,
    classify_gesture_right,
    get_hand_center,
    point_in_zone,
)
from hud_ui import (
    draw_alert_banner,
    draw_footer_legend,
    draw_hand_vector,
    draw_left_panel,
    draw_right_panel,
    draw_setup_screen,
    draw_top_bar,
)
from keyboard_control import keyboard_thread
from state import lock, shared


def main():
    """Initialize MediaPipe, launch worker threads, and run the vision + HUD loop."""
    model = resolve_hand_model_path()
    print(f"[Model] Loading hand landmark model from: {model}")
    options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=model),
        running_mode=mp.tasks.vision.RunningMode.VIDEO,
        num_hands=2,
        min_hand_detection_confidence=MIN_HAND_DETECTION_CONFIDENCE,
        min_hand_presence_confidence=MIN_HAND_PRESENCE_CONFIDENCE,
        min_tracking_confidence=MIN_TRACKING_CONFIDENCE,
    )
    landmarker = mp.tasks.vision.HandLandmarker.create_from_options(options)
    stabilizer_left = GestureStabilizer()
    stabilizer_right = GestureStabilizer()
    stabilizer_cmd = GestureStabilizer()

    prev_left_center = None
    prev_right_center = None

    # Pre-flight setup state (vision thread)
    setup_hold_start = None
    setup_l_samples = []
    setup_r_samples = []

    threading.Thread(target=drone_thread, daemon=True).start()
    threading.Thread(target=keyboard_thread, daemon=True).start()

    cap = CameraStream(
        src=CAMERA_INDEX,
        width=CAMERA_WIDTH,
        height=CAMERA_HEIGHT,
        use_mjpg=CAMERA_USE_MJPG,
    )

    cv2.namedWindow(WINDOW_TITLE, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(WINDOW_TITLE, WINDOW_WIDTH, WINDOW_HEIGHT)

    start = time.time()
    fps_timer = time.time()
    fps_count = 0
    cam_fps = 0.0

    try:
        while True:
            frame_start = time.time()
            ret, frame = cap.read()
            if not ret or frame is None:
                continue

            frame = cv2.flip(frame, 1)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            ts = int((time.time() - start) * 1000)
            result = landmarker.detect_for_video(mp_image, ts)

            left_lm, right_lm, prev_left_center, prev_right_center = assign_hands(
                result, prev_left_center, prev_right_center
            )

            g_left = g_right = "NONE"
            lx = ly = rx = ry = 0.5
            l_present = r_present = False

            if left_lm:
                g_left = classify_gesture_left(left_lm)
                lx, ly = get_hand_center(left_lm)
                l_present = True

            if right_lm:
                g_right = classify_gesture_right(right_lm)
                rx, ry = get_hand_center(right_lm)
                r_present = True

            # ── Pre-flight setup gate ──
            with lock:
                setup_done = shared["setup_complete"]

            if not setup_done:
                l_in = l_present and point_in_zone(lx, ly, SETUP_LEFT_ZONE)
                r_in = r_present and point_in_zone(rx, ry, SETUP_RIGHT_ZONE)

                if l_in and r_in:
                    if setup_hold_start is None:
                        setup_hold_start = time.time()
                        setup_l_samples = []
                        setup_r_samples = []
                    setup_l_samples.append((lx, ly))
                    setup_r_samples.append((rx, ry))
                    elapsed = time.time() - setup_hold_start
                    progress = min(1.0, elapsed / SETUP_HOLD_DURATION)

                    if elapsed >= SETUP_HOLD_DURATION:
                        l_cx = sum(s[0] for s in setup_l_samples) / len(setup_l_samples)
                        r_cx = sum(s[0] for s in setup_r_samples) / len(setup_r_samples)
                        r_cy = sum(s[1] for s in setup_r_samples) / len(setup_r_samples)
                        with lock:
                            shared["lhand_center_x"] = l_cx
                            shared["lhand_calibrated"] = True
                            shared["rhand_center_x"] = r_cx
                            shared["rhand_center_y"] = r_cy
                            shared["rhand_calibrated"] = True
                            shared["setup_complete"] = True
                else:
                    setup_hold_start = None
                    progress = 0.0

                with lock:
                    shared["setup_left_ok"] = l_in
                    shared["setup_right_ok"] = r_in
                    shared["setup_progress"] = progress

                draw_setup_screen(
                    frame, l_in, r_in, progress, l_present, r_present, lx, ly, rx, ry
                )
                cv2.imshow(WINDOW_TITLE, frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
                continue

            # ── Stabilize gestures and publish to shared state ──
            stable_left = stabilizer_left.update(g_left)
            stable_right = stabilizer_right.update(g_right)

            raw_cmd = stable_right if stable_right in CMD_GESTURES else "NONE"
            stable_cmd = stabilizer_cmd.update(raw_cmd)

            with lock:
                shared["gesture"] = stable_cmd
                shared["gesture_left"] = stable_left
                shared["gesture_right"] = stable_right
                shared["lx"] = lx
                shared["ly"] = ly
                shared["rx"] = rx
                shared["ry"] = ry
                shared["left_present"] = l_present
                shared["right_present"] = r_present
                armed = shared["armed"]
                rc_pitch = shared["rc_pitch"]
                rc_roll = shared["rc_roll"]
                rc_thr = shared["rc_throttle"]
                rc_yaw = shared["rc_yaw"]
                control_hz = shared["loop_hz"]
                arm_blocked = shared["arm_blocked"]
                roll_deg = shared["roll_deg"]
                pitch_deg = shared["pitch_deg"]
                keys_now = dict(shared["keys"])
                keyboard_active = shared["keyboard_active"]
                panic_progress = shared["panic_progress"]
                r_center_x = shared["rhand_center_x"]
                r_center_y = shared["rhand_center_y"]
                l_center_x = shared["lhand_center_x"]

            draw_hand_vector(frame, left_lm, (0, 255, 255), "L")
            draw_hand_vector(frame, right_lm, (255, 150, 0), "R")

            fps_count += 1
            now = time.time()
            if now - fps_timer >= 1.0:
                cam_fps = fps_count / (now - fps_timer)
                fps_count = 0
                fps_timer = now
            frame_ms = (time.time() - frame_start) * 1000
            elapsed = time.time() - start
            mm, ss = divmod(int(elapsed), 60)
            elapsed_str = f"{mm:02d}:{ss:02d}"

            draw_top_bar(frame, armed, elapsed_str, cam_fps, control_hz, frame_ms)

            # Priority: level-block > panic-reset > hover-hold
            if arm_blocked:
                draw_alert_banner(frame, "level", roll_deg=roll_deg, pitch_deg=pitch_deg)
            elif panic_progress > 0:
                draw_alert_banner(frame, "panic", progress=panic_progress)
            elif stable_cmd == "PINCH":
                draw_alert_banner(frame, "hover")

            draw_left_panel(
                frame,
                lx,
                ly,
                l_present,
                armed,
                stable_left,
                l_center_x,
                rc_thr,
                rc_yaw,
                keys_now,
                keyboard_active,
            )
            draw_right_panel(
                frame,
                rx,
                ry,
                r_present,
                armed,
                stable_right,
                r_center_x,
                r_center_y,
                rc_pitch,
                rc_roll,
            )
            draw_footer_legend(frame)

            cv2.imshow(WINDOW_TITLE, frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()
        with lock:
            shared["running"] = False


if __name__ == "__main__":
    main()
