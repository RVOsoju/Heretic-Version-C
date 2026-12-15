---
phase: 2
title: "App Swift MVP: MSDK telemetry → UDP"
status: in-progress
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
  GPS state (fix hợp lệ lấy ở đâu). → **đã giải quyết toàn bộ 12/10/2026** từ header SDK chính
  hãng (xem mục "API V4 đã verify" bên dưới) — không còn gì phải đoán.
- Swift file đặt tên **PascalCase** theo chuẩn Swift; project đặt tại `msdk-ios-app/` (nested
  repo, ignored bởi repo chính).
- **XcodeGen** (`project.yml`) thay vì pbxproj tay → sinh được project trên Linux/CI, diff sạch.
  CocoaPods: 3 pod theo đúng `SwiftSampleCode/Podfile` — `DJI-SDK-iOS ~> 4.16.2` +
  `DJIWidget ~> 1.6.8` + `DJIFlySafeDatabaseResource ~> 01.00.01.18` (đã kiểm tra còn trên
  trunk, 12/10/2026). Không `use_frameworks!` — static link như sample.
- UDP: `NWConnection`/`Datagram` hoặc `Socket` POSIX — ưu tiên API chuẩn Apple, bỏ gói ngay
  khi lỗi (fire-and-forget, không retry — feed có staleness 5s rồi HUD tự fallback).
- Địa chỉ laptop: field Text trong app + lưu `UserDefaults`; IP sai chỉ làm mất telemetry,
  không crash (guard mọi thứ).
- Mini 2 gimbal **không yaw** → pitch chỉ là góc nâng/hạ của gimbal; heading lấy từ máy bay. `hdg` gửi theo
  chuẩn compass bearing — **đã verify**: MSDK V4 trả degree `[-180, 180]` (0 = Bắc, += Đông,
  `DJICompass.h:61-65`), Python tự normalize bằng `hdg % 360` (`tactical_targets.py:149`) nên
  không cần quy đổi về 0-360 bên app.

## API V4 đã verify (12/10/2026 — báo cáo đầy đủ: [researcher report](../reports/researcher-261210-msdk-v4-api-mapping.md))

Verify trực tiếp từ **header SDK chính hãng 4.16.2** (`DJISDK.framework/Headers` — tải từ CDN
trong podspec, không phải đoán) + `SwiftSampleCode`. Các giả định cũ bị sửa:

- Legacy key constant (`DJIFlightControllerKeyGPSLatitude`…) **không tồn tại** trong 4.16.2 —
  chỉ còn KeyedInterface `DJIFlightControllerParam*` + state object qua delegate.
- `DJICamera.videoFeeder` **không tồn tại** — đường video (phase sau):
  `DJISDKManager.videoFeeder()?.primaryVideoFeed`.
- `aircraft.gimbals`/`.cameras` là **NSArray nullable** (Mini 2 → `.first`), không phải property
  singular (`DJIAircraft.h:311`).
- Register flow: Info.plist key `"DJISDKAppKey"` → `DJISDKManager.registerApp(with: self)` →
  `appRegisteredWithError` → **bắt buộc** `DJISDKManager.startConnectionToProduct()` →
  `productConnected`. Delegate bắt buộc (theo `@required` trong header): `appRegisteredWithError`
  + `didUpdateDatabaseDownloadProgress`; còn lại `@optional`. Detect model:
  `aircraft.model == DJIAircraftModelNameDJIMini2`.
- Đường data KISS nhất (không KeyManager listener): `fc.delegate` →
  `flightController(_:didUpdateState:)` (push ~10Hz theo doc, `DJIFlightController.h:103`) +
  `gimbal.delegate` → `gimbal(_:didUpdateState:)` (`DJIGimbal.h:43`); compass **pull** qua
  `fc.compass?.heading`.

