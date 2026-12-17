# Network Setup — Hướng dẫn chi tiết từng bước (laptop + iPhone)

**Mục tiêu cuối:** HUD chạy trên laptop, nhận video từ iPhone qua **RTMP** (DJI Fly push →
MediaMTX trên laptop — đường CHÍNH từ 17/12; AirPlay/UxPlay = fallback), nhận vị trí đồng
đội (node 2) qua **UDP 8888** — tất cả trên 1 mạng WPA2 riêng.
Đây là critical path của demo — làm theo thứ tự các Part dưới, mỗi Part có
**điểm kiểm tra** (✓) trước khi sang Part kế.

**Part 0–5 chạy được KHÔNG cần drone.** Chân drone (Mini 2 → laptop) = **PART 7**,
làm khi drone về tay (W9).

**Thời lượng:** ~1.5–3h (gồm 30–90p build UxPlay + 30–60p bench).
**Sửa 19/11:** phone là iOS → AirPlay (không scrcp/adb); node 2 = iSH trên iPhone.
**Sửa 23/11:** app nhận AirPlay = **UxPlay** (build từ source qua MSYS2 — repo
AirPlayReceiver cũ đã gỡ; UxPlay KHÔNG có bản `.exe` tải sẵn, phải compile).
**Sửa 17/12:** MSDK app chết → video CHÍNH = **RTMP/MediaMTX** (§0.4; UxPlay/AirPlay hạ
xuống fallback); telemetry UAV = **ESP32+NEO-6M** (§7.5); app iOS local thay MSDK.

```
Mini 2 ──OcuSync 2.0 (RF riêng 2.4/5.8GHz, ~120ms)──► RC-N1 (controller, KO màn hình)
                                                          │ CÁP USB-C / Lightning
                                                          ▼
                                              iPhone (DJI Fly = màn hình phi công)
                                                          │ RTMP push (WiFi, mạng heretic)
                                                          ▼
                               laptop: MediaMTX → FFMPEG → HUD (YOLO)
                  [fallback: AirPlay → window UxPlay → mss capture]
iPhone (iSH) ──UDP 8888──► laptop: TelemetryFeed (chấm xanh trên minimap)
```

**Đọc sai-lạ-nhất thường gặp:** RC-N1 **không phát WiFi** và **không có màn hình**.
Video từ drone xuống iPhone bằng **cáp**, không bằng mạng. Nên "downlink drone"
không phải một link WiFi — nó là **cáp USB**. Hệ quả: toàn bộ Part 0–1 (hotspot,
AirPlay, UxPlay, iSH) **giữ nguyên**, chỉ thêm drone vào **đầu** chuỗi. Chi tiết
+ các bẫy: **PART 7**.

Tách băng tần (khi bay drone): **OcuSync ép 5.8GHz** trong DJI Fly
(Settings → Transmission) — lý do thật ở §7.1.

---

## PART 0 — Chuẩn bị laptop (RTMP §0.4 ~15 phút — CHÍNH; build UxPlay §0.2 30–90 phút — fallback)

### 0.1 Cập nhật code

Mở Terminal (PowerShell/cmd) ở thư mục repo:

```powershell
cd C:\duong\dan\den\Heretic Version C
git pull
```

**✓ Kiểm tra:** không có lỗi; các file `udp_position_sender.py`,
`udp_receive_counter.py`, `tactical_video_source.py`, `bench_window_capture.py`
có trong thư mục.

### 0.2 Build UxPlay (app nhận AirPlay trên Windows — FALLBACK từ 17/12; đường chính = RTMP §0.4)

UxPlay (`github.com/FDH2/UxPlay`) là server AirPlay 2 viết bằng C++. Trên Windows
phải **compile từ source** qua MSYS2 (MinGW-64) — releases GitHub chỉ có source
archive, **không có `.exe` build sẵn**. Làm 1 lần, ~30–90 phút.

**0.2.1 Cài MSYS2**

