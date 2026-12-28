# Hướng dẫn test RTMP — DJI Fly → MediaMTX → HUD (laptop)

> Test tối 17/12 (W9d4). Mục tiêu: xác nhận **đường video RTMP chạy được end-to-end**
> trước khi tính chuyện lắp phần cứng (ESP32/app local chưa build). Chi tiết + bối
> cảnh: `network-setup.md` §0.3–0.4. Tổng thời gian ~20–30 phút.
> **Drone đặt dưới đất là được** — chỉ cần bật máy lên để OcuSync + DJI Fly kết nối,
> không cần bay thật tối nay.

## Tiêu chí thành công

| # | Check               | Expect                                                                                                                                        |
| - | ------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| 1 | Console MediaMTX    | current `... is publishing to "live/stream"` khi DJI Fly bấm start                                                                         |
| 2 | Video trên HUD     | lên hình, **sạch, không UI DJI Fly** (điểm cộng của RTMP so với AirPlay)                                                       |
| 3 | `[FPS]` trong log | median **≥15** (AC8; tham khảo: FP16 đo 17/12 = median 30,3)                                                                         |
| 4 | `[MODE]`          | `FULL` khi video sống                                                                                                                      |
| 5 | Độ trễ           | ~1–2,5 s (chậm hơn AirPlay ~0,4–0,7 s — **đúng thiết kế, không phải bug**)                                                   |
| 6 | Recording           | file `.fmp4` xuất hiện trong `recordings/` (nếu bật `record: yes`)                                                                  |
| 7 | Cắt link           | stop stream DJI Fly → trong ~5 s HUD freeze frame cuối + banner **MAT LIEN KET** + `[MODE] FULL -> POS-ONLY`; bật lại → `FULL` |

## Chuẩn bị (~5 phút, làm trước khi bật drone)