| Field UDP | Nguồn MSDK | Đơn vị gốc | Quy đổi | Gate gửi |
|---|---|---|---|---|
| lat/lon | `state.aircraftLocation` (CLLocation, nil nếu invalid — `DJIFlightControllerState.h:41`) | degree WGS-84 | không | `!= nil` + `CLLocationCoordinate2DIsValid` |
| alt | `state.altitude` | **mét, áp kế (barometer), tương đối điểm TAKEOFF** — không phải MSL (`:66-69`) | không — khớp semantics `alt_m` của contract | `isFinite` |
| hdg | `fc.compass?.heading` (pull) | **degree [-180,180], 0=Bắc, +=Đông** (`DJICompass.h:61-65`) | không cần — Python `hdg % 360` tự normalize | `!hasError && !isCalibrating`; lỗi → omit field → laptop fallback chord GPS |
| pitch | `gstate.attitudeInDegrees.pitch` (float, struct `DJIGimbalBaseTypes.h:139-161`) | **degree**, "relative to the aircraft", 0 = level | **dấu không doc → test thực tế**; convention của ta: 0=ngang, âm=chui xuống (`tactical_geolocation.py:30`); nếu ngược thì flip hằng số `pitchSign` trong TelemetrySampler | omit đến khi có gimbal push đầu tiên |
| id | literal `"uav"` | — | — | bắt buộc |

Hợp đồng packet (verify từ `tactical_telemetry_feed.py`): **không cần field `t`** (feed dùng
`time.time()` lúc nhận); gửi **đủ mọi field có giá trị trong mọi packet** (`_extra` giữ dict cuối
không rỗng — tránh reuse giá trị cũ dưới 5s); ~90B ≪ giới hạn 512B; mất fix → ngừng gửi → feed
stale 5s → HUD fallback.

Quyết định (trong phạm vi plan đã duyệt):

- **GPS gate MVP** = location khác nil + coordinate hợp lệ (DJI tự nil-out khi invalid). Chưa siết
  `GPSSignalLevel ≥ 3`: tên property trong Swift chưa verify được (sample không dùng bao giờ) và
  cần gửi được UDP cả khi fix yếu để test trong nhà. Status screen hiện `satelliteCount`
  (`:28`, NSUInteger — an toàn) để chẩn đoán; siết ngưỡng sau này là 1 dòng nếu dữ liệu hiện
  trường cho thấy nhiễu.
- **Thread**: delegate push về thread không xác định (doc không ghi) → sampler chỉ cache giá trị
  đọc được trong callback (không giữ state object của SDK); timer 3 Hz trên main runloop; mọi
  cập nhật UI hop qua `DispatchQueue.main`.
- **Pitch consumption phía laptop**: `build_uav_pose()` (`tactical_targets.py:189-191`) chưa đọc
  pitch từ feed — wiring thuộc bước 1 phase-04 (đã lên kế hoạch); app cứ gửi đúng hợp đồng.
- Chỉ test thực mới chốt được (không suy ra từ doc/header): dấu pitch; compass pull có cập nhật
  đều khi chỉ pull hay không; Swift bridging của struct/enum.

## Requirements

- Functional:
  - Connect DJISDKManager → phát hiện Mini 2 → bắt đầu đọc telemetry.
  - Gửi UDP JSON `{"id":"uav","lat":…,"lon":…,"alt":…,"hdg":…,"pitch":…}` tới
    `<laptop-ip>:8888` ở 2-5 Hz khi có GPS fix; không gửi khi mất fix.
  - Status screen: trạng thái SDK/RC/aircraft, lat/lon, alt, hdg, pitch, số gói đã gửi, ô nhập
    IP laptop.
  - App Key đọc từ Info.plist (CI nhúng từ secret; lúc dev local user tự dán). Info.plist do
    xcodegen sinh từ khối `info:` trong `project.yml` (bỏ `Info.plist.template` riêng cho ít
    file); bản sinh ra chứa key thật nên bị gitignore.
