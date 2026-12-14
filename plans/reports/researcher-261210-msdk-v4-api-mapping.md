# MSDK V4 iOS 4.16.2 → UDP telemetry: API mapping (Heretic Version C)

Ngày: 2026-12-10. Phạm vi: chốt tên API + đơn vị cho 5 field UDP (lat, lon, alt, hdg, pitch) + flow kết nối; map sang hợp đồng của `tactical_telemetry_feed.py` / `tactical_targets.py`. Read-only, không sửa file dự án.

## 0. Kết luận nhanh (TL;DR)

- **Ground truth đã giải quyết triệt để**: zip SDK chính hãng 4.16.2 (45MB, từ `s.source` trong podspec của repo) chứa **header thật** tại `DJISDK.framework/Headers` — không cần đoán, không cần hỏi forum. Repo GitHub master chỉ có docs sinh-từ-header + sample (framework headers không nằm trong repo, đúng như plan nghi ngờ).
- **MSDK V4 iOS 4.16.2 KHÔNG còn legacy key constants** (`DJIFlightControllerKeyGPSLatitude`, `...KeyCompassHeading` kiểu cũ). Chỉ còn **KeyedInterface params** (`DJIFlightControllerParam*`) + **delegate state objects** (`DJIFlightControllerState`, `DJIGimbalState`). Plan phase-02 nghi vấn `attitudeHeading`/`compass` key → **bỏ, không tồn tại trên iOS V4**.
- **Đường đơn giản nhất (KISS)**: `fc.delegate` → `flightController(_:didUpdateState:)` (**push 10Hz**, doc ghi rõ) cho lat/lon/alt/GPS-level/satellite + pull `fc.compass?.heading`; `gimbal.delegate` → `gimbal(_:didUpdateState:)` cho pitch. Không cần KeyManager listener gì cả.
- **`DJICamera.videoFeeder` KHÔNG tồn tại** trong 4.16.2. Video path: `DJISDKManager.videoFeeder()?.primaryVideoFeed` (chỉ cần tên cho phase sau).
- **Phát hiện lệch hợp đồng**: laptop hiện tại **không tiêu thụ field `pitch` từ UDP** trong `build_uav_pose()` (pitch chỉ lấy từ `--cam-pitch` CLI). App gửi pitch vẫn đúng hợp đồng (field optional được lưu), nhưng success criteria "hết cảnh báo NOMINAL pitch" cần sửa phía laptop — xem §7.

## 1. Nguồn & độ tin cậy

| Nguồn | Vị trí (scratch) | Vai trò | Độ tin cậy |
|---|---|---|---|
| Header chính hãng 4.16.2 (từ `iOS_Mobile_SDK_4.16.2_20221025.zip`, URL trong `DJI-SDK-iOS.podspec:41`) | `/tmp/dji-sdk-zip-261210/iOS_Mobile_SDK/DJISDK.framework/Headers/` | **Ground truth** tên API + đơn vị + semantics (doc comments trong header) | Cao nhất — đúng version ship qua Pod |
| SwiftSampleCode (master, Podfile pin `DJI-SDK-iOS ~> 4.16.2` + `DJIWidget ~> 1.6.8` — khớp stack dự án) | `/tmp/dji-msdk-research-261210/Sample Code/SwiftSampleCode/` | Ground truth **tên bridging Swift** (tên khác ObjC): `registerApp(with:)`, `DJIFlightControllerKey(param:)`, `keyManager()?.startListeningForChanges(on:withListener:andUpdate:)` | Cao (cùng version pod) |
| ObjcSampleCode | `/tmp/dji-msdk-research-261210/Sample Code/ObjcSampleCode/` | Mẫu usage (compass demo, gimbal push demo) | **Cẩn thận**: một số chỗ CŨ hơn header 4.16.2 (xem §2, lỗi `.gimbal`) |
| API Reference docs sinh trong repo | `/tmp/dji-msdk-research-261210/docs/API Reference/` | Bảng param → type/API (xác nhận type keyed params) | Trung bình (sinh tự động, thiếu mô tả units) |
| Binary framework (`strings`) | `DJISDK.framework/DJISDK` | Giá trị chuỗi của constant (`DJIAircraftModelNameDJIMini2` = `"DJI Mini 2"`) | gián tiếp, chỉ để log/debug |
| `tactical_telemetry_feed.py`, `tactical_targets.py` (dự án) | repo | Hợp đồng UDP + semantics tiêu thụ | chính |

Phiên bản: podspec `s.version = "4.16.2"`, `s.platform = :ios, '9.0'` → **iPhone 7 Plus / iOS 15.8.8 tương thích** (không rào cản deployment target).

