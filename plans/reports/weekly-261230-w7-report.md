# Báo cáo tuần W7 (30/11–06/12, viết 30/12)

## Tóm tắt

| Mốc | Trạng thái | Bằng chứng |
|---|---|---|
| Geolocation GPS (tam giác phân) | ✅ code xong | `test_geolocation` 33/33, AC6 sim median 0.1% |
| Radar blips + EMA/afterglow | ✅ | `test_radar_blips` 46/46 |
| FOV badge + follow (variant B) | ✅ | `--sim --geo --follow` chạy, badge flip |
| Patrol sim + follow closed-loop | ✅ | E2E 2 tiến trình 60s, 15 PNG, exit 0 |
| Nadir exact (khoảng cách chính) | ✅ | pitch −90° + tâm khung, label [EXACT] |
| B1/B2/B3 (đo thật) | ⏳ chờ user bay | deadline 11/12 |

## Số liệu AC6 (sim)

- Sai số geolocation median **0.1%** (n=30, ngưỡng <15%) — round-trip geometry
- Pose từ feed: heading giải được sau ~6s (63.2°), alt 30.0 (nguon udp)
- Badge FOV flip khi pose thay đổi

## Câu hỏi mở

1. B1: ngày bay đo FOV/alt/pitch?
2. B2: DJI Virtual Port có MAVLink không?
3. W8: đổi mặc định `--geo` ON khi nào?
