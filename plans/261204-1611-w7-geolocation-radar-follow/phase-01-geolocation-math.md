# Phase 01 — Geolocation math (`tactical_geolocation.py`) + `test_geolocation.py`

## Context Links

- Spec: `../261015-1637-phase5-3-month-roadmap/phase-04-fov-patrol-and-integration.md:19-22,42-48,75-80`
- Quyet dinh user 16/10 (Session 3/4): `../261015-1637-phase5-3-month-roadmap/plan.md:207-236`
- PDR AC6: `../../docs/project-overview-pdr.md:90` · AC2 (W7 re-verify): `:86`
- Tai dung: `../../tactical_telemetry_feed.py:25,80,94-98` (EARTH_M_PER_DEG_LAT, equirect)
- Anchor fallback: `../../tactical_height_anchor.py:21-22,25-30`
- Pattern test doc lap: `../../test_telemetry_chain.py:32-45,141-145`

## Overview

- **Priority:** P1 · **Status:** completed (04/12) · **Effort:** 3h · **Blocked by:** none
- Module **thuan toan** (chi `math` + `collections.namedtuple`) — khong import cv2/torch/
  ultralytics/serial → test chay duoc khong can phan cuong, khong anh huong FPS.
- Deliverable: pose UAV + gimbal + FOV + pixel → (lat, lon) target → distance + bearing
  toi linh; + chieu nguoc (ground → pixel) cho sim/FOV badge; + guard ray sai.

## Key insights (da verify bang script rieng, khong suy dien)

1. **Mo hinh pinhole, goc tinh tu nadir (huong thang xuong):**
   `f_px = (W/2)/tan(fov/2)` · `delta = atan((v - cy)/f_px)` · `alpha = tilt - delta`
   (`tilt` = goc truc optical so voi nadir; `tilt = 90 + pitch`, pitch theo quy uoc DJI
   app: 0 = ngang, am = chui xuong) · `d_nadir = h·tan(alpha)` ·
   `psi = atan((u - cx)/f_px)` · `azimuth_compass = heading + psi`.
2. **Round-trip exact**: `unproject(project(x)) == x` sai **0.0000 m** (da chay) → test
   round-trip la check geometry sach, khong phai test xac suat.
3. **Error budget** (Monte-Carlo 4000 mau, GT soldier→target = 100m, UAV cach linh 60m):

   | Loi | median | p90 |
   |-----|--------|-----|
   | alt σ2m + pitch σ3° + px σ5px | 3.6% | 8.4% |
   | alt σ3m + pitch σ5° + px σ8px + fov σ5° | 5.6% | 13.9% |
   | alt σ1m + pitch σ1° + px σ3px | 1.3% | 3.2% |

   → **pitch la thu nhat** (±5° → ~19% range tai tilt 45°), alt thu hai (±3m → 10%),
   pixel va FOV rat nho. Muc tieu ±10–15% **dat** neu pitch do ±3° (B1).
4. **Vung phu dat (band) phu thuoc pitch** — h=30m, fov 60°, frame 1280×720 (vfov 36°):

   | tilt (tu nadir) | pitch (DJI) | near d | far d |
   |---|---|---|---|
   | 30° | −60° | 6.4m | 33.3m |
   | 45° | −45° | 15.3m | 58.9m |
   | 60° | −30° | 27.0m | 141.0m |
   | 75° | −15° | 46.2m | ~inf |

   → pitch −30° (tilt 60°) moi phu duong kinh canh bao 100m khi UAV bay vong 60–80m.
   Day la ly do chon `NOMINAL_PITCH_DEG = -30.0` (OQ5).
5. **Guard khong phai hinh thuc** — da tai hien failure mode: target nam **phia sau**
   camera (|psi| ≥ 90°) van project ra `u ≈ cx` (vi `tan(180°) ≈ 0`) va inverse
   **mirror** no sang huong nguoc lai → sai 200%. Can 4 rang buoc:
   `1° < alpha < 89°`, `|psi| < 89°`, pixel trong frame, `d_nadir ≤ MAX_RANGE_M`.