## 2. Corrections các giả định trong plan phase-02

| Plan nghi ngờ / giả định | Sự thật (verify từ header 4.16.2 + sample) | Evidence |
|---|---|---|
| "flight controller key" kiểu legacy (`DJIFlightControllerKeyGPSLatitude`…) | **Không tồn tại** trong 4.16.2. Chỉ có `EXTERN_KEY NSString *const DJIFlightControllerParam*` (KeyedInterface) + state objects qua delegate | `DJIFlightControllerKey.h` (toàn bộ 307 dòng chỉ có `Param*` + `@interface DJIFlightControllerKey : DJIKey` rỗng); grep `GPSLatitude` trong headers + 2 sample = 0 kết quả |
| Heading: `attitudeHeading`? `compass`? | Không có `attitudeHeading` trên iOS. 3 nguồn heading hợp lệ: (1) `DJICompass.heading` — pull, double, **[-180,180], 0=Bắc, dương=Đông**; (2) keyed param `DJIFlightControllerParamCompassHeading` — Double, Push; (3) `DJIFlightControllerState.attitude.yaw` — double [-180,180] (0 = true north khi bay level). **Khuyến nghị: (1)** — ObjC compass demo đọc `fc.compass.heading` ngay trong `didUpdateState` | `DJICompass.h:60-65`; `DJIFlightController.h:165`; `FCCompassViewController.m:78-83`; `TimelineMissionViewController.swift:121-127`; `DJIFlightControllerState.h:80-84` |
| Gimbal attitude: degree hay radian? | **Degree**. `DJIGimbalState.attitudeInDegrees` → C struct `DJIGimbalAttitude { float pitch, roll, yaw }`, 0 = gimbal level, hướng Bắc | `DJIGimbalState.h:18-22`; `DJIGimbalBaseTypes.h:131-162` |
| Altitude semantics MSL vs above-home vs above-takeoff | `DJIFlightControllerState.altitude` (double) = **"Relative altitude of the aircraft relative to TAKE OFF location, measured by the BAROMETER, in meters"**. Không phải MSL. MSL của homepoint = `state.homeLocation?.altitude` (CLLocation, MSL) — không cần cho hợp đồng. Keyed param tương đương: `DJIFlightControllerParamAltitudeInMeters` (Double, Push) | `DJIFlightControllerState.h:65-69`; docs param table (`AltitudeInMeters` → Double/`altitude`) |
| GPS fix state nằm ở đâu | 3 tín hiệu trong cùng `DJIFlightControllerState`: `aircraftLocation` (**nil nếu invalid** — doc ghi rõ), `GPSSignalLevel` (enum `DJIGPSSignalLevel` 0..5 + `None`=6; 3 = "good, hover được", 4 = "record home point được"), `satelliteCount` (NSUInteger). Keyed param: `DJIFlightControllerParamGPSSignalStatus` (→ `GPSSignalLevel`), `...SatelliteCount` | `DJIFlightControllerState.h:25-41,140-144`; `DJIFlightControllerBaseTypes.h:288-341`; `KeyedInterfaceViewController.swift:142-145` (sample dùng `CLLocationCoordinate2DIsValid`) |
| Property video feeder trên `DJICamera` | **Không có**. Đúng: `DJISDKManager.videoFeeder()` (class method, nullable) → `DJIVideoFeeder.primaryVideoFeed` / `.secondaryVideoFeed` (`DJIVideoFeed`); nhận H264 thô qua `DJIVideoFeedListener.videoFeed(_:didUpdateVideoData:)` sau `feed.add(listener, with: queue)`. Sample Swift dùng đúng path này | `DJICamera.h` grep `videoFeeder` = 0; `DJISDKManager.h:506`; `DJIVideoFeeder.h:50-59,113,216,247`; `VideoPreviewerAdapter.swift:14,53-56` |
| (Implicit) `aircraft.gimbal` singular | **Sai với 4.16.2**: `DJIAircraft.gimbals` là `NSArray<DJIGimbal*>*` (nullable). Mini 2 (1 gimbal) → `aircraft.gimbals?.first`. ObjcSampleCode `DemoComponentHelper.m:84` vẫn gọi `.gimbal` → **sample ObjC cũ hơn header**, đừng bắt chước chỗ này. Tương tự `cameras` là array → `aircraft.cameras?.first` | `DJIAircraft.h:299,311` |

## 3. Flow kết nối + đăng ký (tên Swift chính xác)

