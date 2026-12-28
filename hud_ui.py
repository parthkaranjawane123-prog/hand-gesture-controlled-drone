"""OpenCV flight-HUD renderer and pre-flight setup overlay."""

import math
import cv2

from config import (
    ACCENT_AMBER,
    ACCENT_CYAN,
    ACCENT_GREEN,
    ACCENT_MAGENTA,
    ACCENT_RED,
    BG_PANEL,
    BORDER_SUBTLE,
    GESTURE_COLORS,
    LEVEL_THRESHOLD_DEG,
    PANEL_H,
    PANEL_MARGIN,
    PANEL_W,
    RIGHT_STICK_DEADZONE,
    RIGHT_STICK_RADIUS,
    SETUP_LEFT_ZONE,
    SETUP_RIGHT_ZONE,
    TOP_BAR_H,
    TXT_MUTED,
    TXT_PRIMARY,
    TXT_SECONDARY,
    YAW_DEAD_1D,
    ZONE_HALF_WIDTH,
)
from gestures import height_ratio

FONT = cv2.FONT_HERSHEY_SIMPLEX
FONT_HEAD = cv2.FONT_HERSHEY_DUPLEX


# ──────────────────────────────────────────────
# Low-level drawing primitives
# ──────────────────────────────────────────────
def _text(img, txt, org, scale=0.5, color=TXT_PRIMARY, thickness=1, font=FONT):
    cv2.putText(img, txt, org, font, scale, color, thickness, cv2.LINE_AA)