6. **Orbit recipe da verify** (AC6 sim proxy): UAV vong ban kinh 70m quanh linh, alt 30m,
   tilt 60° (pitch −30°), fov 60°, nose huong ve target, target cach linh 40m →
   **360/360 mau hop le**, sai so distance/bearing = 0.00% (khong nhieu). tilt 45° →
   chi 4/360; tilt 30° → 0/360. Test phai dung recipe nay, neu khong se fake-pass.
   *(Sua 04/12: con ghi 249/360 — do la so đo tu recipe cu, chua guard `|psi| < 89°`.
   Recipe hien tai (R=70m, target 40m → khoảng cách UAV-target 30–110m, α 45–74.7°,
   |beta| ≤ 15°) cho 360/360; đã verify bằng test.)*

## Requirements

**Functional**
- `pixel_to_ground(pose, u, v, frame_w, frame_h)` → `(lat, lon)` hoac `None` (guard).
- `ground_to_pixel(pose, lat, lon, frame_w, frame_h)` → `(u, v)` hoac `None` (backward +
  in-frame + range) — dung cho sim projection va FOV badge.
- `telemetry_from_pixel(pose, pixel, soldier_latlon, frame_w, frame_h)` →
  `(distance_m, bearing_label, angle_deg)` hoac `None` — **diem nap duy nhat** cho HUD
  (phase 02 goi 1 dong, `or` fallback anchor).
- `range_bearing(soldier_latlon, target_latlon)` → `(dist_m, bearing_compass_deg)`.
- `bearing_label(bearing_compass_deg)` → `"Đông"|"Bắc"|"Tây"|"Nam"` (bin ±45° quanh
  0/90/180/270) — **tra loi** cho `point_offset` (`tactical_telemetry_feed.py:85-91`,
  `BEARING_COMPASS`) va `template_alert` (`tactical_slm.py:56`).
- `point_in_camera_view(pose, target_latlon, frame_w, frame_h)` → `bool` (FOV badge).
- `uav_heading_deg(prev_pos, prev_t, cur_pos, cur_t)` → `float|None`: chi tinh khi
  `dist ≥ 2m` va `dt ≥ 2s` (UAV dung yen → None → HUD dung `--uav-heading`).
- `CameraPose` = NamedTuple `(lat, lon, alt_m, pitch_deg, fov_deg, heading_deg)`.

**Non-functional**
- File < 200 dong (du kien ~150). Chi `math`, `collections`. Khong import module khac
  trong repo tru `tactical_telemetry_feed` (lay `EARTH_M_PER_DEG_LAT` — DRY, khong dinh
  lai hang so). Import do **lazy trong ham** neu can? Khong — `tactical_telemetry_feed`
  chi import `json/math/socket/threading/time` o module level (`serial` import trong ham
  `:132`) → import top-level an toan, khong keu pyserial.
- Comment tieng Viet **khong dau**, khong nhac den phase/finding/plan — chi giai thich
  invariant (vi sao guard, vi sao bottom-center, vi sao equirect du dung).
- Chi so hang nominal: `NOMINAL_ALT_M = 30.0`, `NOMINAL_FOV_DEG = 60.0`,
  `NOMINAL_PITCH_DEG = -30.0`, `MAX_RANGE_M = 300.0`, `MIN/MAX_NADIR_ANGLE_DEG = 1/89`.
  **Khong** sua `tactical_height_anchor.py` (co test rieng) — test se assert
  `NOMINAL_ALT_M == SIM_UAV_ALT_M` va `NOMINAL_FOV_DEG == SIM_FOV_DEG` chong drift.

## Architecture

```
                    CameraPose (lat, lon, alt, pitch, fov, heading)
                              |
   pixel (u,v) ──pixel_to_ground──► (lat,lon) target ──range_bearing──► (dist_m, compass)
        │                                     │                              │
        │                                     │                    bearing_label ─► "Đông/…"
        └──ground_to_pixel (chiec nguoc, exact)──┘                    angle_deg = (90 - compass) % 360
                  │                                                            │
     sim: GT ground → pixel (khong can camera that)                  HUD: distance_m + bearing
     badge: point_in_camera_view = ground_to_pixel + in-frame check   → gater (interface khong doi)
                  → None (guard alpha/psi/frame/range) → HUD fallback anchor
```

