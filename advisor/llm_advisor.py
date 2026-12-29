"""LLM advisor — Qwen2.5-3B (tái dùng SLM qua Ollama) đề xuất CQB JSON 3 trường cấu trúc tiếng Việt.

Nhận đồng thời:
  - Ngữ cảnh địa hình vĩ mô từ VLM (scene_desc, terrain, available_cover)
  - Structured Tactical Facts trực tiếp từ YOLO + ByteTrack + GPS (không đi vòng qua VLM)
  - Top-3 chunk doctrine sạch từ Hybrid RAG (tiếng Anh -> LLM tổng hợp khuyến nghị tiếng Việt)

Output 3 trường cấu trúc (`situation_vi`, `action_vi`, `caution_vi`) + trường `plan` ghép sẵn
để giữ tương thích ngược 100% với benchmark, dedup cache và rules engine.
"""
import json
import re

import requests

from advisor import config
from advisor.tactical_facts import format_facts_prompt

PROMPT = """You are a CQB tactical advisor for an automated Vietnamese UAV-HUD system.
Using ONLY the scene, verified sensor facts, and retrieved English doctrine below, return valid JSON:
{{"action": "fire|advance|hold",
 "dist_m": <int meters>,
 "cover": <true|false>,
 "situation_vi": "<1 câu tiếng Việt thuần túy (10-18 từ): nêu rõ số địch/phương tiện, hướng, cự ly, tốc độ và địa hình>",
 "tactic_vi": "<1 câu mệnh lệnh tác chiến tiếng Việt cụ thể (10-18 từ), VD: Giữ vị trí thấp sau gờ đất, không vượt bãi trống và sẵn sàng thoát ly hướng Nam (BD3)>",
 "caution_vi": "<1 câu lưu ý ngắn tiếng Việt thuần túy (8-15 từ): cảnh báo vật che khuất/dân thường/đồng đội hoặc hướng UAV cần soi>",
 "confidence": <0.0-1.0>,
 "citations": ["<exact doc_id from Doctrine headers, e.g. ATP 3-21.8>"],
 "insufficient_context": <true|false>}}

Strict rules:
1. Pure Vietnamese: `situation_vi`, `tactic_vi`, `caution_vi` MUST be 100% Vietnamese with diacritics for a GROUND SOLDIER (NO English words like "HOLD", "Soldier", "masonry"; NO vague filler like "chờ lệnh", "tránh nguy hiểm"; NO drone commands like "hạ cánh"). Keep JSON keys, "action", and "citations" in English.
2. Grounded details: `situation_vi` MUST state exact threat count, distance, direction from Verified Sensor Facts; `tactic_vi` MUST give a concrete maneuver/defense instruction (NEVER just repeat "HOLD").
3. Out-of-scope abstention: Set "insufficient_context": true, "action": "hold", "citations": [] ONLY when the scene is clearly outside ground/urban CQB scope (naval/maritime, submarine, satellite/EW, CBRN/medical) OR has zero actors and no usable scene info.
4. When ground/urban actors (soldier, person, military_vehicle, car, truck) are present and relevant doctrine chunks exist, set "insufficient_context": false and cite 1-3 exact doc_id values from Doctrine headers.
5. Cover safety (Rule R3): Wood, drywall, glass, foliage/trees, and car doors are concealment ONLY (cover=false, NOT ballistic cover). If "cover" is false, "action" MUST be "hold" (NEVER "advance").
6. Engagement safety (Rules R1/R2): NEVER recommend "fire" when only civilians ("person") are present, when hostile PID is unconfirmed, or when friendly allies are within 50m.

Scene: {scene}
Terrain: {terrain} | Cover: {avail_cover}
Verified Sensor Facts (YOLO+Tracker+GPS): {facts}
Actors: {actors}
Doctrine:
{chunks}
"""


def _sync_plan_fields(out):
    """Đảm bảo đủ 3 trường cấu trúc và đồng bộ ngược vào `plan` (tương thích ngược)."""
    sit = str(out.get("situation_vi", "") or "").strip()
    tac = str(out.get("tactic_vi") or out.get("action_vi") or "").strip()
    cau = str(out.get("caution_vi", "") or "").strip()
    parts = [p for p in (sit, tac, cau) if p]
    if parts:
        out["situation_vi"] = sit
        out["tactic_vi"] = tac
        out["action_vi"] = tac
        out["caution_vi"] = cau
        out["plan"] = " ".join(parts)
    else:
        raw_plan = str(out.get("plan", "") or "").strip()
        out["situation_vi"] = ""
        out["tactic_vi"] = raw_plan
        out["action_vi"] = raw_plan
        out["caution_vi"] = ""
        out["plan"] = raw_plan
    out.setdefault("citations", [])
    out.setdefault("insufficient_context", False)
    return out


def propose(scene, chunks):
    """LLM đề xuất plan JSON 3 trường tiếng Việt, ép chạy CPU qua num_gpu=0.

    Short-circuit tất định (0ms, 0 hallucination): khi không có bất kỳ tác nhân/mục tiêu
    nào từ cả YOLO/GPS lẫn VLM thì trả thẳng hold + insufficient_context=True.
    """
    facts = scene.get("facts") if isinstance(scene.get("facts"), dict) else None
    actors = scene.get("actors") or []
    no_yolo = (facts is None) or (facts.get("total_detections", 0) == 0)
    if not actors and no_yolo:
        return _sync_plan_fields({
            "action": "hold",
            "dist_m": 999,
            "cover": True,
            "situation_vi": "Chưa phát hiện mục tiêu hoặc tác nhân nào trong khung hình UAV.",
            "action_vi": "Giữ vị trí hiện tại trong che đỡ và duy trì quan sát liên tục.",
            "caution_vi": "Tiếp tục quét UAV các góc khuất và trục tiếp cận xung quanh.",
            "confidence": 1.0,
            "citations": [],
            "insufficient_context": True,
            "_short_circuit": True,
        })

    use_chunks = (chunks or [])[:config.RAG_LLM_TOP_K]
    chunk_text = "\n---\n".join(c["text"] for c in use_chunks) if use_chunks else "(NO DOCTRINE CHUNKS RETRIEVED)"
    facts_str = format_facts_prompt(facts) if facts else "Derived from scene actors"
    prompt = PROMPT.format(
        scene=scene.get("scene_desc", ""),
        terrain=scene.get("terrain", "unknown"),
        avail_cover=scene.get("available_cover", "unknown"),
        facts=facts_str,
        actors=json.dumps(actors),
        chunks=chunk_text,
    )
    r = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": config.LLM_MODEL,
            "prompt": prompt,
            "format": "json",
            "stream": False,
            "options": {
                "temperature": config.LLM_TEMPERATURE,
                "num_gpu": config.LLM_NUM_GPU,
                "num_thread": config.LLM_NUM_THREAD,
            },
        },
        timeout=120,
    )
    r.raise_for_status()
    raw = r.json().get("response", "").strip()
    try:
        out = json.loads(raw)
    except Exception:
        m = re.search(r"\{.*\}", raw, flags=re.DOTALL)
        if m:
            try:
                out = json.loads(m.group(0))
            except Exception:
                out = None
        else:
            out = None
    if not isinstance(out, dict):
        out = {"action": "hold", "dist_m": 999, "cover": True, "plan": raw, "confidence": 0.5}
    return _sync_plan_fields(out)