- Non-functional:
  - Crash-free khi: mất kết nối RC, mất fix GPS, IP sai, app nền (tạm dừng gửi khi vào
    background — iOS sẽ suspend; ghi chú trong UI).
  - Code Swift thuần Apple API, không thêm pod nào ngoài 3 pod DJI của sample chính hãng.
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

- Create: `msdk-ios-app/project.yml` (XcodeGen — khối `info:` sinh Info.plist từ template nhúng
  sẵn, thay cho file `Info.plist.template` riêng), `msdk-ios-app/Podfile` (3 pod sample chính
  hãng), `msdk-ios-app/.gitignore`, `msdk-ios-app/Sources/*.swift` (AppDelegate,
  SDKConnectionManager, TelemetrySampler, UdpTelemetrySender, StatusViewController),
  `msdk-ios-app/README.md` (build local + CI + sideload)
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

- [x] Research tên API V4 từ SwiftSampleCode (12/10 — header SDK chính hãng 4.16.2 tải từ CDN + sample; kết luận ở mục "API V4 đã verify")
- [x] Chốt mapping đơn vị/semantics từ tactical_telemetry_feed.py + tactical_targets.py (12/10 — bảng mapping bên dưới)
- [x] Scaffold project.yml/Podfile/Sources (12/10 — 9 file; Swift chỉ dùng API đã verify từ header chính hãng)
- [x] SDKConnectionManager.swift
- [x] TelemetrySampler.swift
- [x] UdpTelemetrySender.swift
- [x] StatusViewController.swift
- [x] README build local + sideload
- [x] Push repo, build CI lần đầu xanh (14/12: push 7533400→f31d657→ba42b50; green run 49206806331 sau 2 fail đầu — macos-14 retired → macos-15 + delegate `didUpdateState:`→`didUpdate:` + 6 chỗ `Self` trong stored property init)

## Success Criteria

- [x] CI build ra IPA không lỗi (14/12: xcodebuild success 14m12s, artifact `HereticUav-unsigned-ipa` **56.1MB** — run 49206806331; DJI-SDK-iOS 4.16.2 + DJIWidget 1.6.8 compile sạch trên Xcode 16.4, chỉ warning AssetsLibrary/umbrella header từ pod). Run mới nhất **49378019598** (15/12, commit 9c1e80c, thêm 3 permission key) — artifact 56,119,843 B, expires 14/03/2027 → **sideload dùng run này**
- [ ] Chạy trên iPhone 7 Plus thật: connect Mini 2 → thấy số liệu lên status screen
- [ ] `tcpdump`/log trên laptop thấy gói JSON đúng schema, 2-5 Hz, đủ 5 field
- [ ] HUD `--telemetry --geo` hết cảnh báo NOMINAL **alt** khi app đang gửi; cảnh báo NOMINAL
      **pitch** chỉ hết sau bước 1 wiring consumption của phase-04 (`build_uav_pose()` chưa đọc
      pitch từ feed — xác minh tại `tactical_targets.py:190`)
      - Progress 15/12 (W8d3, phía server): 3 tầng nguồn alt đã verify — sender gửi alt →
        `nguon udp`; không gửi → `nguon nominal` + note lý do; thêm 3 check
        `test_telemetry_chain.py` cho heading/alt. Đóng criterion sau khi chạy iPhone thật
        (app gửi alt thật → `udp`).

## Risk Assessment

- Tên API khác suy đoán → đã có bước research đối chiếu sample chính hãng (bước 1) trước khi code.
- Semantics alt (MSL vs above-home) sai → khoảng cách --geo lệch; mitigation: bước 2 + test số
  liệu thực so với độ cao đọc trong DJI Fly.
- Free provisioning limit (3 app ID/7 ngày) → chỉ cần 1 app, không ảnh hưởng.
- Free Apple ID không đăng được App Store → không sao, app chỉ dùng sideload (phase-03).

## Next Steps

Phase-03 (CI workflow) có thể viết song song với bước 3-6 của phase này (workflow YAML không
phụ thuộc code chi tiết, chỉ cần biết tên scheme sau khi scaffold).