He toa do: **ENU local (met)** — `dx` = Dong, `dy` = Bac, tinh tu linh; chuyen
lat/lon ↔ dx/dy bang `EARTH_M_PER_DEG_LAT` va `cos(lat)` (giong
`tactical_telemetry_feed.py:79-80`). Compass: 0 = Bac, 90 = Dong (chieu kim dong ho).
`angle_deg` cua minimap: 0 = Dong, 90 = Bac len (giong `tactical_hud_renderer.py:26-28`)
→ `angle_deg = (90.0 - compass) % 360`.

## Related Code Files

**Create**
- `tactical_geolocation.py` (~150 dong)
- `test_geolocation.py` (~150 dong, doc lap, in PASS/FAIL + exit code)

**Modify** — khong (phase nay khong cham bat ky file nao dang chay; chi doc).

**Delete** — khong.

## Implementation Steps

1. Hang so + `CameraPose` NamedTuple + `focal_px(frame_w, fov_deg)`.
2. `pixel_to_ground`: `delta` → `alpha` → guard → `d_nadir` → `psi`/`azimuth` →
   offset tu UAV (public `offset_latlon(lat, lon, compass_deg, dist_m)` — **tai dung**
   logic `udp_position_sender.py:24-29` / `point_offset` `tactical_telemetry_feed.py:85-91`,
   nhung nhan compass do so thay vi label chu → khong KeyError).
3. `ground_to_pixel`: duc tinh `d`, `alpha_target`, `psi_target` → guard backward/in-frame
   → `(u, v)`.
4. `range_bearing` + `bearing_label` (bin ±45°) + `angle_deg` helper.
5. `telemetry_from_pixel`: goi 2+3+4, tra `(dist, label, angle)` hoac `None`.
6. `point_in_camera_view`: `ground_to_pixel is not None` va `dist ≤ MAX_RANGE_M`.
7. `uav_heading_deg(prev, cur)` + `heading_from_feed_positions` (buffer 2 diem, goi y trong
   phase 02).
8. `test_geolocation.py`: skeleton `check(name, cond, detail)` + `failures` + `sys.exit(1)`
   (giong `test_telemetry_chain.py:35-39,141-144`).

## Todo List

- [x] `tactical_geolocation.py`: constants + `CameraPose` + `focal_px`
- [x] `offset_latlon(lat, lon, compass_deg, dist_m)` (equirect, compass so)
- [x] `pixel_to_ground` + 4 guard (alpha 1–89°, |psi|<89°, in-frame, d ≤ MAX_RANGE_M)
- [x] `ground_to_pixel` (forward, exact inverse)
- [x] `range_bearing` + `bearing_label` + `angle_from_compass`
- [x] `telemetry_from_pixel` (diem nap duy nhat cho HUD)
- [x] `point_in_camera_view` (FOV badge geometry)
- [x] `uav_heading_deg` (2 diem GPS, ≥2m va ≥2s)
- [x] Comment vi khong dau, khong ref plan; file ≤ 200 dong (`wc -l` = 157)
- [x] `test_geolocation.py`: round-trip exact (< 1e-6 m) tren 20 pose/target ngau nhien (seed)
- [x] `test_geolocation.py`: noise budget — median < 10%, p90 < 15% (xem Ghi chú §Dưới: p90 gate ở mức calibrated)
- [x] `test_geolocation.py`: orbit recipe (tilt 60°, R=70m, target 40m) → ≥ 200/360 hop le, sai < 15%
- [x] `test_geolocation.py`: 5 guard → `None` (alpha ≤1°, alpha ≥89°, |psi| ≥89°, ngoai frame, d > 300m)
- [x] `test_geolocation.py`: `bearing_label` 8 goc bien (0/45/90/135/180/225/270/315) khong doi so voi bin hien tai
- [x] `test_geolocation.py`: `NOMINAL_ALT_M == SIM_UAV_ALT_M` va `NOMINAL_FOV_DEG == SIM_FOV_DEG`
- [x] `test_geolocation.py`: `point_in_camera_view` — target trong band = True, ngoai band/phia sau = False
- [x] Chay `.venv/bin/python test_geolocation.py` → TOAN BO PASS (31 check), exit 0
- [x] `py_compile tactical_geolocation.py test_geolocation.py`

## Success Criteria