1. Tải + cài từ `https://www.msys2.org/` → nhận mặc định `C:\msys64`.
2. Start menu → mở **MSYS2 UCRT64** (terminal UCRT64).

**0.2.2 Cài dependencies (trong terminal UCRT64)**

```
pacman -Syu
```
(Nếu `pacman -Syu` yêu cầu **đóng mở lại terminal** → đóng tab UCRT64, mở lại,
rồi chạy tiếp 2 lệnh dưới.)

```
pacman -S --needed mingw-w64-ucrt-x86_64-gcc mingw-w64-ucrt-x86_64-cmake \
  mingw-w64-ucrt-x86_64-openssl mingw-w64-ucrt-x86_64-libplist \
  mingw-w64-ucrt-x86_64-gstreamer mingw-w64-ucrt-x86_64-gst-plugins-base \
  mingw-w64-ucrt-x86_64-pkg-config base-devel
pacman -S --needed mingw-w64-ucrt-x86_64-gst-libav \
  mingw-w64-ucrt-x86_64-gst-plugins-good mingw-w64-ucrt-x86_64-gst-plugins-bad
```
(Dòng 1 = deps để **compile**; dòng 2 = GStreamer plugins để **chạy** uxplay —
`libav` là bộ giải H.264, bắt buộc cho video AirPlay.)

**0.2.3 Clone + build**

```
pacman -S --needed git
git clone https://github.com/FDH2/UxPlay.git
cd UxPlay
export PKG_CONFIG_PATH=/ucrt64/lib/pkgconfig
cmake -B build -G "Unix Makefiles" -DCMAKE_BUILD_TYPE=RelWithDebInfo -DNO_X11_DEPS=ON
cmake --build build --parallel
```

**✓ Kiểm tra:** file `build/uxplay.exe` có trong thư mục `UxPlay\build\`
(không có dòng lỗi `error:`).

**0.2.4 Firewall + chạy UxPlay**

1. Trong **cùng terminal UCRT64** đó, chạy:
   ```
   build/uxplay
   ```
2. Windows hỏi firewall → bấm **Allow access** (Private networks). Nếu không hiện,
   tự mở: `Settings` → `Privacy & security` → `Windows Security` →
   `Firewall & network protection` → `Allow an app through firewall` →
   thêm `uxplay.exe` (đánh dấu Private). **UxPlay không hiện trên iPhone → 90% là firewall.**
3. **Để terminal UCRT64 này MỞ** — 1 **window UxPlay** sẽ hiện trên desktop.
   **Đừng bấm Alt-Enter** (sẽ fullscreen, gây khó capture).

**✓ Kiểm tra:** window UxPlay đang mở, terminal không báo lỗi.

### 0.3 Bật hotspot riêng

1. `Settings` → `Network & internet` → `Mobile hotspot`.
2. Bật `Mobile hotspot` = **On**.
3. Bấm `Edit` → đặt tên mạng: `heretic`, mật khẩu: `heretic123` (hoặc tự chọn).
4. Mở `cmd`, chạy:
   ```
   ipconfig
   ```
   Tìm mục `Wireless LAN adapter Local Area Connection*` → đọc dòng
   `IPv4 Address` — thường là **`192.168.137.1`**.

**✓ Kiểm tra:** **VIẾT CHỮA IP này ra giấy/note** — các Part sau dùng nó.
Nếu IP không phải 192.168.137.1 → thay mọi chỗ `192.168.137.1` trong doc
bằng IP thật của cậu.

---

### 0.4 MediaMTX — RTMP server (đường video CHÍNH, từ 17/12)

MSDK chết 17/12 → video đi **RTMP**: DJI Fly (iPhone) push → MediaMTX (laptop).
Frame **sạch, không UI DJI Fly**; MediaMTX **ghi hình ra đĩa** (bật `record: yes` trong
`mediamtx.yml` → file vào `recordings/`). Không cần build gì — chỉ tải exe.

> **Quy trình test từng bước (tối 17/12):** `docs/rtmp-test-guide.md` — checklist
> 7 mục + bảng lỗi + cách báo kết quả.

1. Tải MediaMTX: `github.com/bluenviron/mediamtx/releases` →
   `mediamtx-*-windows-amd64.zip` → giải nén → chạy `mediamtx.exe` → **Allow** khi
   firewall hỏi (RTMP mặc định :1935).
2. iPhone đã join mạng `heretic` (§0.3 hotspot hoặc router) → DJI Fly: `Transmission` →
   `Live Streaming Platforms` → **RTMP** → URL:
   `rtmp://<IP-laptop-trong-mạng-heretic>:1935/live/stream`
   (hotspot Windows = `192.168.137.1`; router = IP LAN của laptop).
