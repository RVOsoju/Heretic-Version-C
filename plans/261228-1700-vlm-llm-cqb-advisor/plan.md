---
title: VLM + LLM CQB advisor (luồng chậm, CPU)
status: in-progress
priority: P1
effort: large
branch: main
tags: [vlm, llm, rag, cqb, advisor]
created: 2026-12-28
---

# Plan: VLM + LLM CQB Advisor

## Bối cảnh

- Fast track đã xong: YOLO26s GPU 15–30 FPS + ByteTrack + gater + tam giác phân.
- Advisor chạy **CPU song song** (i7-12700F), GPU nhường cho YOLO.
- Mục tiêu: mỗi ~30s, VLM mô tả cảnh + YOLO metadata → LLM+RAG đề xuất CQB
  (JSON có ràng buộc, rules in code, LLM chỉ gọi tool).

## Kiến trúc

```
YOLO26s (GPU, 15-30 FPS) ──► metadata track (class, box, track_id, ts)
        │
VLM Qwen2.5-VL-3B (CPU, ~14s) ──► mô tả cảnh + scene_cluster (embedding)
        │
RAG FAISS (~1s) ──► tài liệu CQB (user gom)
        │
LLM Qwen2.5-3B (CPU, ~14s, tái dùng SLM) ──► JSON đề xuất (tool-call)
        │
HUD tab "CQB ADVISOR" + dedup 60s (scene_cluster → plan cache)
```

## Phases

| # | Phase | Effort | Status |
|---|-------|--------|--------|
| 1 | [VLM slow track](phase-01-vlm-slow-track.md) | 3d | ✅ code (thiếu model GGUF) |
| 2 | [RAG corpus + retriever](phase-02-rag-corpus.md) | 2d | ✅ code (chờ corpus user) |
| 3 | [LLM advisor + rules engine](phase-03-llm-advisor.md) | 3d | ✅ code (Ollama qwen2.5:3b sẵn) |
| 4 | [Dedup cache + HUD tab](phase-04-dedup-and-hud.md) | 2d | ✅ code (flag `--advisor`) |
| 5 | [Setup deps + model + verify](phase-05-setup-and-verify.md) | 1d | 🔄 đang làm |

## Setup (tối 28/12)

- [x] `llama-cpp-python` (CPU AVX512), `sentence-transformers`, `faiss-cpu`
- [x] Tải VLM `qwen2.5-vl-3b-q4km.gguf` (~2.2GB) vào `advisor/models/`
- [x] Ollama `qwen2.5:3b` (đã có)
- [ ] Verify: `python -m advisor.vlm_slow_track` mô tả frame mẫu ≤20s
- [ ] Verify: `python -m heretic.heretic_phase4_hud --sim --advisor` (mock VLM/LLM) không crash

## Success criteria

- [ ] VLM mô tả cảnh + YOLO metadata trong ≤20s trên CPU 12700F
- [ ] LLM đề xuất JSON ≤15s, rules in code chặn "bắn khi chưa xác định"
- [ ] Dedup: scene trùng → hiển thị lại plan cũ (không gen)
- [ ] YOLO GPU giữ ≥15 FPS trong khi VLM/LLM chạy