```
Info.plist: "DJISDKAppKey" (constant SDK_APP_KEY_INFO_PLIST_KEY, DJISDKManager.h:16)
  → Bundle.main.object(forInfoDictionaryKey: SDK_APP_KEY_INFO_PLIST_KEY) as? String   [guard nil/rỗng]
  → DJISDKManager.registerApp(with: self)          // self: NSObject, conform DJISDKManagerDelegate
  → appRegisteredWithError(_ error: Error?)        // REQUIRED delegate; nil = OK
       → DJISDKManager.startConnectionToProduct()  // PHẢI gọi, trả Bool (sample gọi trong appRegisteredWithError)
  → productConnected(_ product: DJIBaseProduct?)   // optional delegate
       → guard let aircraft = product as? DJIAircraft
       → aircraft.model == DJIAircraftModelNameDJIMini2   // giá trị chuỗi "DJI Mini 2" (từ binary)
       → aircraft.connected                              // DJIBaseComponent.h:46, getter isConnected
       → aircraft.flightController?.delegate = self      // DJIFlightControllerDelegate (mọi method @optional)
       → aircraft.gimbals?.first?.delegate = self        // DJIGimbalDelegate
  → productDisconnected() / productChanged(_:)      // reset cache, dừng gửi
```

- `DJISDKManagerDelegate`: required = `appRegisteredWithError(_:)`, `didUpdateDatabaseDownloadProgress(_:)`; optional = `productConnected(_:)`, `productDisconnected()`, `productChanged(_:)`, `componentConnected(withKey:andIndex:)`, `componentDisconnected(withKey:andIndex:)` (`DJISDKManager.h:42-110`).
- `flightController(_:didUpdateState:)` — **doc ghi "called 10 times per second"** (`DJIFlightController.h:96-103`). Đủ nhanh; app vẫn nên cache + timer gửi 2-5Hz theo kiến trúc plan.
- `gimbal(_:didUpdateState:)` push `DJIGimbalState` (`DJIGimbal.h:36-43`; ObjC demo `GimbalPushInfoViewController.m:42-47`).
- Completion blocks mặc định về **main queue** (`DJISDKManager.setCompletionBlockQueue`, `DJISDKManager.h:346-350`). Thread của delegate push không được doc ghi rõ → giả định main, nhưng nên verify thực (xem §9).
- Log model: `DJISDKManager.sdkVersion()` (sample `StartupViewController.swift:68`), `product.model`, `product.getFirmwarePackageVersion { }`.
- Sample dùng thêm pod `DJIFlySafeDatabaseResource` — app telemetry-only **không cần** (chỉ để map Fly Safe zones); risk thấp, nếu register có warning thì thêm pod sau.

## 4. Bảng mapping 5 field + id (hợp đồng UDP)

Gửi JSON 1 packet: `{"id":"uav","lat":…,"lon":…,"alt":…,"hdg":…,"pitch":…}` → `<laptop-ip>:8888`, 2-5Hz, fire-and-forget.

| Field UDP | Nguồn MSDK (Swift) | Observer/callback | Đơn vị gốc | Quy đổi | Check hợp lệ |
|---|---|---|---|---|---|
| `id` | Literal `"uav"` | — | — | — | Bắt buộc đúng `"uav"`: feed skip id này khỏi friendly-match (`tactical_telemetry_feed.py:138`) + minimap pop `uav` (`tactical_targets.py:132`) |
| `lat` | `state.aircraftLocation?.coordinate.latitude` (`CLLocation`, WGS-84) | `flightController(_:didUpdateState:)` 10Hz → cache | Degree (double) | Không | `aircraftLocation != nil` **và** `CLLocationCoordinate2DIsValid(coord)` (sample dùng đúng check này, `TimelineMissionViewController.swift:112`) |
| `lon` | `state.aircraftLocation?.coordinate.longitude` | như trên | Degree (double) | Không | như trên |
| `alt` | `state.altitude` (double) | như trên | **Meter, barometer, relative to TAKEOFF location** | Không (khớp semantics "cao độ xấp xỉ trên node" của contract) | Luôn finite; trên mặt đất ≈ 0 (chấp nhận được) |
| `hdg` | `fc.compass?.heading` (double) — **pull** trong timer hoặc trong didUpdateState | `aircraft.flightController?.compass` (`DJICompass.h:65`) | **Degree, [-180,180], 0=Bắc, +=Đông** (doc: "True North is 0") | Không bắt buộc — Python `hdg % 360.0` tự normalize số âm (`tactical_targets.py:149`); muốn wire [0,360): `(h + 360).truncatingRemainder(dividingBy: 360)` | `compass.hasError == false && compass.isCalibrating == false`; **omit field** khi compass lỗi (laptop tự fallback heading cord 2 điểm GPS — `resolve_uav_heading`) |
| `pitch` | `gstate.attitudeInDegrees.pitch` (`DJIGimbalAttitude`, float) | `gimbal(_:didUpdateState:)` → cache; gimbal = `aircraft.gimbals?.first` | **Degree**, 0 = gimbal level | Không; **dấu âm = hướng xuống?** CHƯA doc — verify thực (§9) | Đã nhận được ít nhất 1 state push; omit khi chưa có |

