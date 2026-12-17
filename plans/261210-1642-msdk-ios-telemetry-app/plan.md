---
title: App iOS MSDK — node telemetry UAV chính (thay ESP32)
status: cancelled
priority: P1
effort: medium
branch: main
tags: [msdk, ios, uav, telemetry, geo]
created: 261210-1642
---

# App iOS MSDK — node telemetry UAV

> **⚠ CANCELLED 17/12/2026** — sau 2 ngày test (từ tối 15/12): app crash / không kết nối
> được + kết nối nhưng telemetry rỗng (build/sideload OK — lỗi runtime; MSDK V4 4.16.2).
> **Thay thế (user chốt 17/12):** video = **RTMP/MediaMTX** (`docs/network-setup.md` §0.4);
> telemetry node `uav` = **ESP32+NEO-6M** (T2 §7.5); node ally/soldier = **app local
> CoreLocation-only** — giữ nguyên repo iOS + CI + quy trình Sideloadly của plan này,
> chỉ bỏ dependency MSDK. Chi tiết + thứ tự làm:
> `plans/reports/pm-261217-1000-msdk-retirement-and-replacement.md`.

## Mục tiêu

App Swift chạy trên **iPhone 7 Plus (iOS 15.8.8)** + **DJI Mini 2 (RC-N1)**, dùng **DJI MSDK V4
iOS 4.16.2** đọc GPS / altitude / heading / gimbal pitch → đẩy UDP JSON vào
`tactical_telemetry_feed.py` (port 8888) → pipeline `--geo` của HUD nhận **thật**, thay
NOMINAL_ALT_M=30 / NOMINAL_PITCH_DEG=−30 / chord-GPS-2-điểm. **ESP32+NEO-6M giữ làm dự phòng**
(không xóa code).

## Quyết định đã chốt (user 12/10/2026, đã xác thực)

- Nguồn vị trí chính = MSDK; ESP32 = dự phòng. Tốp tự viết Swift (Claude viết code trên server).
- Build **không tốn phí**: GitHub Actions **repo PUBLIC mới riêng** cho app (macOS runner free)
  → artifact IPA unsigned → ký **Sideloadly/3uTools + Apple ID free** từ laptop Windows
  (chứng chỉ 7 ngày, ký lại ~5 phút/tuần). **KHÔNG** public repo chính `Heretic-Version-C`.
  Không crack cert (Apple revict → crash giữa demo).
- Tương thích đã verify từ podspec chính thức: `DJI-SDK-iOS 4.16.2` min iOS 9.0, arm64 device,
  build cuối 25/10/2022; `DJIWidget 1.6.8` min iOS 9.0. iPhone 7 Plus (A10/arm64) + iOS 15.8.8 ✓.
- **AI không chạy trên iPhone** (ultralytics 8.4.162 + CUDA laptop = AC7/AC8). App chỉ telemetry
  (+ video relay là phase riêng sau).
- Gimbal Mini 2: pitch + roll, không yaw (yaw = heading máy bay) — đủ cho `--geo`.

## Trạng thái duyệt

**User duyệt 12/10/2026 17:11** — nhưng GHÉP bắt đầu sau khi: (1) fold c5tb @1280 train xong
+ in-domain val xong (queue GPU 2, ETA ~20:00–20:45), (2) cập nhật §4.7 docx một lần duy nhất
với bảng @1280 đầy đủ. Watcher B (b2dlvlsc9) sẽ báo hiệu. Sau đó bắt đầu từ phase-02 bước 1
(research API V4 + scaffold, không chờ việc tay phase-01 của user).

## Phạm vi

**In:** app telemetry node MVP + CI build IPA + quy trình sideload + test end-to-end với HUD.
**Out (plan riêng sau):** video relay H264→UDP thay AirPlay; UI phi công; kalman lọc telemetry.

## Các phase

| Phase | File | Nội dung | Status |
|---|---|---|---|
| 01 | [phase-01-repo-appkey.md](phase-01-repo-appkey.md) | Repo public mới + DJI Developer App Key + bundle ID (việc tay của user) | **completed** (14/12) |
| 02 | [phase-02-ios-app-mvp.md](phase-02-ios-app-mvp.md) | App Swift MVP: MSDK connect → đọc telemetry → UDP JSON (code viết được ngay trên Linux) | in-progress (code + CI xanh ✓ 14/12; evidence alt server-side ✓ 15/12 W8d3; còn: chạy iPhone thật + tcpdump) |
| 03 | [phase-03-ci-sideload.md](phase-03-ci-sideload.md) | GitHub Actions workflow (xcodegen + pod install + xcodebuild, artifact IPA) + hướng dẫn Sideloadly | in-progress (artifact mới nhất run **49378019598** 15/12, 56,119,843 B, expires 14/03/2027 — sideload tối 15/12) |
| 04 | [phase-04-integration-test.md](phase-04-integration-test.md) | Test end-to-end: app → UDP → `--telemetry --geo` HUD; checklist mạng hiện trường | pending |

## Rủi ro chính

- Tên API MSDK V4 chính xác (videoFeeder/gimbal/attitude keys) chưa verify 100% → phase-02 có
  bước research đối chiếu `SwiftSampleCode` (repo chính hãng) trước khi code.
- Framework 2022 build bằng Xcode mới (CI) → có thể phải pinned Xcode version; thử lần đầu trên
  CI, sửa theo lỗi build. (14/12: `macos-13`/`macos-14` đã retirement — runner chốt `macos-15`;
  Xcode 16/26 đòi deployment target ≥ iOS 15 → app/Podfile nâng 13.0 → 15.0, iPhone 7 Plus
  iOS 15.8.8 vẫn cài được. Nếu framework lỗi link: pin `Xcode_16.4` bằng `xcode-select`, không
  đổi runner label.)
- Free Apple ID: cert 7 ngày → nhắc ký lại trước tuần demo (note trong phase-04).

## Việc tay cần user

1. Tạo GitHub repo **public** mới (vd `heretic-uav-msdk-ios`) + `gh auth login` trên server.
2. Đăng ký DJI Developer account (free) → tạo **App Key** cho bundle ID đã chốt.
3. Chuẩn bị Sideloadly/3uTools + Apple ID khi đến phase-03.
4. WiFi hiện trường: iPhone phải cùng LAN/WiFi với laptop để gửi UDP (chi tiết phase-04).