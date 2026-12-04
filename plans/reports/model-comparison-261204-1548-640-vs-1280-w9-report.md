# So sánh model YOLO 6-class: 26s-640 vs 26s-1280 vs 11s-640 — chốt W9

Ngày: 2026-12-04 | Mục đích: chọn model W9 cho runtime laptop (RTX 3050 4GB, AC8 ≥15 FPS)

## Bối cảnh

- Dataset `heretic-6c` (25737 train / 3041 val), 6 lớp: person, soldier, car, motorcycle, truck, military_vehicle. person = dân thường, KHÔNG alert.
- Cả 3 run dùng augmentation mặc định ultralytics (mosaic 1.0, randaugment, erasing 0.4, flip 0.5, scale 0.5, translate 0.1, close_mosaic 10, AMP). Không bật mixup/cutmix/copy-paste/rotation — chủ đích, default là sweet spot cho model nhỏ.
- 100 epochs, seed 0. Best weight: 26s-1280 = epoch 55 (mAP50 0.763).

## Kết quả validate (best.pt, cùng tập val 3041 ảnh)

### Tổng hợp

| Model | mAP50 | mAP50-95 | P | R |
|---|---|---|---|---|
| yolo11s-640 | 0.642 | 0.394 | 0.604 | 0.657 |
| yolo26s-640 | 0.649 | 0.397 | 0.624 | 0.656 |
| **yolo26s-1280** | **0.763** | **0.489** | **0.649** | **0.772** |

26s-1280 > 26s-640: **+11.4 điểm mAP50 (+17.6%)**, +9.2 điểm mAP50-95. 26s ≥ 11s ở cả 2 resolution.

### Per-class mAP50 (640 → 1280)

| Lớp | 11s-640 | 26s-640 | 26s-1280 | Δ 1280−640 |
|---|---|---|---|---|
| person | 0.551 | 0.593 | 0.744 | +0.151 |
| **soldier** | 0.893 | 0.879 | **0.883** | +0.004 |
| car | 0.689 | 0.679 | 0.843 | +0.164 |
| motorcycle | 0.435 | 0.465 | 0.661 | +0.196 |
| truck | 0.335 | 0.331 | 0.494 | +0.163 |
| military_vehicle | 0.951 | 0.945 | 0.952 | +0.007 |

### Per-class chi tiết 26s-1280 (P / R / mAP50 / mAP50-95)

| Lớp | P | R | mAP50 | mAP50-95 |
|---|---|---|---|---|
| all | 0.649 | 0.772 | 0.763 | 0.489 |
| person | 0.498 | 0.800 | 0.744 | 0.382 |
| soldier | 0.786 | **0.908** | 0.883 | 0.602 |
| car | 0.938 | 0.614 | 0.843 | 0.587 |
| motorcycle | 0.393 | 0.799 | 0.661 | 0.331 |
| truck | 0.433 | 0.555 | 0.494 | 0.335 |
| military_vehicle | 0.846 | 0.955 | 0.952 | 0.700 |

## Phân tích

- **Cả 7 lớp đều tăng** khi lên 1280, không lớp nào bị hại. Xe (+16.4), motorcycle (+19.6), truck (+16.3) hưởng lợi nhiều nhất — các lớp target nhỏ/xa.
- **Soldier — lớp quyết định (nguy cơ nhầm person):** recall tốt nhất mọi thời điểm **0.908** (640: 0.880, 11s: 0.890) → tỉ lệ lính bị bỏ sót giảm ~12% → ~9%. mAP50-95 0.568→0.602 (box chính xác hơn). mAP50 gần như đi ngang (0.879→0.883) vì soldier đã saturate ở 640 — lợi thế chính là localization + recall.
- **Person precision 0.498** = confusion person↔soldier vẫn còn, nhưng person không phải target alert nên FP person không kích hoạt cảnh báo; hướng xử lý đã chốt: thêm data soldier (Roboflow), không sửa code.
- **Điểm yếu còn lại:** truck 0.494 (ít data nhất), motorcycle precision 0.393 (nhiều FP). Cả 2 không phải mục tiêu cảnh báo chính của HUD.
- **FPS (đo trên LAPTOP, Asus TUF F15 RTX 3050 4GB):** 30–35 FPS ổn định @1280 với `--fp16` (print `[FPS]` đo end-to-end 30 khung, gồm track + telemetry + render HUD). AC8 ≥15: **vượt gấp đôi**. Số đo với weight epoch-41 — cùng kiến trúc/yaml imgsz như best.pt nên FPS kỳ vọng không đổi. Clip test: `k2_4_combat.mp4` (local laptop, chưa xác nhận resolution).
- **Kỹ thuật đã verify:** `quantize=16` trong ultralytics 8.4.162 = FP16, **thay thế `half=True` đã deprecated** (`predictor.py:459`: `fp16=self.args.quantize == 16`; weight runtime = `torch.float16`). Edit của user trong `heretic_phase4_hud.py` là chuẩn.

## Quyết định W9

**`weights/yolo26s-military-6c-1280.pt`** (20MB, best epoch 55, imgsz 1280 mặc định trong model).
- mAP cao nhất mọi model đã train, soldier recall tốt nhất, FPS AC8 dư địa.
- Checkpoint cũ `yolo26s-military-6c-1280-epoch41.pt` đã xoá (file tracked → cần commit deletion).
- Run dir `weights/yolo26s-military-6c-1280/` giữ lại (gitignored).

## Việc còn lại

- [ ] Tối 04/12: user re-test FPS trên laptop với weight mới (kỳ vọng giữ 30–35 @1280 FP16).
- [ ] User tự commit: weight mới + deletion epoch41 + edit `heretic_phase4_hud.py` (quantize=16).
- [ ] (W-next) thêm data soldier từ Roboflow nếu demo cho thấy miss lính còn nhiều.

## Câu hỏi mở

1. Resolution clip `k2_4_combat.mp4` là bao nhiêu? (30–35 FPS hợp lệ nhất khi so trên cùng clip 720p chuẩn)
2. Truck/motorcycle precision thấp có cần xử lý trước demo, hay chấp nhận (không phải target alert chính)?