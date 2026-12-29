"""LLM advisor — Qwen2.5-3B (tái dùng SLM qua Ollama) đề xuất CQB JSON.

LLM chỉ gọi tool `propose_plan()`; rules.py validate trước khi hiển thị.
"""
import json
import re

import requests

from advisor import config

PROMPT = """You are a CQB tactical advisor for an automated UAV-HUD system.
Using ONLY the scene observation and retrieved doctrine chunks below, return valid JSON:
{{"action": "fire|advance|hold", "dist_m": <int meters>, "cover": <true|false>,
 "plan": "<1-2 concise concrete CQB instructions strictly grounded in the doctrine>",
 "confidence": <0.0-1.0>,
 "citations": ["<doc_id from chunks, e.g. ATP 3-21.8>"],
 "insufficient_context": <true|false>}}

Strict rules:
- If the scene is out of scope, unclear, lacks actors, or doctrine chunks do NOT support a recommendation, set "insufficient_context": true, "action": "hold", "citations": [], and state clearly in "plan" that doctrine/context is insufficient (do NOT invent procedures).
- Never recommend "fire" without positive hostile identification or when civilians/allies are nearby.
- Only cite doc_id values that actually appear in the Doctrine chunks below.

Scene: {scene}
Actors: {actors}
Doctrine:
{chunks}
"""


def propose(scene, chunks):
    """LLM đề xuất plan JSON (chưa validate), ép chạy CPU qua num_gpu=0."""
    chunk_text = "\n---\n".join(c["text"] for c in chunks) if chunks else "(NO DOCTRINE CHUNKS RETRIEVED)"
    prompt = PROMPT.format(
        scene=scene.get("scene_desc", ""),
        actors=json.dumps(scene.get("actors", [])),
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
