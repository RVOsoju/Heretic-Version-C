---
phase: 1
title: "VLM slow track — Qwen2.5-VL-3B mô tả cảnh + YOLO metadata"
status: pending
priority: P1
effort: "3d"
---

# Phase 1: VLM slow track

## Overview
Process nền (CPU) lấy khung hiện tại + metadata YOLO (class, box, track_id,
distance) → VLM Qwen2.5-VL-3B (llama.cpp, Q4_K_M) mô tả cảnh + gán `scene_cluster`
(embedding BGE-small → k-means 50). Chạy mỗi ~30s, không chặn YOLO GPU.

## Implementation Steps
1. `advisor/vlm_slow_track.py`: thread nền, chụp frame mỗi 30s (copy từ HUD ring buffer).
2. Prompt VLM: khung + metadata JSON → output JSON `{scene_desc, actors, actions, scene_cluster}`.
3. `scene_cluster`: embedding BGE-small → k-means 50 (fit từ 1000 frame mẫu).
4. `advisor/__init__.py` + `advisor/config.py` (model paths, intervals).

## Success Criteria
- [ ] VLM mô tả cảnh + metadata trong ≤20s trên CPU 12700F
- [ ] `scene_cluster` ổn định (cùng cảnh → cùng cluster ≥80%)
- [ ] YOLO GPU giữ ≥15 FPS khi VLM chạy
