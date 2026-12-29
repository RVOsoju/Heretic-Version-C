# Audit 2 node Mokxi — mạch build chuẩn chưa? (28/12)

> Nguồn: `.mokxi/projects/0SjtA1A83NYoMys0/` (UAV) + `.mokxi/projects/soldier-gps-node/`
> (lính). Chưa chạy sim (CLI bị auto-mode chặn — xem mục cuối).

## UAV node — ESP8266 + NEO-6M + HMC5883L

### ⚠️ Lỗi lớn: ESP8266 chưa nối dây gì cả

`diagram.mokxi.json` có **37 wire, không wire nào chạm `esp1`** (thứ 11 trong `parts`).
ESP8266 nằm float trên breadboard; NEO-6M + HMC5883L chỉ nối vào các lỗ breadboard
(j45/j46, j53–j56) mà không có đường nào về chân D1/D2/D5/D6 của ESP. **Mạch chưa
"build" xong — chạy sim thì ESP8266 không nhận được gì.**

### Power chain (LiPo → TP4056 → MT3608)

- `bat1` (LiPo 500) → `chg1` (TP4056 BAT+/BAT-) → `boost1` (MT3608) → `bb1:tp1` (VOUT+ 5V).
  Hướng đúng. **Nhưng** `boost1:VIN+` còn 1 wire phụ `w5 → bb1:f3` (thừa, không load).
- `c1` (100µF) + `c2` (10µF): **2 tụ lọc chưa có wire nào** — trang trí. ESP8266
  sẽ reset khi WiFi burst (real hardware).
- GND: `boost1:VOUT- → bb1:tn2`, `bb1:tn1 → bb1:bn1` (w10) — chung rail, tạm OK.
- LED `r1` + `led1`: **chưa có wire** (cũng float).

### NEO-6M + HMC5883L

- NEO-6M: VCC→tp36 (5V rail), GND→tn39, TX→j46, RX→j45 — đúng cực. Code dùng
  `SoftwareSerial(D6=RX, D5=TX)` @9600 — khớp nếu j45/j46 = D5/D6 trên breadboard.
- HMC5883L: VCC→j53, GND→tn45, SCL→j55, SDA→j56 — đúng. Code `Wire.begin(D2=SDA, D1=SCL)`
  @0x1E — khớp nếu j55/j56 = D1/D2. **Chưa calibrate** (heading lệch trục x/y tùy hướng gắn).

### Code (`Heretic_C_UAV_Telemetry_ESP8266.ino`, 158 dòng)

- Format JSON khớp `TelemetryFeed`: `id/lat/lon/t` + optional `alt` (TinyGPS++ GPGGA) +
  `hdg` (atan2 y/x) — feed parse được. 1Hz, chỉ gửi khi fix + WiFi ✓.
- **Board sai kế hoạch**: sketch dùng **ESP8266 NodeMCU**, còn BOM chốt **ESP32 WROOM-32**
  (chạy được, nhưng code ESP32 trong `firmware/` phải viết lại cho ESP8266 nếu dùng sim này).
- `t` = GPS epoch (đúng), không cần NTP. `pitch` chưa gửi (optional, feed OK).

## Soldier node — NEO-6M + USB TTL (CH340G)

- **Đúng**: USB RXD → NEO TX (w7), USB TXD → NEO RX (w10) — cực chéo đúng.
- Power: NEO-6M VCC 5V từ USB rail (tp28), GND chung ✓. 9600 ✓.
- **Không có code** (đúng thiết kế — laptop đọc NMEA thẳng qua `read_soldier_gps()`).
  ✓ Mạch này chuẩn, chỉ thiếu kiểm chứng trên sim.

## Kết luận

| Node | Mạch | Code | Chạy được? |
|---|---|---|---|
| UAV ESP8266 | **ESP8266 + LED float, tụ lọc chưa nối** | ✓ khớp feed | ❌ (chưa nối ESP) |
| Soldier NEO-6M | ✓ đúng cực, đúng 9600 | (laptop đọc) | ✓ |

## Để chạy sim thật cần quyền

Auto-mode chặn 2 việc: (1) `npx @mokxi/cli` tải package, (2) sửa `~/.claude/.ckignore`
để unblock `node_modules/@mokxi/`. Muốn tớ chạy `mokxi run` 2 node thì cần cậu cho phép
một trong hai — đã hỏi ở chat.
