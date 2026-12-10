---
phase: 2
title: "App Swift MVP: MSDK telemetry → UDP"
status: pending
priority: P1
effort: "2-4 ngày (Claude viết code; user chỉ compile/test khi có Mac/CI)"
dependencies: [1]
---

# Phase 02: App Swift MVP

## Overview

App UIKit tối giản: kết nối MSDK (Mini 2 qua RC-N1) → đọc GPS/alt/heading/gimbal pitch → gửi
UDP JSON 2-5 Hz tới laptop. Màn hình status duy nhất (fix GPS, alt, pitch, đếm gói đã gửi, địa
chỉ laptop nhập được). **Không** preview video, **không** AI trên phone (out of scope).

## Context Links

- [plan.md](plan.md) — quyết định đã chốt
- [tactical_telemetry_feed.py](../../../tactical_telemetry_feed.py) — **hợp đồng UDP** (format
  JSON, port 8888, `STALE_AFTER_S=5.0`, `OPTIONAL_FIELDS=("alt","hdg","pitch")`)
- [tactical_targets.py](../../../tactical_targets.py) — `build_uav_pose()` tiêu thụ lat/lon/
  alt/hdg/pitch → cần đọc để chốt đơn vị + semantics từng field
- Sample chính hãng: `dji-sdk/Mobile-SDK-iOS` → `SwiftSampleCode` (ground truth tên API V4)
- DJIWidget header (đã đọc): `DJIVideoPreviewer` có `realTimeFrameRate`, `registStreamProcessor:`
  (H264 thô) — chỉ cần cho phase video relay sau

## Key Insights

- **Tên API MSDK V4 phải đối chiếu SwiftSampleCode trước khi viết** (đã verify DJIWidget side,
  chưa verify camera/telemetry side): các nghi vấn — `DJICamera.videoFeeder` vs tên khác;
  gimbal attitude (DJIGimbal, đơn vị degree/radian?); heading (attitudeHeading? compass?);
  altitude (above home? above takeoff? MSL? — phải khớp semantics `alt_m` của `build_uav_pose`);
  GPS state (fix hợp lệ lấy ở đâu).
- Swift file đặt tên **PascalCase** theo chuẩn Swift; project đặt tại `msdk-ios-app/` (nested
  repo, ignored bởi repo chính).
- **XcodeGen** (`project.yml`) thay vì pbxproj tay → sinh được project trên Linux/CI, diff sạch.
  CocoaPods: `DJI-SDK-iOS ~> 4.16.2` + `DJIWidget ~> 1.6.7`.
- UDP: `NWConnection`/`Datagram` hoặc `Socket` POSIX — ưu tiên API chuẩn Apple, bỏ gói ngay
  khi lỗi (fire-and-forget, không retry — feed có staleness 5s rồi HUD tự fallback).
- Địa chỉ laptop: field Text trong app + lưu `UserDefaults`; IP sai chỉ làm mất telemetry,
  không crash (guard mọi thứ).
- Mini 2 gimbal **không yaw** → pitch chỉ là góc nâng/hạ của gimbal; heading lấy từ máy bay. `hdg` gửi theo
  chuẩn compass bearing (khớp `build_uav_pose` — đọc code để chốt, 0-360 độ bắc thực).

## Requirements

- Functional:
  - Connect DJISDKManager → phát hiện Mini 2 → bắt đầu đọc telemetry.
  - Gửi UDP JSON `{"id":"uav","lat":…,"lon":…,"alt":…,"hdg":…,"pitch":…}` tới
    `<laptop-ip>:8888` ở 2-5 Hz khi có GPS fix; không gửi khi mất fix.
  - Status screen: trạng thái SDK/RC/aircraft, lat/lon, alt, hdg, pitch, số gói đã gửi, ô nhập
    IP laptop.
  - App Key đọc từ Info.plist (CI nhúng từ secret; lúc dev local user tự dán — file
    `Info.plist` chứa key bị gitignore, bản mẫu `Info.plist.template` được track).