- Laptop Windows + iPhone (DJI Fly đã cài) + RC-N1 + Mini 2 (pin đủ).
- Tải MediaMTX: `github.com/bluenviron/mediamtx/releases` → file
  `mediamtx-*-windows-amd64.zip` → giải nén vào **thư mục nào chứa `recordings/`
  mình muốn giữ** (ví dụ `C:\heretic\mediamtx\`) — recording ghi tương đối cwd đó.
- Mở `mediamtx.yml` → kiểm tra `record: yes` (bản mới mặc định bật; không có thì thêm).

## Các bước

### 1. Hotspot laptop — mạng `heretic` (2 phút, `network-setup.md` §0.3)

1. `Settings` → `Network & internet` → `Mobile hotspot` → **On**.
2. `Edit` → tên mạng `heretic`, mật khẩu `heretic123`.
3. `cmd` → `ipconfig` → tìm `Wireless LAN adapter Local Area Connection*` → ghi lại
   **IPv4 Address** (thường là `192.168.137.1`).

### 2. iPhone join mạng (1 phút)

`Settings` → `Wi-Fi` → chọn **`heretic`** → nhập mật khẩu.
(Không cần tắt 4G/cellular — DJI Fly vẫn dùng Wi-Fi này để push RTMP.)

### 3. Chạy MediaMTX (1 phút)

Double-click `mediamtx.exe` → firewall hỏi → **Allow** (private network).
**Để nguyên console đó mở** — verify mục 1 đọc từ đó.

### 4. DJI Fly → RTMP (3 phút)

Bật RC-N1 + drone → DJI Fly vào live view → `Transmission` →
`Live Streaming Platforms` → **RTMP** → URL:

```
rtmp://192.168.137.1:1935/live/stream
```

(IP ở bước 1 nếu khác thì thay.) → Start stream. Console MediaMTX phải hiện
`is publishing to "live/stream"`.

### 5. Chạy HUD (2 phút)

```powershell
cd "<repo>"
.venv\Scripts\python heretic_phase4_hud.py --source rtsp --source-url rtmp://127.0.0.1:1935/live/stream --fp16
```

MediaMTX chạy trên chính laptop → HUD đọc qua `127.0.0.1`. Đối chiếu mục 2–5
bảng tiêu chí. Tối nay **không cần** `--telemetry`/ESP32 — feed rỗng thì
video-EOF vẫn cho POS-ONLY (logic `link_ok = feed is None or ...`).

### 6. Cắt link (2 phút)

Stop stream trong DJI Fly (hoặc tắt Wi-Fi iPhone) → đợi ~5 s: HUD **freeze frame
cuối** + banner `MAT LIEN KET` + log `[MODE] FULL -> POS-ONLY`. Start lại stream →
`[MODE] POS-ONLY -> FULL`. Đây chính là path degradation W8d2 đã test — giờ xác
nhận nó hoạt động với nguồn RTMP thật.

### 7. Recording (1 phút, optional)

Stop stream gọn (Quit DJI Fly) → kiểm tra `recordings/live/stream/*.fmp4` trong
thư mục chạy mediamtx → mở bằng VLC nghe nhìn được = OK.

## Lỗi — xử trí

| Triệu chứng                              | Nguyên nhân / cách xử                                                                                                                                     |
| ------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| DJI Fly báo không kết nối được RTMP | `mediamtx.exe` chưa chạy / firewall chặn :1935 / sai IP → check lại IP bước 1 + bấm Allow                                                           |
| DJI Fly báo cần internet                 | Tắt Wi-Fi Assist (§7.2) hoặc thử IP LAN của router; custom RTMP LAN thường vẫn chạy (~85%)                                                           |
| MediaMTX connected nhưng HUD đen         | Sai URL → đúng `rtmp://127.0.0.1:1935/live/stream`; kill HUD chạy lại. Vẫn đen → fallback `--source window` (UxPlay) + báo lại để debug codec |
| Video giật/lag từng nhịp                | OcuSync rơi xuống 2.4 GHz tranh phổ với hotspot → ép 5,8 GHz trong DJI Fly (§7.1)                                                                      |
| Mobile hotspot không bật được         | Adapter Wi-Fi không cho hostmode → dùng router cũ phát SSID `heretic` (WPA2) thay thế, IP = LAN của laptop                                           |
| `[FPS]` < 15                             | Quên `--fp16`; mở Task Manager check GPU. Số tham chiếu: FP16 median 30,3 @1280                                                                         |

## Báo kết quả

Gửi lại: (1) median `[FPS]` vài dòng log, (2) độ trễ thực tế ~bao nhiêu giây,
(3) recording OK/không, (4) cảm nhận chất lượng detection (box có dính mục tiêu
không — đây là số sơ bộ, đo chính thức ở chuyến bay B1).

## Kết quả test (28/12/2026)

**PASS 7/7** — chi tiết + số liệu: `plans/reports/tester-261228-0120-rtmp-e2e-test-result.md`.
Lưu ý: cần auto-reconnect cho nguồn RTMP trong `tactical_video_source.py` (FFmpeg/OpenCV
không tự nối lại → HUD kẹt POS-ONLY khi DJI Fly start lại stream) — đã sửa và test.

## Control Panel (thay terminal, từ 28/12)

`rtmp_control_panel.py` (Tkinter) gom 3 việc trên thành 1 app: tab **1. MediaMTX**
(bật/tắt `mediamtx.exe`), tab **2. DJI Fly** (nhập IP → sinh URL `rtmp://IP:1935/live/stream`
copy-paste), tab **3. HUD** (chọn URL pull + cờ `--fp16`/`--geo`/`--cam-*`, parse stdout
`[FPS]`/`[MODE]`/`[GEO]` → FPS median/min/max tự đo), tab **4. Probe** (đo FPS/res/bitrate
thô qua `Cv2Source`, không cần YOLO). Chạy: `python rtmp_control_panel.py`.

## Tiếp theo (sau khi RTMP ✓)

1. **Bay B1**: đo FOV ngang + alt + gimbal pitch (30 m, 2 marker cách 10 m) +
   chất lượng detection RTMP @720p.
2. **ESP32 firmware** (`hardware-bom.md` §5) — viết khi mạch về.
3. **Field test W9** — 5 kịch bản theo `docs/field-test-checklist.md` (sẽ viết).
