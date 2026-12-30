"""
Heretic Version C - Phase 4: Tactical HUD renderer

Hac thuac ham ve OpenCV (frame numpy in -> frame numpy ra), khong phu thuoc
mau hinh/manifest: muon di sang LCD 7-inch chi can doi dia chi xuat hien
thanh phan render_hud() nay.

Thanh phan HUD:
  - Khung bounding box kieu quan su (goc chu L): do = dich, xanh = linh minh
  - Minimap 2D goc phai tren: tam = linh minh (xanh duong), dich = cham do,
    dong doi GPS = cham xanh. KHONG ve cham UAV — DJI Fly da hien vi tri Mini 2,
    ma radar nay la operator-centered nen cham UAV chi chiem dien tich vo ich
  - Thanh canh bao SLM chop nhay o day man hinh
"""

import math
import os

import cv2
import numpy as np

from heretic.tactical_radar_blips import STATE_FADING, blips_from_legacy

_ALERT_FONTS = {}
_ALERT_FONT_PATHS = (
    "C:/Windows/Fonts/segoeuib.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
)
_BEARING_ASCII = {"Đông": "DONG", "Tây": "TAY", "Bắc": "BAC", "Nam": "NAM"}


def _get_alert_font(size=18):
    if size in _ALERT_FONTS:
        return _ALERT_FONTS[size]
    try:
        from PIL import ImageFont
        p = next((fp for fp in _ALERT_FONT_PATHS if os.path.isfile(fp)), None)
        if p:
            _ALERT_FONTS[size] = ImageFont.truetype(p, size)
            return _ALERT_FONTS[size]
    except Exception:
        pass
    _ALERT_FONTS[size] = False
    return False

# Mau sac BGR
RED = (0, 0, 255)        # dich
BLUE = (255, 180, 0)     # lich minh / dong doi
# Nguoi dan thuong (lop `person`): van ve box de nguoi lau thay co mat, nhung khong do —
# box do ma khong canh bao khong blip = nguoi dung hieu he thong bi loi.
CIVILIAN = (190, 190, 190)
YELLOW = (0, 255, 255)   # chu canh bao
DARK = (25, 20, 20)
# Blip afterglow: chi vien hong, luon dim hon cham live de nhin la phan biet duoc
# "con nhin thay" voi "vo hinh roi". Dim ~nua cuong do, khong trung voi mau ring.
RED_DIM = (0, 0, 120)
BLUE_DIM = (120, 85, 0)
# Badge che do link goc trai tren (degradation): FULL = video song; POS-ONLY = mat
# video con telemetry; LOCAL = mat het link. Mau trung voi ng nghia canh bao hien tai.
MODE_COLORS = {"FULL": (0, 200, 0), "POS-ONLY": (0, 200, 255), "LOCAL": (0, 0, 230)}

MINIMAP_SIZE = 200
WARN_RANGE_M = 100.0     # khoang cach toc do cua minimap: 100m = ra canh map


def put_text(frame, text, org, color, scale=0.55, thick=1, shadow=True):
    """putText co bong dem de doc duoc tren nen tuoi (cam)."""
    if shadow:
        cv2.putText(frame, text, (org[0] + 1, org[1] + 1),
                    cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), thick + 1, cv2.LINE_AA)
    cv2.putText(frame, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, color, thick, cv2.LINE_AA)


