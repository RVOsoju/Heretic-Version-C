"""LLM advisor — Qwen2.5-3B (tái dùng SLM qua Ollama) đề xuất CQB JSON.

LLM chỉ gọi tool `propose_plan()`; rules.py validate trước khi hiển thị.
"""
import json

import requests

from advisor import config

PROMPT = """You are a CQB advisor. Given the scene description and doctrine chunks,
return ONLY JSON: {"action": "fire|advance|hold", "dist_m": 30, "cover": true,
"plan": "...", "confidence": 0.8}

Scene: {scene}
Doctrine:
{chunks}
"""


def propose(scene, chunks):
    """LLM đề xuất plan JSON (chưa validate)."""
    prompt = PROMPT.format(scene=scene.get("scene_desc", ""),
                           chunks="\n---\n".join(c["text"] for c in chunks))
    r = requests.post("http://localhost:11434/api/generate",
                      json={"model": config.LLM_MODEL, "prompt": prompt,
                            "stream": False, "options": {"temperature": config.LLM_TEMPERATURE}},
                      timeout=120)
    try:
        return json.loads(r.json()["response"])
    except Exception:
        return {"action": "hold", "dist_m": 999, "cover": True, "plan": r.json()["response"], "confidence": 0.5}
