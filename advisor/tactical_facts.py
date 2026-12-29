"""Tổng hợp Structured Tactical Facts từ YOLO + ByteTrack + GPS và vẽ Set-of-Mark cho VLM.

Phân vai rõ ràng:
  - YOLO + Tracker + GPS cung cấp dữ liệu định lượng chính xác (số lượng từng class,
    khoảng cách gần nhất, hướng, tốc độ áp sát, đồng đội GPS, dân thường).
  - VLM chỉ đọc bối cảnh địa hình vĩ mô (đường phố, ngã tư, nhà cửa, vật che đỡ) dựa
    trên ảnh đã đánh dấu Set-of-Mark (E1, ARMOR, CIV, ALLY).
"""
from collections import Counter

import cv2

HOSTILE_CLASSES = {"soldier", "military_vehicle"}
VEHICLE_CLASSES = {"car", "truck", "motorcycle", "military_vehicle"}


def _cls_of(item):
    return str(item.get("target") or item.get("class") or "unknown").lower()


def _side_of(item):
    if "side" in item and item["side"]:
        return str(item["side"]).lower()
    cls = _cls_of(item)
    if cls == "person":
        return "civilian"
    if cls in ("ally", "friend"):
        return "friendly"
    return "enemy"


def summarize_tactical_facts(meta):
    """Chuyển list dict `tactical` (từ tactical_targets.py) -> structured facts xác thực."""
    meta = meta or []
    counts = Counter()
    enemies = []
    friendlies = []
    civilians = []

    for item in meta:
        cls = _cls_of(item)
        side = _side_of(item)
        counts[cls] += 1
        dist = item.get("distance_m")
        entry = {
            "class": cls,
            "side": side,
            "track_id": item.get("track_id"),
            "distance_m": float(dist) if dist is not None else None,
            "bearing": item.get("bearing", ""),
            "approach_mps": float(item["approach_mps"]) if item.get("approach_mps") is not None else None,
            "geo": bool(item.get("geo", False)),
        }
        if side == "friendly":
            friendlies.append(entry)
        elif cls == "person" or side == "civilian":
            civilians.append(entry)
        else:
            enemies.append(entry)

    # Mục tiêu địch gần nhất (ưu tiên lớp nguy hiểm soldier / military_vehicle)
    danger_enemies = [e for e in enemies if e["class"] in HOSTILE_CLASSES]
    pool = danger_enemies or enemies
    closest = min(pool, key=lambda e: e["distance_m"] if e["distance_m"] is not None else 1e9) if pool else None

    motion = "unknown"
    if closest and closest["approach_mps"] is not None:
        if closest["approach_mps"] >= 0.6:
            motion = f"approaching ({closest['approach_mps']:+.1f} m/s)"
        elif closest["approach_mps"] <= -0.6:
            motion = f"receding ({closest['approach_mps']:+.1f} m/s)"
        else:
            motion = "static"

    # Kiểm tra đồng đội GPS trong bán kính 50m (hoặc gần mục tiêu)
    friendly_near_50m = any(
        (f["distance_m"] is None or f["distance_m"] < 50.0) for f in friendlies
    )

    actors = sorted({e["class"] for e in enemies}
                    | ({"person"} if civilians else set())
                    | ({"ally"} if friendlies else set()))

    return {
        "total_detections": len(meta),
        "counts": dict(counts),
        "actors": actors,
        "has_hostile": len(danger_enemies) > 0,
        "has_military_vehicle": counts.get("military_vehicle", 0) > 0,
        "has_civilian": len(civilians) > 0,
        "has_friendly_gps": len(friendlies) > 0,
        "has_friendly_near_50m": friendly_near_50m,
        "closest_enemy": closest,
        "closest_motion": motion,
    }


def format_facts_prompt(facts):
    """Định dạng ngắn gọn Tactical Facts để đưa thẳng vào prompt VLM/LLM."""
    if not facts or facts.get("total_detections", 0) == 0:
        return "No YOLO/GPS targets detected."
    parts = [f"counts={facts['counts']}"]
    c = facts.get("closest_enemy")
    if c:
        d_str = f"{c['distance_m']:.0f}m" if c["distance_m"] is not None else "?m"
        b_str = f" {c['bearing']}" if c.get("bearing") else ""
        parts.append(f"closest_threat={c['class']} at {d_str}{b_str} ({facts.get('closest_motion', 'unknown')})")
    if facts.get("has_military_vehicle"):
        parts.append("ARMORED_VEHICLE_PRESENT=true")
    if facts.get("has_civilian"):
        parts.append("CIVILIANS_PRESENT=true")
    if facts.get("has_friendly_near_50m"):
        parts.append("FRIENDLY_GPS_WITHIN_50M=true")
    return "; ".join(parts)


def annotate_set_of_mark(frame, meta):
    """Vẽ nhãn Set-of-Mark nhẹ lên bản COPY của frame cho VLM (không sửa frame HUD gốc)."""
    if frame is None or not meta:
        return frame
    canvas = frame.copy()
    e_idx = a_idx = c_idx = v_idx = 0
    for item in meta:
        box = item.get("box")
        if not box or len(box) != 4:
            continue
        x1, y1, x2, y2 = (int(v) for v in box)
        cls = _cls_of(item)
        side = _side_of(item)
        dist = item.get("distance_m")
        d_tag = f" {int(round(dist))}m" if dist is not None else ""
        if side == "friendly":
            a_idx += 1
            tag, color = f"ALLY{a_idx}{d_tag}", (255, 180, 0)
        elif cls == "person":
            c_idx += 1
            tag, color = f"CIV{c_idx}{d_tag}", (200, 200, 200)
        elif cls == "military_vehicle":
            v_idx += 1
            tag, color = f"ARMOR{v_idx}{d_tag}", (0, 80, 255)
        elif cls == "soldier":
            e_idx += 1
            tag, color = f"E{e_idx}{d_tag}", (0, 0, 255)
        else:
            v_idx += 1
            tag, color = f"VEH{v_idx}{d_tag}", (0, 220, 255)
        cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 2)
        cv2.putText(canvas, tag, (x1, max(16, y1 - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2, cv2.LINE_AA)
    return canvas