def draw_military_bbox(frame, x1, y1, x2, y2, color, label):
    """Khung kiểu quân sự: 8 góc chữ L + nhãn nền tối sắc nét."""
    L = max(12, int(0.22 * min(x2 - x1, y2 - y1)))
    t = 2
    pts = [(x1, y1, 1, 1), (x2, y1, -1, 1), (x1, y2, 1, -1), (x2, y2, -1, -1)]
    for cx, cy, sx, sy in pts:
        cv2.line(frame, (cx, cy), (cx + sx * L, cy), color, t, cv2.LINE_AA)
        cv2.line(frame, (cx, cy), (cx, cy + sy * L), color, t, cv2.LINE_AA)
    scale = 0.62 if frame.shape[1] >= 1600 else 0.52
    thick = 2
    (tw, th), bl = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, scale, thick)
    lx = max(2, min(frame.shape[1] - tw - 8, x1))
    ly = max(th + 6, y1 - 8)
    cv2.rectangle(frame, (lx - 3, ly - th - 3), (lx + tw + 4, ly + bl + 1), (15, 18, 15), -1)
    cv2.putText(frame, label, (lx, ly), cv2.FONT_HERSHEY_SIMPLEX, scale, color, thick, cv2.LINE_AA)


def draw_soldier_marker(frame, cx, cy):
    """Lich minh (tam khung hinh): dau ngoac xanh duong + nhan."""
    cv2.drawMarker(frame, (cx, cy), BLUE, cv2.MARKER_CROSS, 22, 3, cv2.LINE_AA)
    put_text(frame, "SOLDIER", (cx + 14, cy + 5), BLUE, 0.5, 1)


def _rot_xy(dx, dy, phi):
    """Xoay vec (dx, dy) goc phi (rad, duoc chieu) — de minimap xoay theo heading."""
    c, s = math.cos(phi), math.sin(phi)
    return dx * c - dy * s, dx * s + dy * c


def draw_minimap(frame, blips, heading_deg=None):
    """Minimap goc phai tren: ban do vi tri don gian.
    Tam = lich (xanh duong), dich = cham do, dong doi = cham xanh.
    Ring khoang cach 25/50/100m, 100m = mep map.
    blips: list (dx_m, dy_m, side, state) — dx = Dong, dy = Bac quanh lich;
    state = "live" (cham dan + vien) hay "fading" (chi vien mau dim, afterglow).
    Renderer khong tu giu trang thai giua cac khung — muon EMA/afterglow thi goi
    BlipStore.update() truoc roi moi day ket qua cua items() vao day.
    heading_deg: heading lich theo goc that (0=Dong, 90=Bac); None = North-up,
    co gia tri = len map la huong lich + mui ten N chi phuong Bac."""
    s = MINIMAP_SIZE
    ox, oy = frame.shape[1] - s - 12, 12
    cx, cy = ox + s // 2, oy + s // 2
    px_per_m = (s / 2 - 12) / WARN_RANGE_M
    phi = math.radians(90.0 - heading_deg) if heading_deg is not None else 0.0

    cv2.rectangle(frame, (ox, oy), (ox + s, oy + s), DARK, -1)
    cv2.rectangle(frame, (ox, oy), (ox + s, oy + s), (0, 120, 0), 1)

    # Ring khoang cach 25/50/100m
    for ring_m in (25, 50, 100):
        rr = int(ring_m * px_per_m)
        cv2.circle(frame, (cx, cy), rr, (0, 90, 0), 1, cv2.LINE_AA)
        put_text(frame, str(ring_m), (cx + 3, cy - rr + 9), (0, 130, 0), 0.35, 1)

    # Don vi (do = dich, xanh = dong doi): clamp BAN KINH truoc khi xoay, roi moi
    # clamp pixel trong map. Clamp ban kinh khong phai tung truc, va clamp truoc khi
    # xoay: don vi vuot 100m nam dung tren vong 100m. Chi clamp pixel thi no bi day
    # ra goc vuong cua map — noi ma khong bao rang "it nhat 100m, dung huong do".
    for dx, dy, side, state in blips:
        r = math.hypot(dx, dy)
        if r > WARN_RANGE_M:
            dx, dy = dx * WARN_RANGE_M / r, dy * WARN_RANGE_M / r
        if phi:
            dx, dy = _rot_xy(dx, dy, phi)
        ex = int(cx + dx * px_per_m)
        ey = int(cy - dy * px_per_m)
        ex = max(ox + 4, min(ox + s - 4, ex))
        ey = max(oy + 4, min(oy + s - 4, ey))
        fading = state == STATE_FADING
        if side == "friendly":
            color, rad = (BLUE_DIM, 6) if fading else (BLUE, 5)
        else:
            color, rad = (RED_DIM, 6) if fading else (RED, 5)
        if fading:
            cv2.circle(frame, (ex, ey), rad, color, 1, cv2.LINE_AA)   # chi vien
        else:
            cv2.circle(frame, (ex, ey), rad, color, -1, cv2.LINE_AA)  # cham dan
            cv2.circle(frame, (ex, ey), 8, color, 1, cv2.LINE_AA)     # ring R8

    # Mũi tên N (vang): chi phuong Bac sau khi xoay theo heading
    if heading_deg is not None:
        a_n = math.pi / 2 + phi
        r0, r1 = 16, s // 2 - 18
        p0 = (int(cx + math.cos(a_n) * r0), int(cy - math.sin(a_n) * r0))
        p1 = (int(cx + math.cos(a_n) * r1), int(cy - math.sin(a_n) * r1))
        cv2.line(frame, p0, p1, (0, 220, 255), 2, cv2.LINE_AA)
        for da in (0.45, -0.45):
            q = (int(cx + math.cos(a_n + da) * (r1 - 9)),
                 int(cy - math.sin(a_n + da) * (r1 - 9)))
            cv2.line(frame, p1, q, (0, 220, 255), 2, cv2.LINE_AA)
        pn = (p1[0] + int(math.cos(a_n) * 9) - 4, p1[1] - int(math.sin(a_n) * 9) + 4)
        put_text(frame, "N", pn, (0, 220, 255), 0.5, 1)

    # LICH MINH (xanh duong): tam
    cv2.circle(frame, (cx, cy), 6, BLUE, -1, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), 10, BLUE, 1, cv2.LINE_AA)


