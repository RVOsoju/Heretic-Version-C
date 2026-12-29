# Field test checklist — W9 (5 kịch bản)

> Chạy sau khi RTMP ✓ + B1 ✓ + ESP32 firmware ✓. Ghi hình HUD + log console.
> Model: `weights/yolo26s-military-6c-1280.pt` (default `--model`).

| # | Kịch bản | Expect | Observe | Actual |
|---|----------|--------|---------|--------|
| 1 | Mục tiêu tĩnh 50m | box + track_id ổn định, distance ~50m (geo) | | |
| 2 | Mục tiêu di động cắt 100m | 1 cảnh báo khi qua ngưỡng 100m, chọn target gần nhất | | |
| 3 | Đồng đội GPS cạnh mục tiêu | blip xanh, không cảnh báo | | |
| 4 | UAV bay + FOV | badge FOV đổi trạng thái khi UAV quay | | |
| 5 | Cắt link | FULL → POS-ONLY → LOCAL, freeze + banner | | |

## Lệnh chạy

```bash
# Laptop (hotspot heretic):
mediamtx.exe  # terminal 1
.venv\Scripts\python heretic_phase4_hud.py --source rtsp --source-url rtmp://127.0.0.1:1935/live/stream --fp16 --telemetry --geo --follow --cam-alt <B1> --cam-fov <B1> --cam-pitch <B1>
```

## Tiêu chí pass

- [ ] 5/5 kịch bản chạy, issue đã triage (critical = 0 còn mở)
- [ ] `[GEO] ON` với alt/pitch/FOV từ B1 (không còn `nguon nominal`)
- [ ] Badge FOV đổi trạng thái khi UAV quay (không hard-code)
