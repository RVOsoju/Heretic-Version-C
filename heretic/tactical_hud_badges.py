"""
Heretic Version C - Badge FOV + follow guidance cho HUD.

Hai thanh phan text (khong cone ve minimap):
  - Badge FOV: "MUC TIEU TRONG TAM NHINH" / "NGOAI TAM NHINH" / "KHONG XAC DINH"
  - Follow guidance (variant B): huong + khoang cach tu UAV den target cho phi cong
    bay tay, in 1 dong goc trai duoi.

Text HUD phai ASCII khong dau (cv2.putText + FONT_HERSHEY khong ve duoc tieng Viet).
Geometry do renderer/HUD tinh san (point_in_camera_view), module nay chi ve.
"""
import cv2

from heretic.tactical_hud_renderer import put_text, YELLOW

FOV_IN_TEXT = "MUC TIEU TRONG TAM NHINH"
FOV_OUT_TEXT = "MUC TIEU NGOAI TAM NHINH"
FOV_UNKNOWN_TEXT = "MUC TIEU KHONG XAC DINH TAM NHINH"
GREEN = (0, 200, 0)

EIGHT_WAYS = ["BAC", "DONG BAC", "DONG", "DONG NAM", "NAM", "TAY NAM", "TAY", "TAY BAC"]


def bearing_to_8way(compass_deg):
    """Compass (0=Bac, 90=Dong) -> nhan 8 huong ASCII."""
    return EIGHT_WAYS[int(round((compass_deg % 360.0) / 45.0)) % 8]


def follow_line(dist_m, bearing_compass, label=None):
    """Pure: 'FOLLOW: 45m HUONG DONG' (cho test khong can ve)."""
    base = f"FOLLOW: {dist_m:.0f}m HUONG {bearing_to_8way(bearing_compass)}"
    return f"{base} ({label})" if label else base


def draw_fov_badge(frame, in_view):
    """Badge tren cung giua. in_view: True/False/None (khong pose)."""
    w = frame.shape[1]
    if in_view is None:
        text, color = FOV_UNKNOWN_TEXT, (180, 180, 180)
    elif in_view:
        text, color = FOV_IN_TEXT, GREEN
    else:
        text, color = FOV_OUT_TEXT, YELLOW
    (tw, _), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
    put_text(frame, text, ((w - tw) // 2, 26), color, 0.6, 2)
    return frame


def draw_follow_guidance(frame, dist_m, bearing_compass, label=None):
    """1 dong goc trai duoi: 'FOLLOW: 45m HUONG DONG'."""
    put_text(frame, follow_line(dist_m, bearing_compass, label), (12, frame.shape[0] - 16),
             YELLOW, 0.6, 2)
    return frame
