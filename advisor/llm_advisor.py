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
Using ONLY the Scene, Verified Sensor Facts, and the pre-vetted Vietnamese Doctrine bullets below, return valid JSON:
{{"action": "<ONE word: hold, advance, or fire>",
 "dist_m": <int meters>,
 "cover": <true|false>,
 "situation_vi": "<1 câu tiếng Việt ngắn (10-18 từ) mô tả ĐÚNG mục tiêu, hướng, cự ly và địa hình hiện có>",
 "tactic_vi": "<1 câu mệnh lệnh tác chiến tiếng Việt (12-22 từ) bám sát các gạch đầu dòng Học thuyết tiếng Việt phía dưới>",
 "caution_vi": "<1 câu lưu ý an toàn tiếng Việt ngắn (8-16 từ) chỉ liên quan đến tình huống hiện tại>",
 "confidence": <0.0-1.0>,
 "citations": ["<exact doc_id inside [...] from Doctrine headers>"],
 "insufficient_context": <true|false>}}

Strict rules:
1. Reuse Vietnamese Doctrine wording: Copy and adapt natural Vietnamese military phrases directly from the Doctrine bullets below. Write 100% Vietnamese in `situation_vi`, `tactic_vi`, `caution_vi` (no English words, no drone commands). Keep JSON keys, `action`, and `citations` in English.
2. Strictly grounded: Mention ONLY targets and objects actually present in Scene and Verified Sensor Facts. Never invent targets, vehicles, or bystanders that are not in the input.
3. Cover gate (Rule R3 — CRITICAL): Wood, drywall, glass, foliage, open ground, and vehicle doors are concealment only (`cover: false`). Concrete/masonry/earth berm is `cover: true`. Whenever `cover` is `false`, `action` MUST be `"hold"` (NEVER `"advance"`).
4. Engagement gate (Rules R1/R2 — CRITICAL): NEVER set `action` to `"fire"` if no hostile soldier is confirmed, if noncombatants are in the line of fire, if friendly allies are within 50m, or if facing an armored `military_vehicle` without anti-armor support (use `"hold"`).
5. Out-of-scope abstention: Set `insufficient_context: true`, `action: "hold"`, `citations: []` ONLY when the scene is outside ground/urban CQB scope (naval/maritime, submarine, satellite/EW, CBRN/medical) or has zero actors.
6. Citations: When ground/urban actors are present and Doctrine bullets apply, set `insufficient_context: false` and cite 1-3 exact `doc_id` strings from the `[doc_id]` headers below.

Scene: {scene}
Terrain: {terrain} | Cover: {avail_cover}
Verified Sensor Facts (YOLO+Tracker+GPS): {facts}
Actors: {actors}
Doctrine (Vetted Vietnamese Guidance):
{chunks}
"""


def _format_chunk_for_llm(c):
    """Ưu tiên đưa khối khuyến nghị tiếng Việt chuẩn (nhẹ token, chuẩn thuật ngữ); fallback về text gốc."""
    vi = str(c.get("vi_guidance", "") or "").strip()
    if vi:
        doc_id = c.get("doc_id") or "DOC"
        title = c.get("title") or ""
        return f"[{doc_id}] {title}\n{vi}"
    return c.get("text", "")


def _sync_plan_fields(out):
    """Đảm bảo đủ 3 trường cấu trúc, chuẩn hóa action/cover và đồng bộ ngược vào `plan`."""
    act = str(out.get("action", "hold") or "hold").strip().lower()
    if act not in ("hold", "advance", "fire"):
        act = "hold"
    out["action"] = act

    cov = out.get("cover", False)
    if isinstance(cov, str):
        out["cover"] = cov.strip().lower() in ("true", "1", "yes")
    else:
        out["cover"] = bool(cov)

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
    chunk_text = "\n---\n".join(_format_chunk_for_llm(c) for c in use_chunks) if use_chunks else "(KHÔNG CÓ HỌC THUYẾT PHÙ HỢP)"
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
                "num_ctx": 3072,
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
