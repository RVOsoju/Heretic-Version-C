# Firmware ESP32 — Heretic Version C

3 sketch Arduino, gửi UDP JSON 1Hz → laptop `192.168.137.1:8888` (khớp
`tactical_telemetry_feed.py`, `OPTIONAL_FIELDS = alt, hdg, pitch`).

| Sketch | Board | Node ID | Gửi |
|---|---|---|---|
| `heretic_uav_node/` | ESP32 WROOM-32 + NEO-6M + QMC5883L | `uav` | lat/lon + `alt` (GPGGA) + `hdg` (la bàn I²C) |
| `heretic_ally_node/` | ESP32 WROOM-32 + NEO-6M | `ally-1` | lat/lon |
| `heretic_soldier_node/` | ESP32 IOT BLK Shield + NEO-6M | `soldier-1` | lat/lon (thay USB TTL) |

## Nạp

1. Arduino IDE ≥ 2.x, Board **ESP32 Dev Module**, 115200.
2. Copy `common/heretic_telemetry.h` vào **cùng thư mục** với file `.ino` của sketch
   (Arduino IDE tìm header local trước; chưa verify bằng `arduino-cli` trên server).
3. Sửa `WIFI_SSID`/`WIFI_PASS`/`LAPTOP_IP` trong `heretic_telemetry.h` nếu hotspot khác.
4. Upload → Serial Monitor 115200 phải thấy `[TX] uav lat=...`.

## Kiểm tra nhanh (trước khi gắn lên drone)

```bash
# laptop:
.venv/bin/python test_esp32_udp.py          # feed nhận được alt/hdg
.venv/bin/python heretic_phase4_hud.py --sim --telemetry --geo
# -> log [GEO] ON alt=... (nguon udp) heading=...
```

## Lưu ý

- `GPRMC` status `V` (chưa fix) → **không gửi** (theo spec §5.4).
- La bàn QMC5883L cần **calibrate** (xoay 360° 1 vòng) trước khi tin `hdg`.
- Shield IOT BLK: kiểm tra pin GPS trên silkscreen — mặc định sketch dùng
  UART1 (RX=GPIO16, TX=GPIO17); nếu shield dùng UART0 thì đổi `gps.begin(...)`
  sang `Serial` 9600.
- Lỗi thường gặp: laptop không ở `192.168.137.1` → sửa `LAPTOP_IP`;
  WiFi chậm → `[WIFI] join ...` treo = sai SSID/pass.
