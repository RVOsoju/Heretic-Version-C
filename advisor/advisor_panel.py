"""HUD tab 'CQB ADVISOR' — vẽ plan hiện tại (góc phải, dưới minimap)."""
import cv2

from heretic.tactical_hud_renderer import put_text, YELLOW


def draw_advisor_panel(frame, plan):
    if not plan:
        return frame
    x, y = frame.shape[1] - 420, 230
    cv2.rectangle(frame, (x - 10, y - 24), (x + 410, y + 130), (0, 0, 0), -1)
    put_text(frame, f"CQB ADVISOR [{'VALID' if plan.get('_valid') else 'RULE FAIL'}]",
             (x, y), YELLOW, 0.55, 2)
    put_text(frame, plan.get("action", "?").upper() + f" {plan.get('dist_m', '?')}m",
             (x, y + 24), (0, 255, 255), 0.5, 1)
    put_text(frame, plan.get("plan", "")[:60], (x, y + 48), (255, 255, 255), 0.45, 1)
    for r in plan.get("_rules", []):
        put_text(frame, r, (x, y + 72), (0, 0, 255), 0.45, 1)
    return frame
