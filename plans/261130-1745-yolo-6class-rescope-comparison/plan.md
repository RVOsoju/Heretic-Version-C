---
title: "YOLO 8→6 class re-scope + so sánh model + top-up data"
status: in-progress
priority: P1
effort: "1–2 tuần (server, song song W7–W8)"
branch: main
tags: [yolo, dataset, fine-tune, comparison]
created: 2026-11-30
---

# YOLO 6-class re-scope + so sánh model + top-up data

## Bối cảnh
Feedback giảng viên (checkpoint 25/11): (1) so sánh model hiện tại với YOLOv10/v11,
(2) giảm class không cần thiết (boat, bus), (3) thu thập thêm data tăng mAP nếu cần.
User chốt 30/11: **8→6 class** (bớt `boat`+`bus`, **giữ `person`** — load-bearing cho
"không báo dân thường"). Goal: mission-focused + mAP 0.631→~0.66 + bảng so sánh cho đồ án.

## Mối quan hệ với roadmap
Sub-track của `261015-1637-phase5-3-month-roadmap`: thay deliverable W4 (8c) → 6c.
Model 6c = model cho **W9 field test** (xong trước 14/12). So sánh + data = feed W12 docs.
Chạy **song song server**, không block W7–W8 (laptop: FOV/follow/integration — không phụ thuộc model cụ thể).

## Phases
| # | Phase | Status |
|---|-------|--------|
| 1 | [Re-scope 8→6: dataset + code + docs](./phase-01-rescope-6class-dataset-code-docs.md) | **Done** (01/12, +k2 combat + rebalance + quality filter → 31,663 ảnh) |
| 2 | [Re-train + validate 6c + so sánh YOLO26/11](./phase-02-retrain-validate-and-yolo-comparison.md) | pending |
| 3 | [Top-up data truck+motorcycle (optional)](./phase-03-data-topup-truck-motorcycle.md) | pending |

## Thứ tự & dependencies
- **P1 trước** — `heretic-6c` là prerequisite chung cho P2 (3 model cùng train trên 1 set).
- **P2** — 3 model train song song server trên `heretic-6c`.
- **P3** optional, song song, không block; re-train chỉ nếu data đủ + cải thiện.

## Acceptance (tóm)
- **P1:** `heretic-6c` valid (class ID 0–5, 0 malformed); code `DANGEROUS_TARGETS`=5,
  `TARGET_LABELS`=5, prompt 6, `CLASS_HEIGHT_M`=6; 3 tests pass; docs 6-class nhất quán.
- **P2:** `yolo26s-6c` mAP50 ~0.66; `yolo11s` trained; bảng so **2 model** (mAP50+FPS+params);
  chỉ định model 6c cho W9.
- **P3:** mAP truck/motorcycle lên (nếu data đủ) — optional.

## Rủi ro chính
- **Churn model trước W9** (−2 tuần) → P1+P2 phải xong trước 14/12; W7–W8 không phụ thuộc model.
- **Bớt class ≠ đạt 0.75** (chỉ ~0.66) → nói đúng kỳ vọng với giảng viên; data (P3) là đòn bẩy còn lại.
- `yolo11s` ✓ có, `yolo10s` ✗ không có trên assets v8.4.0 (đã verify 30/11) → **so 2 model (26s vs 11s)**; v10 đã loại (pipeline THU riêng, so không fair).

## Chưa rõ
- Size so sánh: chốt `s` (26s/11s) — fair + fit 4GB. Muốn thêm `n`/`m` → mở rộng P2.
- **Phase B data (quyết 01/12):** train as-is trước trên set 31,663 ảnh; top-up truck/moto (P3) chỉ nếu P2 per-class mAP thật sự yếu. Không pull data aerial trung bình (VisDrone đã maxed, Roboflow `aerial-night` domain đêm không khớp kịch bản ban ngày).