def draw_alert_bar(frame, text, blink_on):
    """Hộp cảnh báo sắc nét sát góc trái dưới: chuyển đỏ đậm rõ khi có địch, xanh gọn khi an toàn."""
    h, w = frame.shape[:2]
    has_alert = text is not None
    hi_res = w >= 1600
    margin = 16 if hi_res else 12
    bar_h = (48 if has_alert else 40) if hi_res else (40 if has_alert else 34)
    font_sz = 20 if hi_res else 16

    if has_alert:
        # Khung chuyển đỏ rõ ràng, chữ luôn nét sáng (chỉ đổi nhẹ độ sáng viền để dễ chú ý)
        bg = (22, 22, 185) if blink_on else (18, 18, 145)
        border = (0, 235, 255) if blink_on else (0, 150, 220)
        fg_rgb, fg_bgr = (255, 245, 90), YELLOW
        body = text[:82]
    else:
        bg, border, fg_rgb, fg_bgr = (14, 52, 18), (0, 195, 75), (120, 250, 140), (0, 220, 0)
        body = "AN TOÀN - KHÔNG CẢNH BÁO"

    font = _get_alert_font(font_sz)
    max_w = max(260, w // 2 - margin * 2)
    if font:
        from PIL import Image, ImageDraw
        bbox = font.getbbox(body)
        tw = (bbox[2] - bbox[0]) if body else 180
        box_w = min(max_w, tw + 28)
    else:
        ascii_body = body.encode("ascii", "ignore").decode("ascii") or "AN TOAN"
        (tw, _), _ = cv2.getTextSize(ascii_body, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
        box_w = min(max_w, tw + 28)

    x0, y1 = margin, h - margin
    x1, y0 = min(w - margin, x0 + box_w), max(margin, y1 - bar_h)
    roi = frame[y0:y1, x0:x1]
    overlay = np.full_like(roi, bg)
    cv2.addWeighted(overlay, 0.88, roi, 0.12, 0, roi)
    cv2.rectangle(frame, (x0, y0), (x1, y1), border, 2, cv2.LINE_AA)

    if body:
        if font:
            pil_img = Image.fromarray(cv2.cvtColor(frame[y0:y1, x0:x1], cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(pil_img)
            ty = max(4, (bar_h - (bbox[3] - bbox[1])) // 2 - 2)
            draw.text((14, ty), body, font=font, fill=fg_rgb)
            frame[y0:y1, x0:x1] = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
        else:
            put_text(frame, ascii_body, (x0 + 14, y0 + bar_h // 2 + 6), fg_bgr, 0.6, 2)


def render_hud(frame, tactical_data, alert_text, now, gps_units=(),
               flash=False, heading_deg=None, blips=None, dangerous_targets=None,
               mode_text=None, fov_in_view=None, follow_guidance=None):
    """Gop toan bo HUD len khung hinh. tactical_data: list {target, distance_m,
    bearing}. alert_text: cau SLM hoac None. now: thoi diem (s) cho nhap chop.
    gps_units: don doi theo GPS thuc.
    flash: canh bao im leng — overlay do toan man hinh, khong am thanh,
    ~100ms (3 khung @30fps). heading_deg: heading lich (goc that) — minimap xoay
    theo huong + mũi tên N; None = North-up. blips: list (dx, dy, side, state) lay
    tu BlipStore.items(); None = duong goi cu, tu suy ra khong EMA khong afterglow.
    dangerous_targets: tap class de doi, cung nguon voi vong loc radar + gater. Truyen
    vao de khong viet "DICH" cho class khong alert; khong tu import (keo `requests`).
    mode_text: nhan che do link "FULL"/"POS-ONLY"/"LOCAL" ve goc trai tren; None =
    khong ve badge (duong goi cu / sim giu nguyen ket qua xuat hien nay)."""
    h, w = frame.shape[:2]

    draw_soldier_marker(frame, w // 2, h // 2)

    for t in tactical_data:
        x1, y1, x2, y2 = t["box"]
        side = t.get("side", "enemy")
        if side == "friendly":
            name, color = "DONG DOI", BLUE
        elif dangerous_targets is not None and t.get("target") not in dangerous_targets:
            name, color = "DAN THUONG", CIVILIAN
        else:
            name, color = "DICH", RED
        bearing_txt = _BEARING_ASCII.get(t.get("bearing", ""), str(t.get("bearing", "")).upper())
        label = f"{name} {t['distance_m']}m {bearing_txt}" + (f" [{t.get('distance_source', 'pred').upper()}]" if t.get('distance_source') else "")
        draw_military_bbox(frame, x1, y1, x2, y2, color, label)

    if blips is None:
        blips = blips_from_legacy(tactical_data, gps_units)
    draw_minimap(frame, blips, heading_deg=heading_deg)

    if mode_text is not None:  # badge che do link — goc trai tren (minimap nam goc phai)
        put_text(frame, f"[{mode_text}]", (12, 26),
              MODE_COLORS.get(mode_text, (180, 180, 180)), 0.6, 2)

    if fov_in_view is not None:  # badge FOV — tren cung giua (geometry do HUD tinh)
        from tactical_hud_badges import draw_fov_badge
        draw_fov_badge(frame, fov_in_view)

    if follow_guidance is not None:  # follow variant B — goc trai duoi
        from tactical_hud_badges import draw_follow_guidance
        draw_follow_guidance(frame, *follow_guidance)

    blink_on = int(now * 2) % 2 == 0  # nhap 2Hz: 0.25s bat - 0.25s tat
    draw_alert_bar(frame, alert_text, blink_on)
    if flash:
        overlay = np.full_like(frame, (0, 0, 255))
        frame = cv2.addWeighted(frame, 0.55, overlay, 0.45, 0)
    return frame