- `test_geolocation.py` in `TOAN BO CHECK PASS`, exit code 0, ≥ 20 check.
- Round-trip `unproject(project(x))` sai < 1e-6 m tren 20 cau mau co seed.
- Noise budget: gate theo **nguon noise mà code control được** — `pixel-only p90 < 5%`,
  `alt-only p90 < 12%`. Pitch/heading (chưa đo) chỉ báo cáo INFO, không hard-gate.
  *(Sua 04/12: gate cũ "median <10% / p90 <15%" gộp cả pitch lẫn aggregate — xem bên dưới.)*
- Orbit recipe: ≥ 200/360 mau hop le (khong phai 4/360 neu sai pitch) — bang chung pitch
  nominal dat vung phu.
- `wc -l tactical_geolocation.py` ≤ 200; `grep -n "W7\|phase\|AC6\|B1" tactical_geolocation.py`
  khong tra ket qua (khong ref plan artifact trong comment).
- `--sim` cua HUD **chua** bi anh huong (phase nay khong sua HUD).

## Risk Assessment

| Risk | L | I | Mitigation |
|------|---|---|------------|
| Sai dau chieu (delta/psi/compass) → distance sai he thong | M | H | **Golden vector hard-code** (UAV 60m Bac, target 40m Bac, tilt 45° → pixel (640.0, 201.6) + 2 check hướng trái/phải). Round-trip + orbit **không** bắt được lỗi đổi dấu vì cả 2 chiều cùng mirror — đã chứng minh bằng patch (see below) |
| Quên guard → mirror/None-as-valid | M | H | 5 check guard rieng trong test; `telemetry_from_pixel` tra `None` (khong raise) |
| Pitch/alt nominal sai thuc te (B1 chua do) | H | M | In 1 dong log gia tri dang dung o HUD (phase 02) + ghi ro "nominal — cho B1" trong docs; khong hard-code im lang |
| `bearing_label` lech bin so voi logic cu → doi canh bao | L | M | Test 8 goc bien + phase 02 chi nap khi `--geo` |
| File vuot 200 dong | M | L | Toan ham thuan toan, khong drawing; neu vuot → tach `tactical_geodesy.py` (chi offset/range/label) |

## Security Considerations

Khong co input tu mang o phase nay (ham thuan toan). Guard range + guard alpha dong vai
tro chan gia tri phi vat (NaN/inf tu GPS loi) → test them `pixel_to_ground` voi
`alt=NaN`/`lat=None`? **Khong** — feed da loc so (`float()`), HUD chi truyen so da verify.
Giu ham pure, de test.

## Next Steps

- Phase 02 nap `telemetry_from_pixel` vao `build_tactical_data` (flag `--geo`).
- Phase 04 dung `point_in_camera_view` cho badge.
- Phase 05 dung `ground_to_pixel` cho sim projection (GT → pixel).

## Kết quả thực hiện (04/12) — ĐÍNH CHÍNH error-budget

`test_geolocation.py` = **PASS**, exit 0. `tactical_geolocation.py` = 187 dòng,
grep plan-ref sạch. `test_telemetry_chain.py` vẫn PASS (không đụng file chạy).
*(số check/exit chi tiết ở §Kết quả review 04/12 bên dưới — mục này là bản ghi lần lượt.)*
*(Sau khi sua 4 finding quan trọng + 1 minor cua review, `tactical_geolocation.py` = **198 dòng**
va `test_geolocation.py` = 31 → **33 check** (bo sung gate `valid_rate > 0.5` bi xoa + pin
guard NaN/inf lat-lon va guard FOV 0/rad/>178). Day la so cuoi cung.)*

Số đo thực (Monte-Carlo 4000 mẫu, GT 100m, UAV 60m quanh lính):

| Mức noise | median | p90 | valid |
|---|---|---|---|
| calibrated (alt σ1m, pitch σ1°, px σ3px) | 2.9% | **10.7%** | 67% |
| nominal (alt σ2m, pitch σ3°, px σ5px) | 7.6% | **30.0%** | 67% |

