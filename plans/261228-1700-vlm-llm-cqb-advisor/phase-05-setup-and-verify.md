---
phase: 5
title: "Setup deps + model + verify (tối 28/12)"
status: in-progress
priority: P1
effort: "1d"
dependencies: [phase-01, phase-02, phase-03, phase-04]
---

# Phase 5: Setup + verify

## Overview
Cài deps CPU, tải VLM GGUF, verify VLM mô tả frame mẫu + HUD `--advisor` chạy
(môck RAG/LLM nếu chưa có corpus). User test thật tối 28/12; corpus CQB nạp mai.

## Implementation Steps
1. `pip install llama-cpp-python sentence-transformers faiss-cpu` (CPU AVX512).
2. Tải `qwen2.5-vl-3b-q4km.gguf` (~2.2GB) → `advisor/models/`.
3. `advisor/verify_vlm.py`: mô tả 1 frame mẫu (sim) → JSON + cluster.
4. `advisor/verify_advisor.py`: mock VLM/LLM → HUD `--sim --advisor` không crash.

## Success Criteria
- [ ] `python -m advisor.verify_vlm` → JSON scene trong ≤20s
- [ ] `python -m heretic.heretic_phase4_hud --sim --advisor` → PNG có tab CQB ADVISOR
- [ ] YOLO GPU giữ ≥15 FPS khi VLM chạy nền
