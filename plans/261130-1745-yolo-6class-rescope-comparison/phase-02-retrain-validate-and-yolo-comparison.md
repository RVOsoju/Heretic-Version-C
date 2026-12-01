---
phase: 2
title: "Re-train + validate 6c + so sánh YOLO26/11"
status: pending
priority: P1
effort: "2–4 ngày (server, chạy nền)"
dependencies: [1]
---

# Phase 2: Re-train 6c + so sánh model

## Overview
Train `yolo26s` trên `heretic-6c` (model chính cho W9) + train `yolo11s` cùng set để so
sánh fair — cả 2 cùng framework ultralytics 8.4.162 → apples-to-apples (cùng pipeline
train/val/track + ByteTrack). Validate mAP50 + đo FPS laptop. Sản phẩm: 1 model 6c +
bảng so sánh **2 model**.

**Dataset `heretic-6c` (sẵn sàng 01/12):** 4 nguồn (VisDrone, MVRSD, Mendeley, **K2 combat**
thật), 31,663 ảnh, 291,962 box, 0 malformed. Đã rebalance (car 0.3→0.15, person ngừng downsample
→ share class yếu 56%→65%) + quality filter (bỏ sub-pixel <2.5px, out-of-bounds, polygon→bbox).
Top-up truck/moto (P3) chỉ làm nếu P2 per-class mAP thật sự yếu (quyết 01/12: train as-is trước).

## Requirements
- **Functional:** 2 weight 6c (`yolo26s`+`yolo11s`); bảng so mAP50 (total + per-class) + **FPS laptop 3050** + params/FLOPs.
- **Non-functional:** cùng 100ep + config cho 2 model (fair); server multi-GPU; không block W7–W8 (laptop).

## Related Code Files
- **Modify/CLI:** `train_military_yolo.py` — `--base yolo11s.pt`, `--data` heretic-6c (dùng flags có sẵn; không cần viết mới nếu CLI đã đủ)
- **Create:** `weights/yolo26s-military-6c.pt`, `weights/yolo11s-military-6c.pt`
- **Create:** report so sánh `plans/reports/yolo-comparison-6class-261130-....md` (bảng + nhận xét)

## Implementation Steps
1. **Verify base weight** (đã verify 30/11): `yolo26s.pt` + `yolo11s.pt` **có sẵn** trong `ultralytics/assets` v8.4.0; `yolo10s.pt` **KHÔNG có** (chỉ `yolov10b.pt`, không `s`-size) → đã loại v10.
2. **Train yolo26s-6c:** `train_military_yolo.py --base yolo26s.pt --data <heretic-6c> --epochs 100 --device 0,1` (server).
3. **Train yolo11s-6c:** cùng lệnh, đổi `--base yolo11s.pt`. Chạy song song (chia GPU) hoặc nối tiếp nếu OOM.
4. **Validate 2 weight:** `--val-only` → mAP50 total + per-class trên `heretic-6c` val.
5. **Đo FPS laptop 3050** cho 2 weight (clip K2, cả 360P + 720p) — vì target 15 FPS + 4GB.
6. **Bảng so sánh** → report; **chốt model 6c cho W9** (kỳ vọng `yolo26s`).

## Todo List
- [ ] verify 2 base weight (yolo26s / 11s) — đã verify 30/11 ✓
- [ ] train `yolo26s-6c`
- [ ] train `yolo11s-6c`
- [ ] validate 2 (mAP50 total + per-class)
- [ ] đo FPS laptop 2 weight (360P + 720p)
- [ ] bảng so sánh → report; chỉ định model W9 (ghi roadmap)

## Success Criteria
- [ ] 2 weight 6c tồn tại trong `weights/`
- [ ] mAP50 `yolo26s-6c` ≥ ~0.65 (kỳ vọng ~0.66)
- [ ] bảng so sánh đủ cột mAP50 + FPS + params/FLOPs
- [ ] model W9 được chỉ định + ghi vào roadmap

## Risk Assessment
- **Đã loại YOLOv10** (chỉ `yolov10b.pt` trên assets, không `s`-size; repo THU = pipeline riêng → so không fair). Nếu giảng viên bắt buộc cần v10 → tách task riêng (AeroStudioTHU/YOLOv10), ngoài scope P2.
- **2 train song song OOM** server → chia GPU hoặc nối tiếp.
- **mAP 6c không lên** như tính (~0.66) → kiểm tra remap label (liên Phase 1) trước khi nghi train.

## Security Considerations
- Không áp dụng (train nội bộ, không credential).

## Next Steps
- Chốt model W9 → cập nhật roadmap. Phase 3 (data) nếu muốn đẩy mAP thêm trước demo.
