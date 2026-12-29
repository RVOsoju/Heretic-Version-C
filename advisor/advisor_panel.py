"""HUD tab 'CỐ VẤN CQB' — vẽ đề xuất tiếng Việt có dấu (PIL) góc phải, dưới minimap."""
import os
import textwrap

import cv2
import numpy as np

from heretic.tactical_hud_renderer import RED, YELLOW, put_text

ACTION_VI = {
    "hold": "GIỮ VỊ TRÍ",
    "advance": "TIẾN LÊN",
    "fire": "SẴN SÀNG BẮN",
}

TERRAIN_VI = {
    "urban_street": "Đường phố",
    "intersection": "Ngã tư",
    "alley": "Hẻm nhỏ",
    "building_exterior": "Ngoại vi nhà",
    "open_field": "Bãi trống",
    "indoor_corridor": "Hành lang",
    "unknown": "Chưa rõ địa hình",
}

_FONT_CANDIDATES = (
    "C:/Windows/Fonts/segoeui.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/tahoma.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)
_FONT_BOLD_CANDIDATES = (
    "C:/Windows/Fonts/segoeuib.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/tahomabd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
)
_FONTS = None


def _load_fonts():
    global _FONTS
    if _FONTS is not None:
        return _FONTS
    try:
        from PIL import ImageFont
        reg_path = next((p for p in _FONT_CANDIDATES if os.path.isfile(p)), None)
        bold_path = next((p for p in _FONT_BOLD_CANDIDATES if os.path.isfile(p)), reg_path)
        if reg_path:
            _FONTS = (
                ImageFont.truetype(bold_path, 15),
                ImageFont.truetype(reg_path, 14),
                ImageFont.truetype(reg_path, 12),
            )
            return _FONTS
    except Exception:
        pass
    _FONTS = False
    return _FONTS


def draw_advisor_panel(frame, plan):
    """Vẽ hộp CỐ VẤN CQB (tiếng Việt đầy đủ dấu qua Pillow, fallback OpenCV nếu thiếu font)."""
    if not plan:
        return frame

    valid = bool(plan.get("_valid", True))
    act_key = str(plan.get("action", "hold")).lower()
    act_vi = ACTION_VI.get(act_key, act_key.upper())
    dist = plan.get("dist_m", "?")
    dist_str = f"{dist}m" if dist not in (None, 999, "?") else "—"
    terr_vi = TERRAIN_VI.get(str(plan.get("_terrain", "unknown")).lower(), "")
    cover_vi = "Có che đỡ" if plan.get("cover") else "Không che đỡ"
    cites = ", ".join(str(c) for c in (plan.get("citations") or [])[:3])
    rules_fail = plan.get("_rules") or []

    plan_lines = textwrap.wrap(str(plan.get("plan", "")).strip(), width=46)[:3] or ["—"]

    panel_w = 430
    line_h = 20
    extra_lines = len(plan_lines) + (1 if cites else 0) + len(rules_fail)
    panel_h = 66 + extra_lines * line_h
    x0 = max(12, frame.shape[1] - panel_w - 12)
    y0 = 224
    x1 = min(frame.shape[1] - 12, x0 + panel_w)
    y1 = min(frame.shape[0] - 60, y0 + panel_h)
    if y1 <= y0 + 40:
        return frame

    # Nền tối bán trong suốt + viền trạng thái
    roi = frame[y0:y1, x0:x1]
    overlay = np.full_like(roi, (18, 22, 18))
    cv2.addWeighted(overlay, 0.78, roi, 0.22, 0, roi)
    border_bgr = (0, 210, 120) if valid else RED
    cv2.rectangle(frame, (x0, y0), (x1, y1), border_bgr, 1)

    fonts = _load_fonts()
    if fonts:
        from PIL import Image, ImageDraw
        f_bold, f_reg, f_small = fonts
        pil_img = Image.fromarray(cv2.cvtColor(frame[y0:y1, x0:x1], cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil_img)
        hdr = f"CỐ VẤN CQB [{'HỢP LỆ' if valid else 'BỊ CHẶN - RULE FAIL'}]"
        hdr_rgb = (255, 235, 0) if valid else (255, 80, 80)
        draw.text((10, 8), hdr, font=f_bold, fill=hdr_rgb)

        meta_line = f"{act_vi}  |  {dist_str}  |  {cover_vi}"
        if terr_vi:
            meta_line += f"  |  {terr_vi}"
        draw.text((10, 30), meta_line, font=f_bold, fill=(100, 240, 255))

        yy = 54
        for ln in plan_lines:
            draw.text((10, yy), ln, font=f_reg, fill=(240, 245, 240))
            yy += line_h
        if cites:
            draw.text((10, yy + 2), f"Nguồn: {cites}", font=f_small, fill=(150, 215, 160))
            yy += line_h
        for rf in rules_fail:
            draw.text((10, yy + 2), f"Chặn: {rf}", font=f_small, fill=(255, 95, 95))
            yy += line_h

        frame[y0:y1, x0:x1] = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
        return frame

    # Fallback ASCII khi thiếu Pillow/font TrueType
    put_text(frame, f"CQB ADVISOR [{'VALID' if valid else 'RULE FAIL'}]",
             (x0 + 10, y0 + 22), YELLOW if valid else RED, 0.55, 2)
    put_text(frame, f"{act_key.upper()} {dist_str}", (x0 + 10, y0 + 44), (0, 255, 255), 0.5, 1)
    yy = y0 + 66
    for ln in plan_lines:
        ascii_ln = ln.encode("ascii", "ignore").decode("ascii")
        put_text(frame, ascii_ln, (x0 + 10, yy), (255, 255, 255), 0.45, 1)
        yy += 18
    for rf in rules_fail:
        put_text(frame, rf.encode("ascii", "ignore").decode("ascii"), (x0 + 10, yy), RED, 0.45, 1)
        yy += 18
    return frame