3. HUD đọc stream (MediaMTX chạy trên chính laptop → đọc qua 127.0.0.1):

```powershell
.venv\Scripts\python heretic_phase4_hud.py --source rtsp --source-url rtmp://127.0.0.1:1935/live/stream --fp16
```

   (`rtsp` kind = FFMPEG + buffer 1 — `rtmp://` chạy thẳng, **không cần code mới**.)

**✓ Kiểm tra:** video lên HUD + `[FPS]` ≥15 (AC8).

**Lưu ý:** trễ RTMP ~1–2.5s (vs AirPlay ~0.4–0.7s, §7.4) — đủ cho gater/follow variant B.
Chất lượng ~720p @ 1–2 Mbps (live view OcuSync vốn 720p/30fps — spec Mini 2) → đo thực
tử ở chuyến bay B1. DJI Fly có thể cảnh báo cần internet — custom RTMP LAN thường vẫn
chạy; nếu không → tắt Wi-Fi Assist (§7.2) hoặc thử IP LAN của router.

## PART 1 — Chuẩn bị iPhone (15 phút)

### 1.1 Giữ màn hình luôn sáng

`Settings` → `Display & Brightness` → `Auto-Lock` → chọn **Never**.

### 1.2 Kết nối iPhone vào hotspot

`Settings` → `Wi-Fi` → chọn mạng **`heretic`** → nhập mật khẩu.

### 1.3 Cài iSH (terminal Linux trên iOS — chạy node 2)

1. Mở **App Store** → tìm **`iSH`** → `Get` (miễn phí).
2. Mở iSH → hỏi chọn hệ điều hành → chọn **Alpine Linux** → `OK`.
   Lần đầu cài ~1–2 phút, chờ tới khi hiện dòng lệnh `~ #`.
3. Gõ lệnh (chờ ~1–2 phút):
   ```
   apk add python3 curl
   ```

**✓ Kiểm tra:** sau lệnh trên, gõ `python3 --version` → hiện phiên bản Python.

### 1.4 Test AirPlay mirror

1. Trên iPhone: vuốt từ **góc trên-phải** xuống → mở **Control Center**.
2. Bấm icon **Screen Mirroring** (2 hình chữ nhật chồng nhau) — KHÔNG cần giữ.
3. Chọn **tên laptop** (dòng UxPlay) trong danh sách.
4. Window UxPlay trên laptop **phải hiện màn hình iPhone**.
5. Test: mở bất kỳ video nào trên iPhone → play full-screen →
   nhìn window trên laptop: **ổn định, không giật** (~30fps).

**✓ Kiểm tra:** window laptop hiện đúng màn iPhone, video chạy mượt.
(Nếu không thấy laptop trong danh sách → iPhone và laptop phải cùng 1 WiFi.)

---

## PART 2 — Node 2: chuyển 2 file + chạy sender (10 phút)

### 2.1 Laptop: bật file server (để iPhone tải 2 file)

Mở terminal ở thư mục repo (cùng chỗ Part 0.1), chạy:

```powershell
.venv\Scripts\python -m http.server 8000
```

**Để terminal này MỞ** (nó serve file cho iPhone qua hotspot).

### 2.2 iPhone (trong iSH): tải 2 file

Gõ 2 lệnh sau trong iSH (thay IP nếu Part 0.3 không phải 192.168.137.1):