def _rounded_rect(img, pt1, pt2, color, thickness, radius):
    x1, y1 = pt1
    x2, y2 = pt2
    radius = max(0, min(radius, abs(x2 - x1) // 2, abs(y2 - y1) // 2))
    if radius <= 0:
        cv2.rectangle(img, pt1, pt2, color, thickness)
        return
    if thickness < 0:
        cv2.rectangle(img, (x1 + radius, y1), (x2 - radius, y2), color, -1)
        cv2.rectangle(img, (x1, y1 + radius), (x2, y2 - radius), color, -1)
        for cx, cy, a0 in [
            (x1 + radius, y1 + radius, 180),
            (x2 - radius, y1 + radius, 270),
            (x1 + radius, y2 - radius, 90),
            (x2 - radius, y2 - radius, 0),
        ]:
            cv2.ellipse(img, (cx, cy), (radius, radius), a0, 0, 90, color, -1)
    else:
        cv2.line(img, (x1 + radius, y1), (x2 - radius, y1), color, thickness)
        cv2.line(img, (x1 + radius, y2), (x2 - radius, y2), color, thickness)
        cv2.line(img, (x1, y1 + radius), (x1, y2 - radius), color, thickness)
        cv2.line(img, (x2, y1 + radius), (x2, y2 - radius), color, thickness)
        for cx, cy, a0 in [
            (x1 + radius, y1 + radius, 180),
            (x2 - radius, y1 + radius, 270),
            (x1 + radius, y2 - radius, 90),
            (x2 - radius, y2 - radius, 0),
        ]:
            cv2.ellipse(img, (cx, cy), (radius, radius), a0, 0, 90, color, thickness)


def _blend_panel(frame, x0, y0, x1, y1, color=BG_PANEL, alpha=0.62, radius=14):
    h, w, _ = frame.shape
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(w, x1), min(h, y1)
    if x1 <= x0 or y1 <= y0:
        return
    roi = frame[y0:y1, x0:x1]
    overlay = roi.copy()
    _rounded_rect(overlay, (0, 0), (x1 - x0 - 1, y1 - y0 - 1), color, -1, radius)
    cv2.addWeighted(overlay, alpha, roi, 1 - alpha, 0, dst=roi)


def _corner_brackets(frame, x0, y0, x1, y1, color, length=16, thickness=2):
    for cx, cy, dx, dy in [
        (x0, y0, 1, 1),
        (x1, y0, -1, 1),
        (x0, y1, 1, -1),
        (x1, y1, -1, -1),
    ]:
        cv2.line(frame, (cx, cy), (cx + dx * length, cy), color, thickness, cv2.LINE_AA)
        cv2.line(frame, (cx, cy), (cx, cy + dy * length), color, thickness, cv2.LINE_AA)


def _glow_dot(frame, cx, cy, color, r_core=5, r_glow=11):
    h, w, _ = frame.shape
    x0, y0 = max(0, cx - r_glow), max(0, cy - r_glow)
    x1, y1 = min(w, cx + r_glow), min(h, cy + r_glow)
    if x1 <= x0 or y1 <= y0:
        return
    roi = frame[y0:y1, x0:x1]
    overlay = roi.copy()
    cv2.circle(overlay, (cx - x0, cy - y0), r_glow, color, -1, cv2.LINE_AA)
    cv2.addWeighted(overlay, 0.35, roi, 0.65, 0, dst=roi)
    cv2.circle(frame, (cx, cy), r_core, color, -1, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), r_core, (255, 255, 255), 1, cv2.LINE_AA)


# ──────────────────────────────────────────────
# HUD components
# ──────────────────────────────────────────────
def draw_hand_vector(frame, landmarks, color, label):
    """Draw an arrow vector from the wrist landmark to the middle fingertip."""
    if landmarks is None:
        return
    h, w, _ = frame.shape
    wrist = landmarks[0]
    tip = landmarks[12]
    x0, y0 = int(wrist.x * w), int(wrist.y * h)
    x1, y1 = int(tip.x * w), int(tip.y * h)
    cv2.arrowedLine(frame, (x0, y0), (x1, y1), color, 2, cv2.LINE_AA, tipLength=0.25)
    cv2.circle(frame, (x0, y0), 5, color, -1)
    cv2.circle(frame, (x0, y0), 5, (18, 18, 18), 1)
    _text(frame, label, (x0 + 8, y0 - 8), 0.4, color, 1)


def draw_top_bar(frame, armed, elapsed_str, cam_fps, control_hz, frame_ms):
    """Render the unified top status bar with arm badge and performance telemetry."""
    h, w, _ = frame.shape
    _blend_panel(frame, 0, 0, w, TOP_BAR_H, BG_PANEL, 0.78, radius=0)
    edge_color = ACCENT_GREEN if armed else ACCENT_RED
    cv2.line(frame, (0, TOP_BAR_H), (w, TOP_BAR_H), edge_color, 2)

    _text(frame, ">> GESTURE FLIGHT CONTROL", (16, 27), 0.52, ACCENT_CYAN, 1, FONT_HEAD)
    _text(frame, elapsed_str, (256, 27), 0.4, TXT_MUTED, 1)

    pill_txt = "ARMED" if armed else "DISARMED"
    pcolor = ACCENT_GREEN if armed else ACCENT_RED
    (tw, _), _ = cv2.getTextSize(pill_txt, FONT_HEAD, 0.5, 1)
    cx = w // 2
    px0, py0, px1, py1 = cx - tw // 2 - 18, 8, cx + tw // 2 + 18, TOP_BAR_H - 8
    _rounded_rect(frame, (px0, py0), (px1, py1), pcolor, -1, (py1 - py0) // 2)
    _glow_dot(frame, px0 + 15, (py0 + py1) // 2, (255, 255, 255), r_core=3, r_glow=8)
    _text(frame, pill_txt, (px0 + 27, py1 - 9), 0.5, (12, 12, 12), 1, FONT_HEAD)

    perf_txt = f"{cam_fps:4.1f} FPS   {control_hz:4.1f} Hz   {frame_ms:4.1f} ms"
    (tw2, _), _ = cv2.getTextSize(perf_txt, FONT, 0.45, 1)
    _text(frame, perf_txt, (w - tw2 - 16, 27), 0.45, TXT_SECONDARY, 1)


def draw_alert_banner(frame, kind, **kw):
    """Display a single prioritized alert banner (level > panic > hover)."""
    h, w, _ = frame.shape
    y0 = TOP_BAR_H + 10

    if kind == "level":
        roll_deg = kw["roll_deg"]
        pitch_deg = kw["pitch_deg"]
        text = (
            f"ARM BLOCKED \u2014 SURFACE NOT LEVEL   "
            f"roll {roll_deg:+.1f}\u00b0  pitch {pitch_deg:+.1f}\u00b0  "
            f"(limit \u00b1{LEVEL_THRESHOLD_DEG}\u00b0)"
        )
        color = ACCENT_RED
    elif kind == "panic":
        progress = kw["progress"]
        text = (
            "HOLD THUMBS DOWN TO FORCE RESET..."
            if progress < 1.0
            else "FORCE RESET TRIGGERED"
        )
        color = ACCENT_AMBER if progress < 1.0 else ACCENT_RED
    elif kind == "hover":
        text = "HOVER HOLD ACTIVE"
        color = ACCENT_MAGENTA
    else:
        return

    (tw, _), _ = cv2.getTextSize(text, FONT, 0.5, 1)
    x0 = w // 2 - tw // 2 - 20
    x1 = w // 2 + tw // 2 + 20
    _blend_panel(frame, x0, y0, x1, y0 + 34, BG_PANEL, 0.8, radius=6)
    cv2.rectangle(frame, (x0, y0), (x0 + 4, y0 + 34), color, -1)
    _text(frame, text, (x0 + 16, y0 + 23), 0.5, TXT_PRIMARY, 1)

    if kind == "panic":
        pb_y = y0 + 34 + 6
        pb_w = x1 - x0
        cv2.rectangle(frame, (x0, pb_y), (x1, pb_y + 6), (45, 42, 40), -1)
        fill = int(pb_w * min(1.0, kw["progress"]))
        cv2.rectangle(frame, (x0, pb_y), (x0 + fill, pb_y + 6), color, -1)


def draw_left_panel(
    frame,
    lx,
    ly,
    l_present,
    armed,
    g_left,
    l_center_x,
    rc_throttle,
    rc_yaw,
    keys_now,
    keyboard_active,
):
    """Render left-hand telemetry panel (throttle gauge, yaw gauge, WASD indicator)."""
    h, w, _ = frame.shape
    x0, y0 = PANEL_MARGIN, h - PANEL_H - PANEL_MARGIN
    x1, y1 = x0 + PANEL_W, y0 + PANEL_H

    _blend_panel(frame, x0, y0, x1, y1, BG_PANEL, 0.62, radius=10)
    _rounded_rect(frame, (x0, y0), (x1, y1), BORDER_SUBTLE, 1, 10)
    _corner_brackets(frame, x0, y0, x1, y1, ACCENT_CYAN, length=14, thickness=2)
    _text(frame, "[ LEFT HAND ]", (x0 + 14, y0 + 24), 0.5, ACCENT_CYAN, 1, FONT_HEAD)
    _text(frame, "THROTTLE (HEIGHT) + YAW (X)", (x0 + 14, y0 + 42), 0.34, TXT_SECONDARY, 1)

    cmd_exclude = {"THUMBS_UP", "THUMBS_DOWN", "TWO_FINGERS_UP"}
    active = armed and l_present and g_left not in cmd_exclude

    # Vertical throttle gauge
    bar_x, bar_w = x0 + 32, 22
    bar_y0, bar_y1 = y0 + 58, y1 - 74
    cv2.rectangle(frame, (bar_x, bar_y0), (bar_x + bar_w, bar_y1), (45, 42, 40), -1)
    ratio = height_ratio(ly) if l_present else 0.0
    col = ACCENT_RED if ratio < 0.33 else (ACCENT_AMBER if ratio < 0.66 else ACCENT_GREEN)
    if l_present:
        fill_h = int((bar_y1 - bar_y0) * ratio)
        if fill_h > 0:
            cv2.rectangle(frame, (bar_x, bar_y1 - fill_h), (bar_x + bar_w, bar_y1), col, -1)
    for j in range(1, 4):
        ty = bar_y1 - int((bar_y1 - bar_y0) * j / 4)
        cv2.line(frame, (bar_x, ty), (bar_x + bar_w, ty), (68, 65, 62), 1)
    _rounded_rect(frame, (bar_x, bar_y0), (bar_x + bar_w, bar_y1), BORDER_SUBTLE, 1, 4)
    _text(frame, "THR", (bar_x - 6, bar_y0 - 8), 0.36, TXT_SECONDARY, 1)
    _text(frame, f"{int(ratio * 100)}%", (bar_x - 4, bar_y1 + 18), 0.4, TXT_PRIMARY, 1)
    _text(frame, f"{rc_throttle}", (bar_x - 8, bar_y1 + 34), 0.34, TXT_MUTED, 1)

    # Yaw horizontal gauge
    yaw_cx, yaw_cy, yaw_w = x0 + 148, y0 + 95, 78
    cv2.line(frame, (yaw_cx - yaw_w, yaw_cy), (yaw_cx + yaw_w, yaw_cy), (68, 65, 62), 1)
    dz = int(yaw_w * YAW_DEAD_1D / 0.5)
    cv2.rectangle(frame, (yaw_cx - dz, yaw_cy - 4), (yaw_cx + dz, yaw_cy + 4), (45, 42, 40), -1)
    if active:
        dx_scaled = (lx - l_center_x) / ZONE_HALF_WIDTH * 0.5
        px = int(yaw_cx + max(-1.0, min(1.0, dx_scaled)) * yaw_w)
        in_dz = abs(dx_scaled) < YAW_DEAD_1D
        dotc = TXT_MUTED if in_dz else ACCENT_CYAN
        cv2.line(frame, (yaw_cx, yaw_cy), (px, yaw_cy), dotc, 1, cv2.LINE_AA)
        _glow_dot(frame, px, yaw_cy, dotc, r_core=6, r_glow=13)
    cv2.circle(frame, (yaw_cx, yaw_cy), 3, (200, 200, 200), -1)
    _text(frame, "YAW", (yaw_cx - 18, yaw_cy - 18), 0.36, TXT_SECONDARY, 1)
    _text(frame, f"{rc_yaw}", (yaw_cx - 16, yaw_cy + 30), 0.34, TXT_MUTED, 1)

    # Gesture status
    gcol = TXT_MUTED if (not l_present or g_left == "NONE") else ACCENT_AMBER
    g_disp = g_left if l_present else "--"
    _text(frame, f"Gesture: {g_disp}", (x0 + 14, y1 - 34), 0.4, gcol, 1)

    # Compact keyboard indicator
    if keyboard_active:
        _text(frame, "WASD", (x0 + 14, y1 - 12), 0.34, TXT_SECONDARY, 1)
        for k, dx in zip("WASD", [0, -18, 0, 18]):
            is_on = keys_now.get(k.lower(), False)
            c = ACCENT_GREEN if is_on else (60, 58, 55)
            cv2.circle(frame, (x0 + 66 + dx, y1 - 15), 6, c, -1 if is_on else 1)


def draw_right_panel(
    frame,
    rx,
    ry,
    r_present,
    armed,
    g_right,
    r_center_x,
    r_center_y,
    rc_pitch,
    rc_roll,
):
    """Render right-hand virtual joystick panel (pitch/roll + active gesture)."""
    h, w, _ = frame.shape
    x1e, y0 = w - PANEL_MARGIN, h - PANEL_H - PANEL_MARGIN
    x0e, y1 = x1e - PANEL_W, y0 + PANEL_H

    _blend_panel(frame, x0e, y0, x1e, y1, BG_PANEL, 0.62, radius=10)
    _rounded_rect(frame, (x0e, y0), (x1e, y1), BORDER_SUBTLE, 1, 10)
    _corner_brackets(frame, x0e, y0, x1e, y1, ACCENT_MAGENTA, length=14, thickness=2)
    _text(frame, "[ RIGHT HAND ]", (x0e + 14, y0 + 24), 0.5, ACCENT_MAGENTA, 1, FONT_HEAD)
    _text(frame, "PITCH / ROLL + COMMANDS", (x0e + 14, y0 + 42), 0.34, TXT_SECONDARY, 1)

    cx, cy, r = (x0e + x1e) // 2, y0 + 128, 60
    cv2.circle(frame, (cx, cy), r, (45, 42, 40), -1)
    cv2.circle(frame, (cx, cy), r, BORDER_SUBTLE, 1)
    dz_px = int(r * RIGHT_STICK_DEADZONE)
    cv2.circle(frame, (cx, cy), dz_px, (58, 55, 52), -1)
    cv2.line(frame, (cx - r, cy), (cx + r, cy), (68, 65, 62), 1)
    cv2.line(frame, (cx, cy - r), (cx, cy + r), (68, 65, 62), 1)

    active = armed and r_present and g_right == "OPEN_PALM"
    if r_present:
        dx_scaled = (rx - r_center_x) / RIGHT_STICK_RADIUS
        dy_scaled = (r_center_y - ry) / RIGHT_STICK_RADIUS
        hx = int(cx + max(-1.0, min(1.0, dx_scaled)) * r)
        hy = int(cy - max(-1.0, min(1.0, dy_scaled)) * r)
        dist = math.hypot(dx_scaled, dy_scaled)
        dotc = ACCENT_GREEN if (active and dist >= RIGHT_STICK_DEADZONE) else TXT_MUTED
        cv2.line(frame, (cx, cy), (hx, hy), dotc, 1, cv2.LINE_AA)
        _glow_dot(frame, hx, hy, dotc, r_core=7, r_glow=14)
    cv2.circle(frame, (cx, cy), 3, (200, 200, 200), -1)

    ty = y0 + 208
    _text(frame, f"PITCH {rc_pitch}", (x0e + 16, ty), 0.4, TXT_PRIMARY, 1)
    _text(frame, f"ROLL {rc_roll}", (x0e + 140, ty), 0.4, TXT_PRIMARY, 1)

    g_disp = g_right if r_present else "--"
    gcol = GESTURE_COLORS.get(g_disp, TXT_MUTED)
    _text(frame, f"Gesture: {g_disp}", (x0e + 14, y1 - 14), 0.4, gcol, 1)


def draw_footer_legend(frame):
    """Render the bottom gesture quick-reference legend bar."""
    h, w, _ = frame.shape
    text = (
        "THUMBS UP \u2192 Arm    TWO FINGERS \u2192 Takeoff    OPEN PALM \u2192 Fly    "
        "PINCH \u2192 Hover    THUMBS DOWN \u2192 Land / Disarm"
    )
    (tw, _), _ = cv2.getTextSize(text, FONT, 0.42, 1)
    x0, x1 = w // 2 - tw // 2 - 14, w // 2 + tw // 2 + 14
    y1, y0 = h - 8, h - 32
    _blend_panel(frame, x0, y0, x1, y1, BG_PANEL, 0.55, radius=6)
    _text(frame, text, (x0 + 14, y1 - 8), 0.42, TXT_SECONDARY, 1)


def draw_setup_screen(frame, l_in, r_in, progress, l_present, r_present, lx, ly, rx, ry):
    """Render the pre-flight calibration screen with left/right hand placement boxes."""
    h, w, _ = frame.shape

    def zone_px(zone):
        x0, y0, x1, y1 = zone
        return int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)

    lx0, ly0, lx1, ly1 = zone_px(SETUP_LEFT_ZONE)
    rx0, ry0, rx1, ry1 = zone_px(SETUP_RIGHT_ZONE)

    l_color = ACCENT_GREEN if l_in else (ACCENT_AMBER if l_present else BORDER_SUBTLE)
    r_color = ACCENT_GREEN if r_in else (ACCENT_AMBER if r_present else BORDER_SUBTLE)

    _rounded_rect(frame, (lx0, ly0), (lx1, ly1), l_color, 3, 16)
    _rounded_rect(frame, (rx0, ry0), (rx1, ry1), r_color, 3, 16)
    _text(frame, "LEFT HAND", (lx0, ly0 - 12), 0.55, l_color, 1, FONT_HEAD)
    _text(frame, "RIGHT HAND", (rx0, ry0 - 12), 0.55, r_color, 1, FONT_HEAD)

    if l_present:
        cv2.circle(frame, (int(lx * w), int(ly * h)), 9, (235, 235, 235), -1)
    if r_present:
        cv2.circle(frame, (int(rx * w), int(ry * h)), 9, (235, 235, 235), -1)

    cx = w // 2
    _blend_panel(frame, cx - 260, 16, cx + 260, 58, BG_PANEL, 0.78, radius=10)
    _text(frame, "PRE-FLIGHT SETUP", (cx - 246, 34), 0.5, TXT_PRIMARY, 1, FONT_HEAD)
    _text(
        frame,
        "Place both hands in their boxes and hold still",
        (cx - 246, 50),
        0.38,
        TXT_SECONDARY,
        1,
    )

    bar_w, bar_h = 320, 10
    bx, by = cx - bar_w // 2, 66
    cv2.rectangle(frame, (bx, by), (bx + bar_w, by + bar_h), (45, 42, 40), -1)
    cv2.rectangle(frame, (bx, by), (bx + int(bar_w * progress), by + bar_h), ACCENT_GREEN, -1)
    _rounded_rect(frame, (bx, by), (bx + bar_w, by + bar_h), BORDER_SUBTLE, 1, 4)
