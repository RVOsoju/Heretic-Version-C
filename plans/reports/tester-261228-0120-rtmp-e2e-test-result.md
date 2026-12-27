# RTMP E2E test result — DJI Fly → MediaMTX → HUD (28/12/2026)

**Status: PASS — 7/7 tiêu chí** (theo `docs/rtmp-test-guide.md`)

| | |
|---|---|
| Ngày / giờ | 2026-12-28, phiên test ~01:00–01:16 (giờ máy; guide ghi "tối 17/12") |
| Laptop | Windows 11 Home Single Language (build 26300), RTX 3050 Laptop, CUDA, FP16 |
| Drone / RC | DJI Mini 2 + RC-N1 + iPhone (đặt dưới đất, không bay) |
| iPhone | IP `192.168.137.249` (join hotspot laptop) |
| Mạng | Windows Mobile Hotspot: SSID `heretic` / pass `heretic123`, laptop IP `192.168.137.1`; laptop vẫn nối Wi-Fi `HDC401` |
| MediaMTX | v1.22.1 windows-amd64; RTMP `:1935`, RTSP `:8554`; `record: true` (fmp4) |
| Nguồn DJI Fly | `rtmp://192.168.137.1:1935/live/stream` |
| HUD | `.venv\Scripts\python heretic_phase4_hud.py --source rtsp --source-url rtmp://127.0.0.1:1935/live/stream --fp16` (model mặc định `weights/yolo26s-military-6c-1280.pt`) |
| Recording | `mediamtx/mediamtx_v1.22.1_windows_amd64/recordings/live/stream/` (622,4 MB / 7 file `.mp4`, đã ignore trong git) |

## Đường dẫn stream & file (giữ nguyên)

| Mục | Giá trị |
|---|---|
| DJI Fly RTMP publish | `rtmp://192.168.137.1:1935/live/stream` |
| HUD đọc local (RTMP) | `rtmp://127.0.0.1:1935/live/stream` |
| Lệnh HUD | `.venv\Scripts\python heretic_phase4_hud.py --source rtsp --source-url rtmp://127.0.0.1:1935/live/stream --fp16` |
| MediaMTX path | `live/stream` |
| Cổng MediaMTX | RTMP `:1935`, RTSP `:8554` (test dùng RTMP) |
| RTSP local (MediaMTX) | `rtsp://127.0.0.1:8554/live/stream` (suy ra từ config, không dùng trong test) |
| MediaMTX config | `mediamtx/mediamtx_v1.22.1_windows_amd64/mediamtx.yml` (không đổi: `rtmp: true`, `rtmpAddress: :1935`, `rtspAddress: :8554`, path `live/stream` qua `all_others`, `record: true`, `recordFormat: fmp4`) |
| Recording path | `mediamtx/mediamtx_v1.22.1_windows_amd64/recordings/live/stream/` (`recordPath: ./recordings/%path/%Y-%m-%d_%H-%M-%S-%f_%z`) |

## Bảng tiêu chí

| # | Check | Kết quả | Bằng chứng |
|---|---|---|---|
| 1 | Console MediaMTX báo publishing `live/stream` | **PASS** | TCP `192.168.137.249:* → 192.168.137.1:1935` ESTABLISHED; recording liên tục; HUD nhận frame. (Console không capture ra file — verify gián tiếp qua kết nối + recording + HUD) |
| 2 | Video trên HUD sạch, không UI DJI Fly | **PASS** | User xác nhận: "Sạch, không UI" |
| 3 | `[FPS]` median ≥ 15 (AC8) | **PASS** | 112 mẫu `[FPS]`: **median 32,35** (min 0,3 – max 37,6). 108 mẫu ổn định (≥15): **median 32,65**, p10 22,1, p90 35,0. 4 mẫu <15 chỉ là transient lúc khởi động/reconnect: 9,2 / 14,0 / 5,8 / 0,3. Tham chiếu guide: 30,3 |
| 4 | `[MODE]` = `FULL` khi video sống | **PASS** | Log: `[MODE] - -> FULL`; khi cut link `FULL -> POS-ONLY`; khi start lại `POS-ONLY -> FULL` |
| 5 | Độ trễ ~1–2,5 s | **PASS** | User cảm nhận **~1–2 giây** (đúng thiết kế RTMP, chậm hơn AirPlay là bình thường) |
| 6 | Recording `.fmp4` xuất hiện trong `recordings/` | **PASS** | 7 file `.mp4` (fMP4) trong `recordings/live/stream/`, tổng 622,4 MB; 4 file có video, tổng ~12 phút 24 giây; ffmpeg decode 5 s video + audio: 0 lỗi. Chi tiết bên dưới |
| 7 | Cắt link → freeze + `MAT LIEN KET` + POS-ONLY; bật lại → FULL | **PASS** | User xác nhận cả 2 bước đạt. Log HUD: stop stream → FFmpeg read timeout ~4,03 s → `[MODE] FULL -> POS-ONLY` (banner `MAT LIEN KET`); start lại stream → `[MODE] POS-ONLY -> FULL`, FPS trở lại 36–37; stop cuối → `FULL -> POS-ONLY` |

## Báo kết quả (4 mục theo guide)

