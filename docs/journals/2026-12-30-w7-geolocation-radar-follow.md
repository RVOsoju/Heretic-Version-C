# Journal — W7: geolocation + radar + follow (30/12)

## Kết quả (số liệu đo)

- **Ma trận test:** 6/6 PASS — geolocation 33/33, radar_blips 46/46, link_loss 7/7,
  telemetry_chain 25/25, esp32_udp 9/9, soldier_gps 3/3.
- **AC6 (sim):** sai số geolocation median **0.1%** (n=30, ngưỡng <15%) — nhưng
  round-trip `ground_to_pixel` ↔ `pixel_to_ground` nên gần 0; sai số thật xuất hiện
  khi pose từ feed (heading ước từ 2 điểm GPS, alt nominal). Badge FOV flip khi pose thay đổi.
- **Phase-04:** badge FOV + follow guidance (variant B) hoạt động, `--sim --geo --follow` chạy.
- **Phase-05:** `uav_route` + `uav_patrol_sim` (UDP 8888 có alt) + `tactical_sim_scene`
  (ground truth → box). E2E 2 tiến trình 60s: 15 PNG, patrol leg 1/5→2/5, exit 0.
  Pose từ feed giải được sau ~6s (heading 63.2°, alt 30.0 udp).
- **Nadir exact:** khoảng cách CHÍNH khi pitch ≈ -90° + tâm box trùng tâm khung
  (sai số GPS ~3-5m); mất lock → quay về dự đoán. Label `[EXACT]`/`[PRED]`.

## Quyết định chốt

- **Variant B** (HUD chỉ hướng + khoảng cách, phi công bay tay) — Mini 2 không MAVLink.
- **Pitch nominal −30°** (chờ B1 đo thật) — 1 điểm thay duy nhất: `NOMINAL_PITCH_DEG`.
- **Khoảng cách chính = nadir GPS**, tam giác phân = dự đoán.

## Còn mở

- **B1** (FOV/alt/pitch thật) — user bay đo, deadline 11/12.
- **B2** (DJI Virtual Port) — variant A chờ verify.
- **B3** (GPS lock) — chờ Mini 2.
- **B4** — W8 dùng GPS sim (`udp_position_sender.py`), node thật chờ W9.
- **W8** (07–13/12): 3 chế độ degradation + soak 10 phút + bay thật + đổi mặc định `--geo` ON.
