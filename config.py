"""Central configuration and tuning constants for the Hand Gesture Controlled Drone."""

# ──────────────────────────────────────────────
# Pre-flight hand placement setup
# ──────────────────────────────────────────────
SETUP_LEFT_ZONE = (0.05, 0.30, 0.35, 0.75)    # (x0, y0, x1, y1), normalized 0-1
SETUP_RIGHT_ZONE = (0.65, 0.30, 0.95, 0.75)
SETUP_HOLD_DURATION = 1.0                      # seconds both hands must sit steady

# ──────────────────────────────────────────────
# Gesture stabilization & RC ranges
# ──────────────────────────────────────────────
STABILITY_WINDOW = 8
STABILITY_THRESHOLD = 6
DEAD_ZONE = 0.15

RC_MIN = 1200
RC_MAX = 1800
RC_MID = 1500
JOYSTICK_RANGE = 200
RC_SMOOTHING = 0.45

THROTTLE_HOVER = 1500    # baseline throttle when armed, no hand, still landed
THROTTLE_FLIGHT = 1600   # baseline throttle when armed, no hand, airborne

# ── Height-based throttle (continuous / analog) ──
THROTTLE_HEIGHT_MIN = 1300
THROTTLE_HEIGHT_MAX = 1700
THROTTLE_ZONE_TOP = 0.15       # normalized y (0=top of frame) for max throttle
THROTTLE_ZONE_BOTTOM = 0.85    # normalized y (1=bottom of frame) for min throttle
THROTTLE_RAMP_RATE = 80        # RC units per second
THROTTLE_IIR = 0.30

# ──────────────────────────────────────────────
# Hand landmark geometry & thresholds
# ──────────────────────────────────────────────
FINGER_TIP_MCP = [(8, 5), (12, 9), (16, 13), (20, 17)]
FINGER_TIPS = [8, 12, 16, 20]
FINGER_PIPS = [6, 10, 14, 18]

FINGER_EXTEND_RATIO = 0.75
PINCH_THRESHOLD = 0.05

# ──────────────────────────────────────────────
# Control loop & safety limits
# ──────────────────────────────────────────────
CONTROL_LOOP_DT = 0.02
GESTURE_COOLDOWN = 1.5

LEVEL_THRESHOLD_DEG = 10
LEVEL_CHECK_RETRIES = 3
ARM_BLOCK_COOLDOWN = 1.0
PANIC_RESET_HOLD_SEC = 3.0
TAKEOFF_GRACE_SEC = 1.0

# ──────────────────────────────────────────────
# Keyboard fallback & yaw / stick tuning
# ──────────────────────────────────────────────
THROTTLE_OFFSET_RATE_PER_SEC = 400
MAX_THROTTLE_OFFSET = 300
YAW_DEFLECTION = 150
YAW_DEAD_1D = 0.12

# Fallback neutral centers (used until pre-flight setup completes)
LEFT_ZONE_CENTER_X = 0.25
RIGHT_ZONE_CENTER_X = 0.75
RIGHT_ZONE_CENTER_Y_DEFAULT = 0.5
ZONE_HALF_WIDTH = 0.25

PITCH_TRIM = 0
ROLL_TRIM = 0

# Right-stick (pitch/roll) sensitivity
RIGHT_STICK_RADIUS = 0.30     # normalized hand travel for full deflection
RIGHT_STICK_DEADZONE = 0.12   # fraction of radius treated as centered
RIGHT_STICK_EXPO = 1.6        # >1.0 = gentle near center, full range at edge

# ──────────────────────────────────────────────
# Hand identity & MediaPipe confidence
# ──────────────────────────────────────────────
INVERT_HANDEDNESS = True

MIN_HAND_DETECTION_CONFIDENCE = 0.55
MIN_HAND_PRESENCE_CONFIDENCE = 0.55
MIN_TRACKING_CONFIDENCE = 0.4

# ──────────────────────────────────────────────
# Camera settings
# ──────────────────────────────────────────────
CAMERA_INDEX = 0
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
CAMERA_USE_MJPG = True

# ──────────────────────────────────────────────
# UI palette & layout (OpenCV BGR colors)
# ──────────────────────────────────────────────
WINDOW_TITLE = "Drone Control UI"
WINDOW_WIDTH = 1600
WINDOW_HEIGHT = 900

BG_PANEL = (26, 14, 8)
BORDER_SUBTLE = (110, 60, 40)
TXT_PRIMARY = (245, 245, 245)
TXT_SECONDARY = (170, 165, 150)
TXT_MUTED = (100, 90, 80)
ACCENT_CYAN = (255, 225, 40)
ACCENT_GREEN = (90, 255, 140)
ACCENT_AMBER = (0, 195, 255)
ACCENT_RED = (60, 40, 255)
ACCENT_BLUE = (255, 140, 60)
ACCENT_MAGENTA = (255, 60, 220)

TOP_BAR_H = 42
PANEL_W = 250
PANEL_H = 250
PANEL_MARGIN = 16

GESTURE_COLORS = {
    "THUMBS_UP": ACCENT_GREEN,
    "THUMBS_DOWN": ACCENT_RED,
    "TWO_FINGERS_UP": ACCENT_BLUE,
    "PINCH": ACCENT_MAGENTA,
    "OPEN_PALM": ACCENT_CYAN,
    "NONE": TXT_MUTED,
}

CMD_GESTURES = ("THUMBS_UP", "THUMBS_DOWN", "TWO_FINGERS_UP", "PINCH")
CMD_GESTURE_SET = set(CMD_GESTURES)