```
curl -o udp_position_sender.py http://192.168.137.1:8000/udp_position_sender.py
curl -o tactical_telemetry_feed.py http://192.168.137.1:8000/tactical_telemetry_feed.py
```

**✓ Kiểm tra:** gõ `ls` → thấy 2 file trên.

### 2.3 iPhone (trong iSH): chạy sender

```
python3 udp_position_sender.py --target 192.168.137.1 --id ally-1
```

Chờ ~10s (iSH là emulator, Python khởi động chậm) → **phải hiện dòng mỗi 1 giây**:

```
[NODE] ally-1: phat 1/1s -> 192.168.137.1:8888 (bat dau 20m, 1.4 m/s, huong 90 do)
[   0.0s] ally-1 21.033320 105.733300
[   1.0s] ally-1 21.033320 105.733316
```

**✓ Kiểm tra:** dòng in ra mỗi giây. **Để iSH chạy nền** — cậu có thể
vuốt sang app khác, iSH vẫn phát tiếp.

---

## PART 3 — Smoke test: chấm xanh hiện trên HUD (5 phút)

Trên laptop (terminal ở thư mục repo):

```powershell
.venv\Scripts\python heretic_phase4_hud.py --telemetry
```

**✓ Kiểm tra (cả 3):**
1. Console hiện `[TELEMETRY] Dang nghe tin hieu GPS UDP port 8888`
2. Trên minimap HUD: **chấm xanh (ally)** hiện ở phía Bắc tâm (~20m)
3. Chấm xanh **di chuyển dần về Đông** (sim đi 1.4 m/s, hướng 90°)

Bấm `q` để thoát HUD. Nếu không có chấm xanh → xem bảng Troubleshooting cuối doc.

---

## PART 4 — Bench chất lượng mạng W5d5 (45–60 phút)

**Điều kiện đúng demo:** iPhone play clip full-screen + AirPlay + iSH sender
chạy **đồng thời**.

### 4.1 Chuẩn bị clip trên iPhone

- Clip bất kỳ, **có đồng hồ/giây rõ** trên màn là tốt nhất (để đo latency).
- Clip K2 trên laptop → gửi sang iPhone (OneDrive / email / Bluetooth).
- Mở clip, **play full-screen**, để AirPlay mirror bật.

### 4.2 Đo FPS capture (laptop)

**Đóng HUD trước** (nếu đang mở) — bench chạy độc lập.

```powershell
.venv\Scripts\python bench_window_capture.py --title UxPlay --duration 30
```
(Nếu báo "khong tim thay window" → chạy
`.venv\Scripts\python bench_window_capture.py --list` để xem title thật của
window UxPlay, rồi thay `--title` bằng đúng substring đó.)

**Kết quả mong đợi:**

```
[BENCH] capture window chua 'UxPlay' trong 30s...
  t=  3.1s fps= 29.3
  ...
[BENCH] 870 khung / 30.0s = 29.0fps (ngưỡng ≥15), kich thuoc 1280x720
[BENCH] DONE
```

**✓ Đạt:** fps trung bình **≥15** và các mốc 3s không tụt sâu.

### 4.3 Đo packet loss UDP (laptop)

Vẫn giữ: clip đang play + AirPlay + iSH sender chạy. Chạy thêm:

```powershell
.venv\Scripts\python udp_receive_counter.py --duration 30
```

**✓ Đạt:** `packet loss 0.0%` (hoặc ≤ ~5% — gửi số thật cho tớ).

### 4.4 Ước lượng latency video (bằng mắt, ~1 phút)

Clip có đồng hồ: nhìn thời điểm kim giây chuyển trong clip vs thời điểm thấy
trên window UxPlay → ước lượng trễ.

**✓ Đạt:** **< 0.8s** (AirPlay chậm hơn scrcp, ngưỡng đã nới).

### 4.5 Chạy 30 phút không drop

Để **tất cả** (clip + AirPlay + iSH sender) chạy liên tục 30 phút:

