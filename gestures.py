"""Hand gesture classification, identity assignment, stabilization, and RC stick mapping."""

import math
from collections import Counter, deque

from config import (
    FINGER_EXTEND_RATIO,
    FINGER_TIP_MCP,
    INVERT_HANDEDNESS,
    JOYSTICK_RANGE,
    PINCH_THRESHOLD,
    PITCH_TRIM,
    RC_MAX,
    RC_MID,
    RC_MIN,
    RC_SMOOTHING,
    RIGHT_STICK_DEADZONE,
    RIGHT_STICK_EXPO,
    RIGHT_STICK_RADIUS,
    ROLL_TRIM,
    STABILITY_THRESHOLD,
    STABILITY_WINDOW,
    THROTTLE_HEIGHT_MAX,
    THROTTLE_HEIGHT_MIN,
    THROTTLE_ZONE_BOTTOM,
    THROTTLE_ZONE_TOP,
    YAW_DEAD_1D,
    YAW_DEFLECTION,
    ZONE_HALF_WIDTH,
)


# ──────────────────────────────────────────────
# Geometry helpers
# ──────────────────────────────────────────────
def _dist(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)


def point_in_zone(x, y, zone):
    """Return True if normalized point (x, y) lies inside (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = zone
    return x0 <= x <= x1 and y0 <= y <= y1


# ──────────────────────────────────────────────
# Height-based throttle helpers
# ──────────────────────────────────────────────
def height_to_throttle_target(ly):
    """Map normalized vertical hand position (ly) to throttle RC value."""
    if ly <= THROTTLE_ZONE_TOP:
        ratio = 1.0
    elif ly >= THROTTLE_ZONE_BOTTOM:
        ratio = 0.0
    else:
        ratio = 1.0 - (ly - THROTTLE_ZONE_TOP) / (THROTTLE_ZONE_BOTTOM - THROTTLE_ZONE_TOP)
    return int(THROTTLE_HEIGHT_MIN + ratio * (THROTTLE_HEIGHT_MAX - THROTTLE_HEIGHT_MIN))


def height_ratio(ly):
    """Return normalized throttle ratio in [0.0, 1.0] for HUD display."""
    if ly <= THROTTLE_ZONE_TOP:
        return 1.0
    if ly >= THROTTLE_ZONE_BOTTOM:
        return 0.0
    return 1.0 - (ly - THROTTLE_ZONE_TOP) / (THROTTLE_ZONE_BOTTOM - THROTTLE_ZONE_TOP)


# ──────────────────────────────────────────────
# Gesture detection
# ──────────────────────────────────────────────
def is_extended(landmarks, tip, mcp):
    """Return True if the finger defined by (tip, mcp) is extended."""
    wrist = landmarks[0]
    d_tip_mcp = _dist(landmarks[tip], landmarks[mcp])
    d_mcp_wrist = _dist(landmarks[mcp], wrist)
    if d_mcp_wrist < 1e-6:
        return False
    return d_tip_mcp > d_mcp_wrist * FINGER_EXTEND_RATIO


def is_thumb_up(landmarks):
    thumb_up = landmarks[4].y < landmarks[3].y < landmarks[2].y
    fingers_curled = not any(is_extended(landmarks, tip, mcp) for tip, mcp in FINGER_TIP_MCP)
    return thumb_up and fingers_curled


def is_thumb_down(landmarks):
    thumb_down = landmarks[4].y > landmarks[3].y > landmarks[2].y
    fingers_curled = not any(is_extended(landmarks, tip, mcp) for tip, mcp in FINGER_TIP_MCP)
    return thumb_down and fingers_curled


def is_two_fingers_up(landmarks):
    index_ext = is_extended(landmarks, 8, 5)
    middle_ext = is_extended(landmarks, 12, 9)
    ring_ext = is_extended(landmarks, 16, 13)
    pinky_ext = is_extended(landmarks, 20, 17)
    return index_ext and middle_ext and not ring_ext and not pinky_ext


def is_open_palm(landmarks):
    return all(is_extended(landmarks, tip, mcp) for tip, mcp in FINGER_TIP_MCP)


def is_pinching(landmarks):
    thumb = landmarks[4]
    index = landmarks[8]
    return math.hypot(thumb.x - index.x, thumb.y - index.y) < PINCH_THRESHOLD


def classify_gesture_right(landmarks):
    """Classify RIGHT hand gesture (includes PINCH for hover hold)."""
    if is_pinching(landmarks):
        return "PINCH"
    if is_thumb_up(landmarks):
        return "THUMBS_UP"
    if is_thumb_down(landmarks):
        return "THUMBS_DOWN"
    if is_two_fingers_up(landmarks):
        return "TWO_FINGERS_UP"
    if is_open_palm(landmarks):
        return "OPEN_PALM"
    return "NONE"


def classify_gesture_left(landmarks):
    """Classify LEFT hand gesture (PINCH intentionally excluded)."""
    if is_thumb_up(landmarks):
        return "THUMBS_UP"
    if is_thumb_down(landmarks):
        return "THUMBS_DOWN"
    if is_two_fingers_up(landmarks):
        return "TWO_FINGERS_UP"
    if is_open_palm(landmarks):
        return "OPEN_PALM"
    return "NONE"


def get_hand_center(landmarks):
    """Compute the average palm center (x, y) in normalized image coordinates."""
    palm = [0, 5, 9, 13, 17]
    cx = sum(landmarks[i].x for i in palm) / len(palm)
    cy = sum(landmarks[i].y for i in palm) / len(palm)
    return cx, cy


def assign_hands(result, prev_left_center, prev_right_center):
    """Identify Left and Right hands via MediaPipe handedness with proximity tie-breaking.

    Both hands can move freely across the entire frame (including crossing over)
    without swapping roles.
    """
    detections = []
    for lm, handedness in zip(result.hand_landmarks, result.handedness):
        if not handedness:
            continue
        label = handedness[0].category_name  # "Left" or "Right"
        if INVERT_HANDEDNESS:
            label = "Right" if label == "Left" else "Left"
        center = get_hand_center(lm)
        detections.append((lm, center, label))

    left_candidates = [d for d in detections if d[2] == "Left"]
    right_candidates = [d for d in detections if d[2] == "Right"]

    def pick_best(candidates, prev_center):
        if not candidates:
            return None
        if len(candidates) == 1 or prev_center is None:
            return candidates[0]
        return min(
            candidates,
            key=lambda d: math.hypot(d[1][0] - prev_center[0], d[1][1] - prev_center[1]),
        )

    left_lm = right_lm = None
    left_center = right_center = None

    best_left = pick_best(left_candidates, prev_left_center)
    if best_left:
        left_lm, left_center, _ = best_left

    best_right = pick_best(right_candidates, prev_right_center)
    if best_right:
        right_lm, right_center, _ = best_right

    new_prev_left = left_center if left_center is not None else prev_left_center
    new_prev_right = right_center if right_center is not None else prev_right_center
    return left_lm, right_lm, new_prev_left, new_prev_right


# ──────────────────────────────────────────────
# RC stick mapping & smoothing
# ──────────────────────────────────────────────
def hand_to_rc_circular(x, y, x_center, y_center=0.5):
    """Map right-hand displacement from neutral center to (pitch, roll) RC values."""
    dx = (x - x_center) / RIGHT_STICK_RADIUS
    dy = (y_center - y) / RIGHT_STICK_RADIUS
    dist = math.hypot(dx, dy)
    if dist < RIGHT_STICK_DEADZONE:
        return RC_MID + PITCH_TRIM, RC_MID + ROLL_TRIM
    lin = max(0.0, min(1.0, (dist - RIGHT_STICK_DEADZONE) / (1.0 - RIGHT_STICK_DEADZONE)))
    curved = lin ** RIGHT_STICK_EXPO
    magnitude = curved * JOYSTICK_RANGE
    rc_roll = max(RC_MIN, min(RC_MAX, RC_MID + ROLL_TRIM + int(magnitude * (dx / dist))))
    rc_pitch = max(RC_MIN, min(RC_MAX, RC_MID + PITCH_TRIM + int(magnitude * (dy / dist))))
    return rc_pitch, rc_roll


def hand_to_yaw(x, x_center):
    """Map left-hand horizontal offset from neutral center to yaw RC value."""
    dx = (x - x_center) / ZONE_HALF_WIDTH * 0.5
    if abs(dx) < YAW_DEAD_1D:
        return RC_MID
    sign = 1 if dx > 0 else -1
    scale = (abs(dx) - YAW_DEAD_1D) / (0.5 - YAW_DEAD_1D)
    return max(RC_MIN, min(RC_MAX, int(RC_MID + sign * scale * YAW_DEFLECTION)))


def smooth(current, target):
    """Exponentially smooth an RC channel value toward its target."""
    diff = target - current
    if abs(diff) < 1:
        return target
    return current + diff * RC_SMOOTHING


# ──────────────────────────────────────────────
# Temporal gesture stabilizer
# ──────────────────────────────────────────────
class GestureStabilizer:
    """Sliding-window majority-vote filter to suppress single-frame gesture flicker."""

    def __init__(self, window=STABILITY_WINDOW, threshold=STABILITY_THRESHOLD):
        self.history = deque(maxlen=window)
        self.threshold = threshold
        self.stable = "NONE"

    def update(self, raw):
        self.history.append(raw)
        if len(self.history) < 3:
            return self.stable
        counts = Counter(self.history)
        best, freq = counts.most_common(1)[0]
        if freq >= self.threshold:
            self.stable = best
        return self.stable

    @property
    def confidence(self):
        if not self.history:
            return 0.0
        counts = Counter(self.history)
        _, freq = counts.most_common(1)[0]
        return freq / len(self.history)