Keyed-param alternative (nếu không muốn delegate): `DJIFlightControllerKey(param: DJIFlightControllerParamAircraftLocation)` → `DJIKeyedValue.value as! CLLocation`; `DJIFlightControllerParamCompassHeading` → `.doubleValue`; `DJIFlightControllerParamAltitudeInMeters` → `.doubleValue`. API: `DJISDKManager.keyManager()?.startListeningForChanges(on:withListener:andUpdate:)` / `getValueFor(_:withCompletion:)` / `stopAllListening(ofListeners:)` (listener là `id` bất kỳ, không cần protocol; `DJIKeyManager.h:117-139`, `DJIKey.h:77 keyWithParam:`). **Khuyến nghị: delegate-state (KISS, 1 callback thay vì 4 listener).**

Gating tổng (khớp plan "gửi khi có fix, không gửi khi mất fix"): chỉ gửi packet khi `aircraftLocation` valid **và** `GPSSignalLevel.rawValue >= 3 && <= 5` (level 3 = hover được; `None`=6 phải loại trừ tường minh vì 6 > 5; enum case name Swift Bridging chưa verify → dùng `rawValue` cho chắc). Mất fix → ngừng gửi → laptop tự stale sau 5s (`STALE_AFTER_S=5.0`, `tactical_telemetry_feed.py:25`) → HUD fallback anchor. Không cần gửi field rỗng.

## 5. Hợp đồng phía laptop (verify từ 2 file Python)

- Parse: bắt buộc `pkt["id"]`, `pkt["lat"]`, `pkt["lon"]` (float); `OPTIONAL_FIELDS = ("alt","hdg","pitch")` — sai kiểu/thiếu → bỏ riêng field đó, giữ packet (`tactical_telemetry_feed.py:53-63`). Non-JSON → drop packet (`:67`). Packet ≤512B, ~90B/thoải mái.
- **Không đọc field `t`** — staleness tính bằng `time.time()` lúc nhận (`:54`). Docstring có `"t"` nhưng code bỏ qua → app **không cần** gửi timestamp.
- `extra(node, name)` gate theo tuổi packet mới nhất ≤5s; `_extra` giữ dict cuối không-rỗng → **nên gửi đủ field có giá trị trong MỌI packet** để tránh giữ lại giá trị cũ (<5s nhưng không còn đúng thực tế).
- `build_uav_pose()`: ưu tiên alt = `--cam-alt` > UDP `alt` > `NOMINAL_ALT_M`; heading = `--uav-heading` > UDP `hdg` > cord 2 điểm GPS (cửa sổ 10s, cần ≥20m di chuyển); lat/lon từ `fresh("uav")`. NaN bị chặn (`isfinite`, `:93`).
- **Lệch hợp đồng (cần quyết định)**: `CameraPose` lấy pitch từ `args.cam_pitch`/`NOMINAL_PITCH_DEG` **chứ không đọc `feed.extra("uav","pitch")`** (`tactical_targets.py:189-191`). Field `pitch` app gửi được feed lưu nhưng hiện chưa ai tiêu thụ. Success criteria phase-02 "HUD không còn cảnh báo NOMINAL alt/pitch" → phần **pitch sẽ không đạt** trừ khi `heretic_phase4_hud.py` (ngoài phạm vi đọc của tôi) có chỗ consume pitch từ feed, hoặc sửa `build_uav_pose`. Ghi nhận để planner quyết, KHÔNG tự sửa.

## 6. Adoption risk