```powershell
.venv\Scripts\python bench_window_capture.py --title UxPlay --duration 1800
```

**✓ Đạt:** không có lúc window đen/drop client, fps không tụt về 0.

---

## PART 5 — Link-loss drill — AC5 (10 phút)

### 5.1 Mất link UDP (node 2)

1. Laptop: chạy HUD `heretic_phase4_hud.py --telemetry`, chấm xanh hiện.
2. iPhone: vuốt lên giữa màn (app switcher) → **vuốt iSH RA NGOÀI** (kill sender).
3. **Quan sát HUD:** chấm xanh phải **biến mất sau ~5s**, HUD **không crash**,
   video + box detect vẫn chạy.
4. Mở iSH lại → chạy lại lệnh Part 2.3 → chấm xanh **quay lại trong ~1s**.

### 5.2 Mất link video (AirPlay)

1. Laptop: chạy `heretic_phase4_hud.py --source window --source-url UxPlay`
   (iPhone đang mirror clip).
2. iPhone: **tắt Wi-Fi** (Control Center → icon WiFi).
3. **Quan sát HUD:** phải **đơ tại frame cuối, không crash**
   (banner "MẤT LIÊN KẾT" sẽ có ở W8 — hiện tại chưa).
4. Bật lại Wi-Fi → video quay lại.

**✓ AC5 đạt khi cả 5.1 + 5.2 đúng như mô tả.**

---

## PART 6 — Gửi số liệu cho tớ

Gửi 5 con số (chụp màn hình console cũng được):

1. **FPS bench 30s** (Part 4.2)
2. **Packet loss %** (Part 4.3)
3. **Latency ước lượng** (Part 4.4)
4. **30 phút:** có drop không? fps có tụt không?
5. **Drill:** chấm mất sau bao nhiêu giây? (Part 5.1)

→ Tớ đóng AC5 + update plan/PDR/report. Sau đó sang W6d3: tune 360P + đo fps.

---

## PART 7 — Chân drone: Mini 2 → iPhone → laptop (W9, cần drone trong tay)

> Trạng thái: **chưa verify trên thiết bị thật** — Mini 2 vừa về, chưa bay lần nào.
> Mọi mục đánh dấu `⚠ verify` phải kiểm tra thực tế trước khi tin.
>
> **17/12:** đường video chính = **RTMP** (§0.4) — frame sạch, không UI → **D2** (ẩn
> UI/crop) và bẫy mirror **§7.3** chỉ còn relevance khi quay lại AirPlay fallback.

### 7.1 Băng tần — lý do thật phải ép OcuSync 5.8GHz

- OcuSync 2.0 là **RF riêng** giữa drone và RC-N1 → **không đi qua WiFi của laptop**,
  nên **không tranh packet** với UDP 8888 hay AirPlay.
- **Nhưng** nếu OcuSync rơi xuống **2.4GHz** thì nó **tranh phổ** với hotspot 2.4GHz
  của laptop (cùng dải, cùng không gian) → giật video. Đây là lý do thật, không phải
  "tranh IP".
- DJI Fly → `Settings` → `Transmission` → chọn **5.8GHz** (cố định, không để Auto).
- Vẫn giật → tắt hotspot 2.4GHz, dùng router 5GHz riêng (cùng SSID `heretic`, WPA2).

### 7.2 Việc PHẢI verify khi bay lần đầu