1. **Median `[FPS]`**: 32,35 FPS (toàn bộ 112 mẫu); 32,65 FPS nếu chỉ tính 108 mẫu ổn định ≥ 15.
   Trích log:
   ```text
   [MODE] - -> FULL
   [FPS] 9.2
   [FPS] 32.3
   [FPS] 33.8
   [FPS] 34.5
   ...
   [FPS] 35.0
   [WARN] Stream timeout triggered after 4034.189000 ms
   [MODE] FULL -> POS-ONLY
   [MODE] POS-ONLY -> FULL
   [FPS] 0.3
   [FPS] 36.9
   [FPS] 37.4
   [FPS] 37.2
   ...
   [MODE] FULL -> POS-ONLY
   ```
2. **Độ trễ thực tế**: ~1–2 giây (user cảm nhận), nằm trong khoảng thiết kế 1–2,5 s.
3. **Recording**: OK. 7 file trong
   `mediamtx/mediamtx_v1.22.1_windows_amd64/recordings/live/stream/` (tổng 622,4 MB).
   Video H.264 High **1920×1080 @ 29,97 fps**, audio AAC 48 kHz mono ~59 kbps; bitrate video ~4,3–7,5 Mbps tùy đoạn.
   `ffmpeg` decode thử 5 s video + audio: 0 lỗi (file fMP4 có cảnh báo DTS của null-muxer khi decode toàn bộ, không phải lỗi decode; rawvideo decode sạch).
4. **Chất lượng detection (sơ bộ)**: box **bám tốt, dính mục tiêu** (user xác nhận). Đây là cảm nhận sơ bộ, đo chính thức ở chuyến bay B1.

### Chi tiết recording

| File | Dung lượng | Duration | Ghi chú |
|---|---|---|---|
| `2026-12-28_01-00-57-489021_+0700.mp4` | 225,9 MB | 00:04:09.50 | 1920×1080, 29,97 fps, 7,5 Mbps + AAC |
| `2026-12-28_01-05-45-324482_+0700.mp4` | 292,6 MB | 00:05:53.78 | 1920×1080, 29,98 fps, 6,9 Mbps + AAC |
| `2026-12-28_01-12-01-073077_+0700.mp4` | ~0 MB | 00:00:00.04 | audio-only (publisher reconnect) |
| `2026-12-28_01-12-04-123670_+0700.mp4` | 1,6 MB | 00:00:02.70 | 1920×1080, 34 fps |
| `2026-12-28_01-12-06-581388_+0700.mp4` | 84,4 MB | 00:01:43.06 | 1920×1080, 29,94 fps |
| `2026-12-28_01-15-30-565657_+0700.mp4` | ~0 MB | 00:00:00.02 | audio-only (publisher reconnect) |
| `2026-12-28_01-15-32-834098_+0700.mp4` | 18,0 MB | 00:00:35.00 | 1920×1080, 29,96 fps |

Ghi chú: MediaMTX tạo segment mới mỗi lần publisher (DJI Fly) kết nối lại → có các file
0 MB/audio-only khi reconnect. File cuối bị dừng khi kết thúc test (stop stream).

## Vấn đề phát hiện & đã xử lý

- **HUD kẹt POS-ONLY sau khi DJI Fly start lại stream** (gặp ở lần test đầu):
  `cv2.VideoCapture` (FFmpeg/RTMP) không tự reconnect sau khi publisher đóng kết nối.
  → Đã sửa `tactical_video_source.py` (`Cv2Source`): nguồn `rtsp`/`rtmp` giữ capture sống,
  thử mở lại định kỳ (sau 0,3 s fail, mỗi 1 s; open timeout 10 s, read timeout 4 s) trong lúc
  HUD vẫn giữ freeze frame + POS-ONLY; stream trở lại → tự về `FULL`.
  Đã test synthetic stop/restart (PASS) và test live trên DJI Fly (PASS).
- **Regression check**: `test_degradation_modes.py` — toàn bộ PASS (file source vẫn
  FULL → POS-ONLY → LOCAL, không bị ảnh hưởng bởi reconnect của nguồn rtsp).
- **Stream thực tế từ DJI Fly là 1080p ~7 Mbps** (không phải 720p/1–2 Mbps như giả định
  trong tài liệu) — cần lưu ý cho B1 (băng thông, latency, FPS, dung lượng recording ~50 MB/phút).
- **Reconnect sau khi start lại stream** mất vài giây (FFmpeg probe lại ~5 s + thời gian
  publisher kết nối); stop → POS-ONLY đo được ~4 s (đạt yêu cầu ~5 s).
- Thay đổi chưa commit: `tactical_video_source.py`, `.gitignore` (ignore
  `mediamtx/**/recordings/`, `auto.crt`, `auto.key`), report này và link trong `docs/rtmp-test-guide.md`.

## Artifact

- Full HUD log phiên cuối: `C:\Users\kaoso\AppData\Local\Temp\opencode\heretic_hud_live.log`
  (log tạm trên máy; các trích đoạn quan trọng đã chép trong report này).
- Recording: `mediamtx/mediamtx_v1.22.1_windows_amd64/recordings/live/stream/`.

## Kết thúc thử nghiệm

Đã tắt MediaMTX và Mobile Hotspot sau khi ghi nhận kết quả; các đường dẫn stream / config
MediaMTX, firewall rule và recording được giữ nguyên cho lần test sau.
