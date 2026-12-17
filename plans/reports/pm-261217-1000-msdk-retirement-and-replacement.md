# MSDK retirement — video RTMP + telemetry ESP32/app local (17/12)

> Decision report. Plan bị supersede: `plans/261210-1642-msdk-ios-telemetry-app/`.
> Chi tiết kỹ thuật đường truyền: `docs/network-setup.md` §0.4 + §7.5.

## Sự việc

App MSDK V4 (repo public + CI xanh + sideload iPhone 7 Plus OK) test **2 ngày từ tối 15/12**:
**crash / không kết nối được** + **kết nối được nhưng telemetry rỗng** (user xác nhận 17/12).
Giai đoạn build/sideload KHÔNG lỗi — lỗi runtime. → MSDK V4 4.16.2 (đóng băng 2022) coi như
hết khả thi với Mini 2. Ghi chú: `network-setup.md` §7.6 từng nghi "Mobile SDK không hỗ trợ
Mini 2" — nay được xác nhận một phần.

## Quyết định (user 17/12)

| Hạng mục | Phương án | Ghi chú |
|---|---|---|
| **Video** | **RTMP + MediaMTX** (DJI Fly → laptop) | 0đ, **0 code mới** — `--source rtsp --source-url rtmp://...`; frame sạch không UI; MediaMTX ghi hình ra đĩa; trễ ~1–2.5s |
| Video fallback | AirPlay + UxPlay (`window` kind) | Giữ nguyên: code + bench script + PART 0–2 doc còn hiệu lực |
| Video loại | HDMI capture card | ~300–600k (Lightning AV adapter + card — phá luật 0đ) + RC-N1 không có HDMI + vẫn mirror → dính UI |
| **Telemetry node `uav`** | **ESP32 + NEO-6M** = T2 | T2 đã chốt 04/12 (§7.5) — nay thành phương án CHÍNH (trước đây "dự phòng" vì MSDK còn sống); linh kiện đặt 04/12 |
| **Telemetry ally/soldier** | **App local** — CoreLocation-only, bỏ MSDK | GPS thật của phone; giữ repo iOS + CI + Sideloadly, chỉ bỏ dependency MSDK; iSH node-2 = fallback/sim |

## Facts đã verify 17/12 (search + code)

- **Mini 2 RTMP ✓** — DJI Fly → `Transmission` → `Live Streaming Platforms` → `RTMP` (hướng
  dẫn chính hãng; danh sách hỗ trợ có "DJI Mini and Mini 2").
- **Trần chung mọi đường video**: OcuSync live view = **720p/30fps, ~200ms** (spec DJI
  Mini 2) — cả RTMP lẫn AirPlay/capture card đều bắt đầu từ tín hiệu này.
- RTMP trên iOS ≈ **1–2 Mbps** (nguồn Terasor) — cần đo thực tế; pipeline từng test 360P
  (P 0.74 / R 0.79) → 720p@~1.5Mbps là đủ cho detection.
- **0 code**: `rtsp` kind = `cv2.VideoCapture(url, CAP_FFMPEG)` + buffer 1
  (`tactical_video_source.py:27-31`) → `rtmp://` chạy thẳng.
- **friend/foe sống sót không cần app**: `is_friendly_by_gps` skip node `uav`
  (`tactical_telemetry_feed.py:129`) — chỉ cần soldier GPS + ally node (iSH còn chạy được).
- RC-N1 **không HDMI** (spec DJI) → capture card chỉ đi qua iPhone.

## Hệ quả phụ của RTMP (có lợi)

- Frame **sạch, không UI DJI Fly** → bẫy mirror-pixel **§7.3** (YOLO thấy window UxPlay)
  biến mất ở đường chính; **D2** (ẩn UI/crop) chỉ còn relevance khi quay lại AirPlay.
- **MediaMTX record** → footage field test tự động vào `recordings/`.
- App MSDK từng **đánh trận với DJI Fly** qua RC-N1 (constraint "không chạy đồng thời") —
  app local CoreLocation-only độc lập hoàn toàn, hết conflict.
- Đổi lấy: **latency 1–2.5s** (vs AirPlay ~0.4–0.7s, §7.4). Không hại gater (khoảng cách
  đổi chậm); follow variant B = phi công bay tay → HUD chỉ hướng trễ ~2s chấp nhận được.

## Telemetry sau khi MSDK chết

- Mất node `uav` → `--geo` OFF: khoảng cách = pixel-scale hộp bao (bài học tobrazky hộp
  to 1,8 lần), alt NOMINAL 30m, heading → anchor.
- **ESP32+NEO-6M**: GPS + alt thật → `--geo` ON. **Cập nhật trưa 17/12:** la bàn
  QMC5883L/HMC5883L ×1 được user chốt nâng lên **BOM chính** (`hardware-bom.md` §1 #12)
  → firmware ESP32 gửi được `hdg` (I²C) → heading-from-movement (fix dedupe 15/12) chỉ
  còn là fallback. Pitch vẫn NOMINAL −30 (wiring `pitch` vào `build_uav_pose` còn nợ —
  không đổi).
- Hệ quả T2 đã nhận từ 04/12: +25g → Mini 2 >250g → **phải đăng ký bay** (user lo).

## Thứ tự làm

1. **RTMP — tối nay (~15 phút)**: tải MediaMTX (windows-amd64 zip) → chạy → Allow firewall
   → DJI Fly nhập `rtmp://<IP-hotspot>:1935/live/stream` → HUD chạy `--source rtsp
   --source-url rtmp://127.0.0.1:1935/live/stream --fp16`. Verify: video lên + `[FPS]` ≥15.
2. **ESP32 (~nửa ngày khi linh kiện về)**: sketch gửi `{"id":"uav","lat","lon","t"}` 1Hz
   vào UDP 8888 (format hardware-bom §5, join hotspot `heretic`) → `[GEO] ON`.
3. **App local (không block field test)**: bỏ MSDK pod → CoreLocation + UDP sender
   (node ally/soldier) → CI xanh → Sideloadly (re-sign 7 ngày vẫn áp dụng).
4. **Field test W9 chạy trước được**: RTMP + iSH node-2 (ally sim) + ESP32 nếu linh kiện về.

## Câu hỏi mở

1. **Linh kiện ESP32+NEO-6M đã về chưa?** (đặt 04/12, "chưa về" tại thời điểm đó)
2. **Chất lượng detection RTMP thực tế** @720p/1–2Mbps — đo ở chuyến bay B1 (marker 10m).
3. **App local**: chỉ node ally (thay iSH sim), hay gửi luôn soldier GPS (thay default
   `SOLDIER_GPS` hardcoded / `--gps-port` NEO-6M)?
4. **DJI Fly có bắt buộc internet** khi nhập RTMP LAN không? (custom RTMP LAN thường bỏ
   qua — ~85% tin; verify tại hiện trường, fallback: tắt Wi-Fi Assist §7.2)