| # | Câu hỏi | Cách test | Nếu FAIL |
|---|---------|-----------|----------|
| D1 ⚠ verify | iPhone **giữ WiFi khi đang cắm cáp vào RC-N1** không? (AirPlay còn sống?) | Bật drone + nối iPhone vào RC-N1, thấy hình trong DJI Fly → mở Control Center → Screen Mirroring → chọn laptop | Mirror **trước** khi cắm cable; hoặc iPhone thứ 2 chạy iSH + mirror riêng |
| D2 ⚠ verify | DJI Fly có **chế độ ẩn UI / full-screen** không? | Tìm nút che HUD-overlays khi xem live view | Không có → phải **crop** vùng video trong window UxPlay (ghim toạ độ crop 1 lần) |
| D3 ⚠ verify | First khớp **cáp iPhone ↔ RC-N1** chưa (Lightning vs USB-C)? | Nhìn chân cổng trên RC-N1 + cổng iPhone | RC-N1 bán kèm 2 loại cable; thiếu 1 loại là bó tay tại hiện trường → mang dư cả 2 |
| D4 | **Latency cả chuỗi** (bảng 7.4) | Đo như Part 4.4 nhưng dùng live view + đồng hồ trong DJI Fly | Nếu >1.5s: hạ chất lượng live view trong DJI Fly (720p, không 4K) |
| D5 | **Pin iPhone** khi chạy đồng thời DJI Fly + AirPlay + iSH | Bay 1 phi vụ ~20 phút, đọc % pin lúc đầu/cuối | Power bank + cable dài; hoặc bỏ iSH (dùng node ESP32 riêng — xem 7.5) |

**Rủi ro hiện trường thêm:**
- Hotspot Windows **không có internet** → iPhone có thể báo "no internet" và tự rơi
  sang 4G/5G → mất đường vào UxPlay. Tắt **Wi-Fi Assist**
  (`Settings` → `Mobile Service` → kéo xuống cuối → **Wi-Fi Assist: OFF**) trước khi bay.
- Phi công (cầm RC-N1) và người vận hành laptop (nhìn HUD) là **2 người khác nhau**
  → chuẩn bị 1 người, đừng tính 1 mình một lúc vừa bay vừa canh banner cảnh báo.

### 7.3 Pixel geometry — cái bẫy của geolocation (`tactical_geolocation.py`)

`pixel_to_ground()` giả định pixel nằm **trong khung hình có FOV đã biết**. Nhưng YOLO
thấy **window UxPlay**, không phải camera:

- DJI Fly **vẽ UI đè lên video** (telemetry, nút, thanh pin) → những pixel đó
  **không** phải ảnh camera.
- Video có thể bị **scale / letterbox** khi vào window mirror.
- Nếu `--cam-fov` là FOV camera thật nhưng pixel lại là toạ độ window →
  **distance sai hệ thống** (không phải noise, mà lệch một hướng cố định).

**Xử lý — chọn 1:**
1. DJI Fly full-screen (nếu D2 OK) + crop đúng vùng video → `--cam-fov` = FOV thật,
   frame = vùng đã crop. Sạch nhất.
2. **Hiệu chuẩn B1 qua đường mirror**: bay 30m, đặt 2 marker cách nhau đúng 10m
   theo trục ngang, **đếm pixel trên window UxPlay của laptop** → suy ra `f_px` và
   FOV hiệu dụng.

> **Sửa cách làm B1:** phải đo FOV **qua đường mirror** (đếm pixel trên laptop),
> **KHÔNG** đếm trong app DJI Fly trên điện thoại. Nếu không, `NOMINAL_FOV_DEG` sẽ
> không khớp với pixel mà `pixel_to_ground()` nhận → số đẹp nhưng sai.

> **Ghi rõ khi đo (thêm 04/12, từ review):** spec camera thường công bố **FOV chéo
> (diagonal)**, còn `focal_px()` giả định **FOV ngang (horizontal)**. Lấy nhầm số chéo
> → `f_px` lớn hơn thực → `alpha` nhỏ hơn → **mọi khoảng cách đều thiếu**, lệch hệ thống
> chứ không phải noise. Ghi kèm vào biên bản B1: **(1)** ngang hay chéo, **(2)** độ phân
> giải clip thật, **(3)** kích thước window UxPlay trên laptop — vì `f_px` tính theo pixel
> của **window**, không phải của cảm biến.

### 7.4 Latency — ngân sách (ước tính, **chưa đo**)

