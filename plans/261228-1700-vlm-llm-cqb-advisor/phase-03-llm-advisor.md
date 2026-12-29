---
phase: 3
title: "LLM advisor + rules engine"
status: pending
priority: P1
effort: "3d"
dependencies: [phase-01, phase-02]
---

# Phase 3: LLM advisor

## Overview
LLM Qwen2.5-3B (tái dùng SLM qua Ollama) nhận scene_desc + RAG chunks → đề xuất
JSON. **Rules in code**: `advisor/rules.py` (chặn "bắn khi chưa xác định", friendly
fire, ...) — LLM chỉ gọi tool `propose_plan()`, code validate trước khi hiển thị.

## Implementation Steps
1. `advisor/llm_advisor.py`: prompt + JSON schema ràng buộc (Pydantic).
2. `advisor/rules.py`: `validate_plan(plan, scene)` → PASS/FAIL + lý do.
3. `advisor/advisor.py`: orchestrate VLM → RAG → LLM → rules → plan.

## Success Criteria
- [ ] Đề xuất JSON ≤15s, schema validate 100%
- [ ] Rules chặn ≥90% plan "bắn khi chưa xác định" (test 20 case)
- [ ] YOLO GPU không giảm FPS
