"""HUD tab 'CỐ VẤN CQB' — vẽ đề xuất 3 dòng cấu trúc tiếng Việt có dấu (PIL) dưới minimap."""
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
    "trench_field": "Chiến hào",
    "wooded_line": "Rặng cây",
    "road_railway": "Đường / Đường ray",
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
_FONTS_CACHE = {}


def _load_fonts(hi_res=False):
    key = "hi" if hi_res else "std"
    if key in _FONTS_CACHE:
        return _FONTS_CACHE[key]
    try:
        from PIL import ImageFont
        reg_path = next((p for p in _FONT_CANDIDATES if os.path.isfile(p)), None)
        bold_path = next((p for p in _FONT_BOLD_CANDIDATES if os.path.isfile(p)), reg_path)
        if reg_path:
            sizes = (20, 17, 15) if hi_res else (16, 14, 13)
            _FONTS_CACHE[key] = (
                ImageFont.truetype(bold_path, sizes[0]),
                ImageFont.truetype(reg_path, sizes[1]),
                ImageFont.truetype(reg_path, sizes[2]),
            )
            return _FONTS_CACHE[key]
    except Exception:
        pass
    _FONTS_CACHE[key] = False
    return False


def _strip_redundant_prefix(text):
    for p in ("Tình huống:", "Hành động:", "Lưu ý:", "Cảnh báo:", "Cảnh báo :"):
        if text.lower().startswith(p.lower()):
            return text[len(p):].strip()
    return text


def _wrap_by_pixels(text, font, max_px, max_lines=2):
    """Wrap văn bản theo đúng bề rộng pixel thực của font TrueType (không thừa khoảng trống)."""
    words = text.split()
    if not words:
        return []
    lines, cur = [], words[0]
    for w in words[1:]:
        cand = cur + " " + w
        if font.getlength(cand) <= max_px:
            cur = cand
        else:
            lines.append(cur)
            cur = w
            if len(lines) >= max_lines:
                break
    else:
        lines.append(cur)
    return lines[:max_lines]


def _build_structured_lines(plan, font=None, max_px=380):
    """Tạo danh sách (text, rgb_color) cho 3 mục Tình huống / Hành động / Lưu ý."""
    sit = _strip_redundant_prefix(str(plan.get("situation_vi", "") or "").strip())
    tac = _strip_redundant_prefix(str(plan.get("tactic_vi") or plan.get("action_vi") or "").strip())
    cau = _strip_redundant_prefix(str(plan.get("caution_vi", "") or "").strip())

    def _wrap(s, max_lines=2):
        if font is not None:
            return _wrap_by_pixels(s, font, max_px, max_lines=max_lines)
        return textwrap.wrap(s, width=52)[:max_lines]

    rows = []
    if sit or tac or cau:
        sections = [
            ("Tình huống: ", sit, (215, 225, 215)),
            ("Hành động: ", tac, (255, 255, 255)),
            ("Lưu ý: ", cau, (255, 220, 120)),
        ]
        for prefix, body, color in sections:
            if not body:
                continue
            for ln in _wrap(prefix + body, max_lines=2):
                rows.append((ln, color))
    else:
        for ln in (_wrap(str(plan.get("plan", "")).strip(), max_lines=3) or ["—"]):
            rows.append((ln, (240, 245, 240)))
    return rows