| Chặng | Ước tính |
|---|---|
| OcuSync 2.0 (spec DJI) | ~120 ms |
| DJI Fly decode + render | ~50–100 ms |
| iOS screen encode + AirPlay | ~150–300 ms |
| UxPlay decode + mss capture | ~50–150 ms |
| YOLO (đã đo trên laptop) | ~30–65 ms |
| **Tổng** | **~0.4–0.7 s** |

Detect + warn thì ~0.5s chấp nhận được. Ngưỡng **<0.8s** ở Part 4.4 là cho **chân
clip** (AirPlay + clip có sẵn trong máy) — chân drone **chưa từng đo**, coi như D4.

### 7.5 Telemetry UAV — chân chưa có đường ⚠ QUYẾT ĐỊNH MỞ

**AirPlay chỉ mang VIDEO.** Node `uav` (lat/lon/alt trên UDP 8888) **không** đi được
qua đường này. Ba phương án:

| | Phương án | Pros | Cons |
|---|---|---|---|
| **T1** | `udp_position_sender.py` chạy trên laptop (`--id uav`) | 0đ, 0 phút, code đã có; đủ cho demo + slides | **Giả** — không phải GPS thật; phải ghi rõ trong báo cáo/bảo vệ |
| **T2** | ESP32 + NEO-6M gắn lên Mini 2 (`hardware-bom.md` §3) | GPS + alt **thật**, đúng kiến trúc đề xuất | +25g → **Mini 2 vượt 250g → phải đăng ký**; phải tìm nguồn 5V + điểm bắt vít trên khung Mini 2 (khó, khung rất nhỏ); W8 mới có linh kiện |
| **T3** | Đọc telemetry **từ hình** (OCR vùng số trên DJI Fly trong window UxPlay) | 0đ, dữ liệu **thật** | Fragile (đổi font/nền là hỏng); OCR ~1Hz nên không ảnh hưởng FPS; **chưa ai làm** |

