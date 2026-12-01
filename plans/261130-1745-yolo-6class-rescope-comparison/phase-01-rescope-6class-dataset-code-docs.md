---
phase: 1
title: "Re-scope 8→6 class: dataset + code + docs"
status: completed
priority: P1
effort: "0.5–1 ngày"
dependencies: []
---

# Phase 1: Re-scope 8→6 class (dataset + code + docs)

## Overview
Chuyển schema 8→6 class (bớt `boat`, `bus`, **giữ `person`**). Build lại dataset
`heretic-6c`, cập nhật code (alert labels + height anchor + SLM prompt), tests, docs.
`heretic-6c` là prerequisite cho Phase 2 (train + so sánh).

## Requirements
- **Functional:** dataset 6 class valid; code không ref `boat`/`bus`; alert logic 5 class dangerous; docs nhất quán 6-class.
- **Non-functional:** reproducible (seeded downsample giữ nguyên); giữ `heretic-8c` làm reference (KHÔNG xoá).

## Architecture / data flow
`prepare_heretic_8c_dataset.py` → `heretic-6c` (symlink images, rewrite labels).
**ID remap:** person0 · soldier1 · car2 · motorcycle3 · truck4 · **military_vehicle 7→5**.
`boat`(6) + `bus`(5 cũ) bỏ → box của chúng auto-drop (script đã có logic drop class không có trong map).

## Related Code Files
- **Modify:** `prepare_heretic_8c_dataset.py` — `CLASSES` (:23), source maps (MVRSD :31, VisDrone :39, Mendeley :45), **xoá source COCO-boat** (:48-51), `DOWNSAMPLE` (:61) giữ `{2:0.3, 0:0.5}`
- **Create:** `dataset/heretic-6c/` + `dataset/heretic-6c/heretic-6c.yaml` (6 names)
- **Modify:** `tactical_slm.py` — `DANGEROUS_TARGETS` (:37), `TARGET_LABELS` (:42-49), `SYSTEM_PROMPT` (:70-71)
- **Modify:** `tactical_height_anchor.py` — `CLASS_HEIGHT_M` (:12-16)
- **Verify (grep boat/bus):** `tactical_hud_renderer.py` (map màu/label per-class), `test_360p_precision.py`, `test_telemetry_chain.py`, `test_tracking.py`
- **Modify docs:** `project-overview-pdr.md`, `supervisor-briefing.md`, `dataset-capture-parameters.md` (bỏ COCO-boat + bus), roadmap `plans/261015-1637-phase5-3-month-roadmap/plan.md` (W4, B9: 8→6)

## Implementation Steps
1. `prepare_heretic_8c_dataset.py`: `CLASSES` → 6; MVRSD map →5 (was 7); VisDrone map bỏ bus `8:5` → `{0:0,1:0,3:2,5:4,9:3}`; Mendeley map →5 (was 7) `{0:5,2:0,3:1}`; **xoá source COCO-boat**; `DOWNSAMPLE` giữ.
2. Re-run → `dataset/heretic-6c/` + `heretic-6c.yaml` (6 names). **Verify:** 0 malformed, class ID ∈[0,5], đếm box/class, render 1–2 ảnh spot-check (đúng class, không lệch).
3. `tactical_slm.py`: `DANGEROUS_TARGETS` bỏ `bus`+`boat` → 5; `TARGET_LABELS` bỏ 2 entry → 5; `SYSTEM_PROMPT` dòng :70 (list) + :71 (mapping "truck/bus→xe tai", "boat→thuyen") → chỉ "truck→xe tai dich".
4. `tactical_height_anchor.py`: `CLASS_HEIGHT_M` bỏ `bus`+`boat` → 6.
5. `grep -rn "boat\|bus"` toàn repo code → sửa renderer + 3 test (chỉ giữ trong docs lịch sử/report).
6. Docs: PDR (S5, bảng dataset, AC7, "8 class chốt"→6), briefing, dataset-capture-params (bỏ mục COCO-boat + bus), roadmap plan.md (W4 row, B9).
7. Chạy 3 test (`test_tracking`, `test_telemetry_chain`, `test_360p_precision`) → PASS.

## Todo List
- [x] prepare script: `CLASSES`=6 + maps remap + bỏ source COCO-boat (rename → `prepare_heretic_6c_dataset.py`)
- [x] re-run → `heretic-6c` (30,196 ảnh) + yaml; verify (0 malformed, ID∈[0,5], box/class, render spot-check)
- [x] `tactical_slm.py` (DANGEROUS_TARGETS / TARGET_LABELS / SYSTEM_PROMPT)
- [x] `tactical_height_anchor.py` (CLASS_HEIGHT_M)
- [x] grep boat/bus → renderer generic (0); tests dùng asset name (giữ); 2 script one-off 8c giữ
- [x] docs (PDR / briefing / dataset-capture-params / roadmap)
- [x] 3 tests PASS

## Success Criteria
- [x] `heretic-6c.yaml` 6 class, 0 malformed, class ID ∈[0,5] (276,125 box / 30,196 ảnh)
- [x] `grep "boat\|bus"` trong code (alert/anchor/renderer/test) = 0
- [x] `test_tracking.py` + `test_telemetry_chain.py` + `test_360p_precision.py` PASS
- [x] PDR + briefing nói 6-class nhất quán

## Risk Assessment
- **Remap ID sai** (military_vehicle 7→5) → label lệch class, mAP rác. Mitigate: verify box/class count + render spot-check sau re-run.
- **Sót ref boat/bus** trong renderer/test → grep toàn repo trước khi đóng phase.
- **Downsample key lệch** sau remap → `DOWNSAMPLE` dùng ID (2=car, 0=person) không đổi → an toàn, nhưng double-check.

## Security Considerations
- Không áp dụng (không auth/credential; `dataset/` gitignored).

## Next Steps
- Phase 2 cần `heretic-6c`. Chốt xong P1 → kick off 3 train (P2).
