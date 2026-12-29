---
phase: 4
title: "Dedup cache + HUD tab CQB ADVISOR"
status: pending
priority: P1
effort: "2d"
dependencies: [phase-03]
---

# Phase 4: Dedup + HUD

## Overview
Cache `scene_cluster → plan` (TTL 60s). Scene mới rơi vào cluster cũ + plan hash
giống → **hiển thị lại plan cũ, không gen**. HUD tab "CQB ADVISOR" (panel bên phải)
hiển thị plan + trạng thái rules.

## Implementation Steps
1. `advisor/dedup_cache.py`: `get(cluster_id, plan_hash)` → plan cũ hoặc None.
2. HUD: `advisor/advisor_panel.py` (tab bên phải, refresh mỗi 30s).
3. `heretic/heretic_phase4_hud.py`: flag `--advisor` bật tab (mặc định TẮT).

## Success Criteria
- [ ] Scene trùng → plan hiển thị lại trong <1s (không gen LLM)
- [ ] `--advisor` ON: HUD có tab, YOLO giữ ≥15 FPS
- [ ] `--advisor` OFF: HUD như cũ (byte-identical sim)