**→ CHỌN T2 (user, 04/12):** GPS thật, đúng kiến trúc đề xuất. Hệ quả đã nhận:
**+25 g → Mini 2 vượt 250 g → phải đăng ký bay.** Blocker nguồn đã chốt 17/12 (user):
**pin/nguồn RIÊNG cho node flycam** — LiPo 1S + TP4056 + MT3608 (bom #11/§3), không
chạm pack 7,2 V → giữ bảo hành; node lính lấy 5 V từ USB laptop (bom §4).
**Linh kiện chưa về** (user đặt 04/12) → đây là việc W8, không block W7 (W7 chạy sim +
T1 tạm khi demo trong nhà).

> **Cập nhật 17/12:** app MSDK chết (crash/kết nối + telemetry rỗng sau 2 ngày test)
> → **T2 (ESP32+NEO-6M) là nguồn GPS UAV CHÍNH** (hết vai "dự phòng"). Node ally/soldier:
> app iOS local CoreLocation-only (giữ repo + CI + Sideloadly, bỏ MSDK) khi cần GPS thật;
> iSH giữ làm fallback/sim. Chi tiết:
> `plans/reports/pm-261217-1000-msdk-retirement-and-replacement.md`.

**Lưu ý khi triển khai T2:** ESP32 phải join hotspot `heretic` (2,4 GHz). OcuSync ép
5,8 GHz (§7.1) nên hết tranh băng, nhưng đây là **client WiFi thứ 3** cùng lúc với
iPhone + laptop → kiểm tra hotspot Windows giữ nổi 3 client khi bay (Part 4.5).

### 7.6 MAVLink / QGroundControl: DEAD END cho Mini 2

- DJI **không dùng MAVLink** — MAVLink Inspector ghi rõ: *"DJI aircraft do not use
  MAVLink and are not supported."*
- **DJI Mobile SDK không hỗ trợ Mini 2** (v4/v5 chỉ Mavic / Air / Matrice / Enterprise;
  đến cả Air 3 còn thiếu).
- Thuật ngữ "DJI Virtual Port" trong blind-spot register **không có trong tài liệu
  DJI**; thứ gần nhất là *Virtual Stick API* của Mobile SDK — cũng không áp dụng cho
  Mini 2.
- Ngoại lệ duy nhất: **Litchi** hỗ trợ Mini 2 (qua partnership, không phải SDK công
  khai). Nếu cần waypoint thật thì đó là đường duy nhất để thử — nhưng **không lập
  trình được** và chưa ai trong nhóm biết dùng.

→ **Hệ quả:** variant A (upload mission tự động từ HUD) **KHÔNG khả thi** với Mini 2.
W7 chỉ làm **variant B** (vẽ route gợi ý trên minimap + console + HUD chỉ hướng/khoảng
cách cho phi công **bay tay**). Đây là điều plan đã "build trước" — nên không đổi code,
chỉ **đóng B2**.

### 7.7 Thứ tự làm khi bay lần đầu

1. **D1** (WiFi + AirPlay khi cắm cable) — gate tiên quyết; fail là đổi kiến trúc.
2. **D2 + 7.3** (full-screen / crop) — quyết định frame nào đưa vào YOLO.
3. Bay đo **B1 qua đường mirror** (7.3 cách 2) → ghi FOV/alt/pitch thật vào
   `NOMINAL_*` của `tactical_geolocation.py` + `--cam-fov`.
4. **D4** (latency) + **D5** (pin).
5. Chốt **T1/T2/T3** cho telemetry UAV (7.5).

---

## Troubleshooting

| Triệu chứng | Nguyên nhân → xử lý |
|-------------|---------------------|
| Không thấy laptop trong danh sách AirPlay | iPhone + laptop khác mạng / UxPlay chưa chạy / firewall chặn → iPhone join hotspot `heretic`, mở lại `build/uxplay`, cho phép `uxplay.exe` qua firewall (Part 0.2.4) |
| Window UxPlay đen/đơ | iPhone khóa màn → Part 1.1 (Auto-Lock: Never) |
| `apk add` trong iSH lỗi/không lên | Mạng iSH chưa sẵn → đóng mở iSH lại; vẫn lỗi → kiểm tra iPhone đã join hotspot |
| `curl` trong iSH không tải được file | Part 2.1 chưa chạy / sai IP → kiểm tra `python -m http.server 8000` đang mở, thay IP đúng |
| HUD không có chấm xanh | sender sai `--target` / firewall laptop chặn port 8888 → chạy lại Part 2.3 với IP đúng; tắt tạm Windows Firewall test |
| `bench_window_capture.py` báo "khong tim thay window" | UxPlay chưa mở / title sai → mở `build/uxplay`, chạy `--list` để xem title thật rồi thay `--title` |
| Hotspot drop client khi chạy 30 phút | Giới hạn hotspot Windows → dùng router cũ làm AP 5GHz (settings WPA2, cùng tên `heretic`) |
| Video drone giật khi bay thật (W9) | OcuSync đang 2.4GHz **tranh phổ** với hotspot 2.4GHz (không tranh IP) → ép 5.8GHz trong DJI Fly, xem §7.1 |
| iPhone mất AirPlay ngay khi cắm cable vào RC-N1 | iOS có thể ưu tiên USB accessory → §7.2 D1; mirror trước khi cắm, hoặc iPhone thứ 2 |
| iPhone tự rơi sang 4G/5G khi bay | Hotspot không có internet → tắt **Wi-Fi Assist** trước khi bay (§7.2) |
| Distance trên HUD sai **một hướng cố định** (không phải nhiễu) khi bay drone | Pixel là toạ độ **window UxPlay** chứ không phải camera → §7.3; phải đo FOV qua đường mirror |
| Muốn HUD tự bay theo route (variant A) | **Không được** — DJI không dùng MAVLink, Mobile SDK không hỗ trợ Mini 2 (§7.6) → chỉ variant B (bay tay) |
| DJI Fly RTMP không kết nối được | MediaMTX chưa chạy / firewall chặn :1935 / sai IP → chạy `mediamtx.exe`, Allow firewall, đúng IP laptop trong mạng `heretic` (§0.4) |
