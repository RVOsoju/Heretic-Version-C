---
phase: 3
title: "Top-up data truck + motorcycle (optional)"
status: pending
priority: P2
effort: "1–3 ngày (tuỳ nguồn data)"
dependencies: [2]
---

# Phase 3: Top-up data truck + motorcycle (optional)

## Overview
Nếu cần đẩy mAP thêm sau Phase 2: thu thập + gộp data **truck** (mAP 0.368) +
**motorcycle** (0.497) — 2 class mission-relevant còn yếu. Re-train `yolo26s-6c`,
so mAP trước/sau. **Optional** — không block W9 nếu data không kịp (model P2 là floor).

## Requirements
- **Functional:** thêm data truck/motorcycle (góc UAV) vào `heretic-6c`; re-train; so mAP trước/sau.
- **Non-functional:** data góc UAV (khớp domain train); license cho phép (CC / academic).

## Related Code Files
- **Modify:** `prepare_heretic_8c_dataset.py` (thêm source truck/motorcycle nếu dùng nguồn mới)
- **Modify:** `dataset/heretic-6c/` (gộp source mới + re-run)

## Nguồn data candidate
- **VisDrone** (đã có trong repo) — truck/motorcycle; hiện không downsample → đã full-density, xem còn thiếu không.
- **Roboflow** (token local, env `ROBOFLOW_API_KEY`) — search "truck uav" / "motorcycle aerial".
- **COCO subset** truck/motorcycle (giống cách làm COCO-boat) nếu cần số lượng lớn.

## Implementation Steps
1. **Đánh giá gap:** đếm box truck/motorcycle hiện có trong `heretic-6c`; xác định cần thêm bao nhiêu.
2. **Thu thập nguồn** (VisDrone đã có / Roboflow / COCO). Verify license + quality (spot-check 50–100 label).
3. **Gộp** vào `heretic-6c` (prepare script + re-run).
4. **Re-train** `yolo26s-6c`; validate; so mAP truck/motorcycle **trước/sau**.
5. Nếu cải thiện → cập nhật model W9; nếu không → giữ model Phase 2.

## Todo List
- [ ] đánh giá gap box truck/motorcycle trong heretic-6c
- [ ] thu thập + verify nguồn (license + quality)
- [ ] gộp heretic-6c + re-run
- [ ] re-train + so mAP trước/sau
- [ ] cập nhật model W9 (nếu cải thiện)

## Success Criteria
- [ ] mAP truck và/hoặc motorcycle tăng (đo trước/sau, cùng val)
- [ ] không degrade class khác >5 điểm

## Risk Assessment
- **Data chậm / kém chất lượng** → mAP không lên. Mitigate: optional, model P2 làm floor.
- **Overfit class thêm** → giữ val full-density, so mAP val (không train).

## Security Considerations
- **KHÔNG commit API key Roboflow** — chỉ dùng qua env var `ROBOFLOW_API_KEY` (local-only).

## Next Steps
- Feed kết quả (mAP trước/sau) vào W12 docs + báo cáo đồ án.