def draw_advisor_panel(frame, plan):
    """Vẽ hộp CỐ VẤN CQB sát góc phải dưới (wrap đúng pixel font, ôm sát chữ, không hiện nguồn)."""
    if not plan:
        return frame

    valid = bool(plan.get("_valid", True))
    act_key = str(plan.get("action", "hold")).lower()
    act_vi = ACTION_VI.get(act_key, act_key.upper())
    dist = plan.get("dist_m", "?")
    dist_str = f"{dist}m" if dist not in (None, 999, "?") else "—"
    terr_vi = TERRAIN_VI.get(str(plan.get("_terrain", "unknown")).lower(), "")
    cover_vi = "Có che đỡ" if plan.get("cover") else "Không che đỡ"
    rules_fail = plan.get("_rules") or []

    hdr = f"CỐ VẤN CQB [{'HỢP LỆ' if valid else 'BỊ CHẶN - RULE FAIL'}]"
    meta_line = f"{act_vi}  |  {dist_str}  |  {cover_vi}" + (f"  |  {terr_vi}" if terr_vi else "")

    hi_res = frame.shape[1] >= 1600
    fonts = _load_fonts(hi_res=hi_res)
    max_panel_w = min(640 if hi_res else 450, max(320, frame.shape[1] // 2 - 24))
    pad_x = 16 if hi_res else 12
    max_text_px = max_panel_w - pad_x * 2

    if fonts:
        f_bold, f_reg, f_small = fonts
        body_rows = _build_structured_lines(plan, font=f_reg, max_px=max_text_px)
        widths = [f_bold.getlength(hdr), f_bold.getlength(meta_line)]
        widths.extend(f_reg.getlength(ln) for ln, _ in body_rows)
        widths.extend(f_small.getlength(f"Chặn: {rf}") for rf in rules_fail)
        panel_w = min(max_panel_w, int(max(widths)) + pad_x * 2 + 6)
    else:
        body_rows = _build_structured_lines(plan, font=None)
        panel_w = max_panel_w

    line_h = 24 if hi_res else 20
    extra_lines = len(body_rows) + len(rules_fail)
    panel_h = (74 if hi_res else 62) + extra_lines * line_h
    margin = 16 if hi_res else 12
    x1 = frame.shape[1] - margin
    y1 = frame.shape[0] - margin
    x0 = max(margin, x1 - panel_w)
    y0 = max(230, y1 - panel_h)
    if y1 <= y0 + 40:
        return frame

    roi = frame[y0:y1, x0:x1]
    overlay = np.full_like(roi, (14, 18, 14))
    cv2.addWeighted(overlay, 0.88, roi, 0.12, 0, roi)
    border_bgr = (0, 225, 130) if valid else RED
    cv2.rectangle(frame, (x0, y0), (x1, y1), border_bgr, 2)

    if fonts:
        from PIL import Image, ImageDraw
        pil_img = Image.fromarray(cv2.cvtColor(frame[y0:y1, x0:x1], cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil_img)
        hdr_rgb = (255, 240, 60) if valid else (255, 85, 85)
        draw.text((pad_x, 9 if hi_res else 7), hdr, font=f_bold, fill=hdr_rgb)
        draw.text((pad_x, 36 if hi_res else 29), meta_line, font=f_bold, fill=(110, 245, 255))

        yy = 66 if hi_res else 52
        for ln, color in body_rows:
            draw.text((pad_x, yy), ln, font=f_reg, fill=color)
            yy += line_h
        for rf in rules_fail:
            draw.text((pad_x, yy + 2), f"Chặn: {rf}", font=f_small, fill=(255, 95, 95))
            yy += line_h

        frame[y0:y1, x0:x1] = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
        return frame

    # Fallback ASCII khi thiếu Pillow/font TrueType
    put_text(frame, f"CQB ADVISOR [{'VALID' if valid else 'RULE FAIL'}]",
             (x0 + 10, y0 + 20), YELLOW if valid else RED, 0.52, 2)
    put_text(frame, f"{act_key.upper()} {dist_str}", (x0 + 10, y0 + 40), (0, 255, 255), 0.48, 1)
    yy = y0 + 60
    for ln, _ in body_rows:
        put_text(frame, ln.encode("ascii", "ignore").decode("ascii"), (x0 + 10, yy), (255, 255, 255), 0.44, 1)
        yy += 17
    for rf in rules_fail:
        put_text(frame, rf.encode("ascii", "ignore").decode("ascii"), (x0 + 10, yy), RED, 0.44, 1)
        yy += 17
    return frame