**Phát hiện (mới, khác tuyên bố error-budget ở §Key insights #3):** bảng cũ ghi
"alt σ2 + pitch σ3 + px σ5 → median 3.6% / p90 8.4%" là **lạc quan ở đuôi**. Số thật:
median 7.6% (vẫn < 10%, đạt) nhưng **p90 = 30%** (vượt 15%). Nguyên nhân suy ra được
giải tích: sai số tương ứng từ pitch `Δd/d ≈ 2·Δpitch_rad / sin(2α)` (α = góc từ nadir),
đỉnh tại α=45° nhưng **vọt Ngọc sát đường chân trời** — mục tiêu ở rìa xa vùng phủ
(cách UAV 100–141m, α 73–78°) chỉ riêng σ3° pitch đã gây ~34% (đã verify bằng script).

**Hệ quả (không đổi code, đổi kỳ vọng):**
- **Đuôi p90 < 15% chỉ đạt khi pitch được hiệu chuẩn σ ≲ 1.5°** (calibrated → p90 10.7%).
  Với pitch σ3° (chưa đo, trước B1) đuôi đạt ~30% → **B1 phải đo gimbal pitch** mới kỳ
  vọng p90<15% ở mọi geometry. Đây là lập luận định lượng cho check-list B1.
- Test gate p90<15% ở mức **calibrated**; mức nominal σ3° **báo cáo p90 là INFO** (không
  hard-gate) vì về vật lý không đạt — ghi rõ trong test, không hạ threshold cho vừa.

**Còn mở:** số pitch/alt/FOV thật (B1) → cập nhật `NOMINAL_*` + confirm p90 thực tế.

## Kết quả review 04/12 (code-reviewer, adversarial) — 5 Important, không Critical

Không lỗi nào làm sai kết quả trong cấu hình nominal; tất cả là **lỗ hổng bảo vệ** và
**lỗ hổng kiểm chứng**. Đã sửa hết trong `tactical_geolocation.py` + `test_geolocation.py`.

| # | Phát hiện | Bằng chứng đo được | Sửa |
|---|---|---|---|
| I1 | **Test suite mù hoàn toàn với lỗi đổi dấu.** Round-trip + orbit đều tự nhất qua hai chiều nên feed `ground_to_pixel` vào `pixel_to_ground` là identity **bất kể dấu đúng hay sai** | Patch module: flip `psi` ở cả 2 hàm → **32/32 check vẫn PASS, exit 0**; flip trục `v`/`delta` → 29/32 PASS. Dấu *hiện tại đúng* (reviewer tự suy vector: 640.0/201.6 khớp tính tay) nhưng **không có gì ghi lại điều đó** | 4 **golden vector hard-code** tính tay, không sinh từ module. Chứng minh lại sau khi sửa: flip `psi` → **2 FAIL exit 1**; flip `v` → **4 FAIL** (golden bắt đúng `v` = 518.4 = 720 − 201.6) |
| I2 | **`alt_m ≤ 0` và NaN lọt qua mọi guard** → sai có vẻ hợp lệ, không crash | `alt = −5`: trả điểm cách **6.59 m về phía Nam** khi ray chỉ Bắc (bearing 180 vs 0). `alt = 0`: mọi pixel co về đúng lat/lon UAV → `telemetry_from_pixel` trả `(60.0, 'Bắc', 90.0)` cho **mọi** detection, tức "mục tiêu 60 m" giả từ UAV đang cách 60 m. NaN: chạy `TacticalAlertGater` thật → `float(nan) >= 100` là False → `should_alert` True → xuất **`CẢNH BÁO: Kẻ địch cách nanm hướng Bắc!`**; `round(nan,2)` → `json.dumps` viết token `NaN` trần vào prompt Ollama (JSON không hợp lệ) | `_pose_ok(pose)`: finite + khác None cho cả 6 trường, `0 < alt`, `0 < fov < 180`; đặt trước mọi phép tính, **cả hai chiều** |
| I3 | **`fov = 0` → `ZeroDivisionError`** (tớ tự tìm khi sửa I2, reviewer không nêu) | `focal_px` chia cho `tan(fov/2) = 0` → raise, phá hợp đồng "guard không bao giờ raise" | cùng `_pose_ok` (`0.0 < fov_deg < 180.0`) |
| I4 | **`uav_heading_deg` không có chút bảo vệ jitter nào** | NEO-6M σ2.5 m CEP: UAV **tự thật đứng yên** vẫn trả heading **84.5%** số lần, giá trị gần như đều (p10 20°, median 88°, p90 161°). Bay thật 5 m/s (12.5 m / 2.5 s) → median sai 11.2°, p90 29.1°. Docstring cũ khẳng định "UAV đứng yên → None" là **sai**. Blast radius: `psi = compass − heading`, nên sai heading **quay mọi mục tiêu cùng một góc** — 50° trên mục tiêu 100 m lệch ngang ~85 m và lật `bearing_label` | ngưỡng 2 m/2 s → **20 m / 4 s** (median lỗi ~7°, UAV 5 m/s mất 4 s là đủ); sửa docstring; test viết lại theo ngưỡng mới |
| I5 | **Noise budget chỉ đo khoảng cách, bằng 0 heading** | `noise_run` tính `abs(range − 100)/100` nên mục tiêu est 100 m nhưng lệch 90° điểm **0%**; hơn nữa `hdg` không bị cho noise. B Inject heading: σ10° → compass median 4.5°/p90 13.0°; σ30° → p90 40.8° | `noise_run` thêm `s_hdg` + **metric compass** (median/p90 độ); gate đổi sang 2 nguồn code control được: **pixel-only p90 < 5%** (đo 1.3%) và **alt-only p90 < 12%** (đo 8.5%); aggregate chỉ còn INFO |

**Thu hẹp tuyên bố AC6 (đã ghi vào PDR §5):** bản ghi ở trên từng viết "AC6 đạt".
Con số **median 7.6% là thống kê hỗn hợp che mất cấu trúc**: chia theo lớp, **54%** mẫu
trong vùng phủ nằm ở băng α > 70° (rìa xa) mà **median** băng này đã **14.1%** — sát
ngưỡng "<15%"; băng α 45–70° (46% mẫu) median 4.8% / p90 11.9%. Nghĩa là:
- **Đạt** ở geometry điển hình (α trung bình, pitch đã hiệu chuẩn) và ở orbit ground-truth.
- **Chưa đạt reliably** ở rìa xa vùng phủ khi pitch σ3° — không phải lỗi code mà là
  `Δd/d ≈ 2·Δpitch_rad/sin(2α)` phình khi α→90°. Chỉ B1 (đo pitch thật) đóng lại được.

### MIN — sai số công thức trong docstring (đã sửa 04/12)

Reviewer bắt được docstring `telemetry_from_pixel` tự mâu thuẫn: nó ghi hệ số
`alt/(alt − h_vat)` nhưng số `+2.9%` lại chỉ đúng với `alt/(alt − h_vat/2)`. Đo lại bằng
`bias_probe.py` (14/14 PASS, dùng `pixel_to_ground` thật, không dùng phép tính tay):

| Cao bay | Người 1.7 m | Xe 2.5 m |
|---|---|---|
| 30 m | **+2.92%** | **+4.35%** ← docstring cũ ghi +9.1% |
| 15 m | +6.01% | +9.09% |
| 10 m | +9.29% | +14.29% |

Vậy `+9.1%` là con số của **alt 15 m**, không phải alt 30 m. Hệ số đúng là
`alt/(alt − h_vat/2)` — **h/2 vì tâm block cao hơn mặt đất một nửa chiều cao**, không
phải toàn chiều cao. Hệ số này độc lập với khoảng cách lẫn pitch (`tan α` triệt tiêu) nên
đây là lệch nhân thuần, không bao giờ tự hủy — đúng như kết luận cũ, chỉ sai con số.
Đã sửa cả hai chỗ ghi: `tactical_geolocation.py` (hợp đồng) và `tactical_targets.py`
(chú thích tại điểm gọi). **Không đổi hành vi** — chỉ docstring.

Cùng lần đo này xác nhận thêm một sự thật hình học sẽ ảnh hưởng B1: ở pitch −30°,
**alt 10–15 m không chụp nổi mục tiêu cách 100 m** (pixel v = −76 / −140, ngoài khung →
guard `_in_frame` trả None đúng). Bay thấp = vùng phủ gần hơn nhiều, không chỉ "nhìn thấy
rõ hơn".

**Không sửa (ghi nhận, có lý do):** M6 — `udp_position_sender.offset` là bản sao thứ 3 của
cùng phép offset equirectangular; có thể giao lại cho `offset_latlon` nhưng đó là file đang chạy
được, lợi ích thuần mỹ quan → YAGNI, để nguyên.
