"""LLM advisor — Qwen2.5-3B (tái dùng SLM qua Ollama) đề xuất CQB JSON bằng tiếng Việt.

Nhận đồng thời:
  - Ngữ cảnh địa hình vĩ mô từ VLM (scene_desc, terrain, available_cover)
  - Structured Tactical Facts trực tiếp từ YOLO + ByteTrack + GPS (không đi vòng qua VLM)
  - Top-3 chunk doctrine sạch từ Hybrid RAG (tiếng Anh -> LLM tổng hợp khuyến nghị tiếng Việt)
Rules engine (rules.py) vẫn validate cứng trước khi hiển thị lên HUD.
"""
import json
import re

import requests

from advisor import config
from advisor.tactical_facts import format_facts_prompt

PROMPT = """You are a CQB tactical advisor for an automated Vietnamese UAV-HUD system.
Using ONLY the scene, verified sensor facts, and retrieved English doctrine below, return valid JSON:
{{"action": "fire|advance|hold", "dist_m": <int meters>, "cover": <true|false>,
 "plan": "<1-2 câu mệnh lệnh chiến thuật TIẾNG VIỆT ngắn gọn, rõ ràng, sát học thuyết, dưới 35 từ>",
 "confidence": <0.0-1.0>,
 "citations": ["<exact doc_id from Doctrine headers, e.g. ATP 3-21.8>"],
 "insufficient_context": <true|false>}}

Strict rules:
1. Language & Audience: Field "plan" MUST be a concise tactical command in VIETNAMESE (tiếng Việt có dấu) addressed to the GROUND SOLDIER (chiến sĩ mặt đất — NEVER give drone flight commands like "hạ cánh"). Use proper Vietnamese military terms (e.g., "Giữ vị trí", "Nằm thấp", "Tìm vật che đỡ cứng", "Không vượt khoảng trống", "Thoát ly tiếp xúc", "Chờ xác nhận mục tiêu"). Keep JSON keys, "action", and "citations" in English.
2. Out-of-scope abstention: Set "insufficient_context": true, "action": "hold", "citations": [] ONLY when the scene is clearly outside ground/urban CQB scope (naval/maritime, submarine, satellite/EW, CBRN/medical) OR has zero actors and no usable scene info.
3. When ground/urban actors (soldier, person, military_vehicle, car, truck) are present and relevant doctrine chunks are provided, ALWAYS give a concrete grounded Vietnamese plan with "insufficient_context": false and cite 1-3 exact doc_id values from the Doctrine headers.
4. Cover safety (Rule R3): Wood, drywall, glass, foliage/trees, and car doors are concealment ONLY (cover=false, NOT ballistic cover). If "cover" is false, "action" MUST be "hold" (NEVER "advance").
5. Engagement safety (Rules R1/R2): NEVER recommend "fire" when only civilians ("person") are present, when hostile PID is unconfirmed, or when friendly allies are within 50m.
6. For Battle Drills / multi-step procedures, keep the key steps in correct sequential order.

Scene: {scene}
Terrain: {terrain} | Cover: {avail_cover}
Verified Sensor Facts (YOLO+Tracker+GPS): {facts}
Actors: {actors}
Doctrine:
{chunks}
"""


def propose(scene, chunks):
    """LLM đề xuất plan JSON (tiếng Việt trong trường `plan`), ép chạy CPU qua num_gpu=0.

    Short-circuit tất định (0ms, 0 hallucination): khi không có bất kỳ tác nhân/mục tiêu
    nào từ cả YOLO/GPS lẫn VLM thì trả thẳng hold + insufficient_context=True.
    """
    facts = scene.get("facts") if isinstance(scene.get("facts"), dict) else None
    actors = scene.get("actors") or []
    no_yolo = (facts is None) or (facts.get("total_detections", 0) == 0)
    if not actors and no_yolo:
        return {
            "action": "hold",
            "dist_m": 999,
            "cover": True,
            "plan": "Chưa phát hiện mục tiêu trong khung hình; giữ vị trí và tiếp tục quan sát UAV.",
            "confidence": 1.0,
            "citations": [],
            "insufficient_context": True,
            "_short_circuit": True,
        }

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
    out.setdefault("citations", [])
    out.setdefault("insufficient_context", False)
    return out