- Non-functional:
  - Crash-free khi: mất kết nối RC, mất fix GPS, IP sai, app nền (tạm dừng gửi khi vào
    background — iOS sẽ suspend; ghi chú trong UI).
  - Code Swift thuần Apple API, không thêm pod khác ngoài 2 pod DJI.
  - Mọi file < 200 dòng; comment ASCII.

## Architecture

```
MSDK (DJISDKManager → aircraft/flightController/gimbal)
   → TelemetrySampler (timer 2-5 Hz, đọc keys, chuẩn hoá đơn vị)
   → UdpTelemetrySender (JSON encode → datagram → ip:8888, fire-and-forget)
   → StatusViewController (quan sát state bằng delegate/callback)
```

Tách 3 module nhỏ + app delegate; mỗi file một trách nhiệm.

## Related Code Files

- Create: `msdk-ios-app/project.yml`, `msdk-ios-app/Podfile`, `msdk-ios-app/.gitignore`,
  `msdk-ios-app/Info.plist.template`, `msdk-ios-app/Sources/*.swift` (AppDelegate,
  SDKConnectionManager, TelemetrySampler, UdpTelemetrySender, StatusViewController),
  `msdk-ios-app/README.md` (cách build local + sideload)
- Modify: `.gitignore` (repo chính) — thêm `msdk-ios-app/`

## Implementation Steps

1. Research API V4: đọc `SwiftSampleCode` (clone `dji-sdk/Mobile-SDK-iOS`), chốt tên key/API +
   đơn vị cho GPS, alt, heading, gimbal pitch; ghi kết luận vào file này (mục Key Insights).
2. Đọc `tactical_telemetry_feed.py` + `tactical_targets.py` → chốt semantics `alt_m`, `hdg`,
   `pitch` (dương/bắc, degree/radian) → viết thành bảng mapping trong code comment.
3. Scaffold `project.yml` + `Podfile` + cấu trúc Sources (chưa cần Mac để viết).
4. Viết `SDKConnectionManager` (SDKManager delegate, registration check, aircraft/gimbal
   lifecycle).
5. Viết `TelemetrySampler` (đọc keys → struct `UavTelemetry` chuẩn hoá đơn vị theo bảng ở bước 2).
6. Viết `UdpTelemetrySender` + `StatusViewController` + wiring.
7. Push lên repo public (sau khi phase-01 xong) → CI (phase-03) build thử lần đầu.

## Todo List

- [ ] Research tên API V4 từ SwiftSampleCode
- [ ] Chốt mapping đơn vị/semantics từ tactical_telemetry_feed.py + tactical_targets.py
- [ ] Scaffold project.yml/Podfile/Sources
- [ ] SDKConnectionManager.swift
- [ ] TelemetrySampler.swift
- [ ] UdpTelemetrySender.swift
- [ ] StatusViewController.swift
- [ ] README build local + sideload
- [ ] Push repo, build CI lần đầu xanh

## Success Criteria

- [ ] CI build ra IPA không lỗi (xcodebuild success, artifact tồn tại)
- [ ] Chạy trên iPhone 7 Plus thật: connect Mini 2 → thấy số liệu lên status screen
- [ ] `tcpdump`/log trên laptop thấy gói JSON đúng schema, 2-5 Hz, đủ 5 field
- [ ] HUD `--telemetry --geo` không còn cảnh báo NOMINAL alt/pitch khi app đang gửi

## Risk Assessment

- Tên API khác suy đoán → đã có bước research đối chiếu sample chính hãng (bước 1) trước khi code.
- Semantics alt (MSL vs above-home) sai → khoảng cách --geo lệch; mitigation: bước 2 + test số
  liệu thực so với độ cao đọc trong DJI Fly.
- Free provisioning limit (3 app ID/7 ngày) → chỉ cần 1 app, không ảnh hưởng.
- Free Apple ID không đăng được App Store → không sao, app chỉ dùng sideload (phase-03).

## Next Steps

Phase-03 (CI workflow) có thể viết song song với bước 3-6 của phase này (workflow YAML không
phụ thuộc code chi tiết, chỉ cần biết tên scheme sau khi scaffold).