| Rủi ro | Mức | Ghi chú |
|---|---|---|
| MSDK V4 iOS đã ngừng phát triển (4.16.2 là bản cuối, zip build 2022-10-25; repo master không ra version mới) | Trung bình — nhưng **chấp nhận được**: đây là version duy nhất hỗ trợ Mini 2 + iOS V4, dự án đã chốt | V5 (MSDK V5) không hỗ trợ Mini 2 — đúng như bối cảnh đã chốt |
| Sample ObjC trong repo **cũ hơn** header 4.16.2 (`.gimbal` singular đã removed) | Thấp nếu chỉ tin Swift sample + header | Đã nêu §2 |
| Doc DJI online (developer.dji.com) có thể khác header | Thấp | Header + zip chính hãng là nguồn thắng; không cần web |
| `GPSSignalLevel` enum name Swift bridging không chắc (case `DJIGPSSignalLevel0`…) | Thấp | Dùng `.rawValue` so sánh thay vì tên case |
| DJI docs nói compass "True North" — thực tế là compass-north (độ lệch từ từ vài độ tùy calibration/địa điểm) | Thấp-TRung bình cho geolocation | Accept cho HUD; ghi vào docs sau này; test đối chiếu la bàn thực |

## 7. Việc cần test thực (không chốt được từ doc)

1. **Dấu pitch gimbal**: chúi gimbal xuống → pitch âm hay dương? Đối chiếu luôn với convention của `NOMINAL_PITCH_DEG`/`CameraPose` trong `tactical_geolocation.py` (file này ngoài phạm vi đọc của task này) → nếu ngược dấu thì flip 1 dòng phía Swift.
2. Range pitch Mini 2 (marketing ~[-90°, 0°]?) — không nằm trong SDK; app chỉ report giá trị đọc được, không cần range.
3. Delegate push có về main thread không; `didUpdateState` đúng 10Hz như doc.
4. `fc.compass.heading` cập nhật đều khi chỉ pull (không register compass listener) — ObjC demo đọc trong didUpdateState nên nhiều khả năng OK; fallback: keyed listener `DJIFlightControllerParamCompassHeading`.
5. Swift enum case names (`DJIGPSSignalLevel`), `DJIAttitude`/`DJIGimbalAttitude` struct bridging — compile trên Mac/CI phase-03 sẽ lộ ra ngay.

## 8. Unresolved questions

1. Pitch: sign convention MSDK vs convention `CameraPose`/`NOMINAL_PITCH_DEG` của dự án — cần test thực + đọc `tactical_geolocation.py` (người được phép làm việc đó).
2. Ai consume UDP `pitch`? `build_uav_pose` hiện không đọc → có sửa laptop side (phase nào?) hay acceptance criteria đổi thành "hết NOMINAL **alt**"? Planner quyết.
3. Gate GPS: ngưỡng `GPSSignalLevel >= 3` là khuyến nghị kỹ thuật (hover được); plan chỉ nói "có fix" — cần planner chốt ngưỡng (>=2 cũng hợp lý, rộng hơn).
4. `DJIFlySafeDatabaseResource` pod: có cần thêm ngay cho register sạch sẽ trên máy thật không (sample có, plan chốt 2 pods)?
5. Toolchain Xcode build được SDK 4.16.2 (era Xcode 13/14) trên CI macOS mới — ngoài phạm vi task này (phase-03), nhưng nên verify sớm vì là rủi ro lớn nhất của cả plan.

## Phụ lục: vị trí evidence chính

- Headers: `/tmp/dji-sdk-zip-261210/iOS_Mobile_SDK/DJISDK.framework/Headers/{DJIFlightControllerState.h, DJIFlightController.h, DJIFlightControllerKey.h, DJICompass.h, DJIGimbal.h, DJIGimbalState.h, DJIGimbalBaseTypes.h, DJIFlightControllerBaseTypes.h, DJIAircraft.h, DJIBaseProduct.h, DJIBaseComponent.h, DJISDKManager.h, DJIKeyManager.h, DJIKey.h, DJIKeyedValue.h, DJIVideoFeeder.h, DJICamera.h}`
- Samples: `/tmp/dji-msdk-research-261210/Sample Code/{SwiftSampleCode/DJISDKSwiftDemo/{Services/ProductCommunicationManager.swift, StartupViewController.swift, KeyedInterfaces/KeyedInterfaceViewController.swift, Missions/TimelineMissionViewController.swift, Camera/VideoPreviewerAdapter.swift}, ObjcSampleCode/DJISdkDemo/Demo/{FlightController/Compass/FCCompassViewController.m, Gimbal/PushInfo/GimbalPushInfoViewController.m, DemoUtility/DemoComponentHelper.m}}`
- Docs sinh: `/tmp/dji-msdk-research-261210/docs/API Reference/Components/{KeyManager, Gimbal, FlightController, Camera, Compass}/`
- Dự án (chỉ đọc): `tactical_telemetry_feed.py`, `tactical_targets.py`, `plans/261210-1642-msdk-ios-telemetry-app/phase-02-ios-app-mvp.md`