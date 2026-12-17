---
phase: 4
title: "Cone FOV + tuần tra UAV + tích hợp full 3 chế độ (M4)"
status: pending
priority: P1
effort: "2w"
dependencies: [phase-01, phase-02, phase-03]
---

# Phase 4: Cone FOV + tuần tra UAV + tích hợp full (M4)

## Overview

W7–W8: vẽ vùng phủ camera (cone FOV) của UAV lên minimap + **badge target trong/ngoài
tầm nhìn** + logic tuần tra + **chế độ follow: UAV bay theo vị trí mục tiêu**
(yêu cầu giảng viên 2026-10-16) — build variant B (route gợi ý bay tay + HUD chỉ hướng)
trước, chạy được mọi trường hợp; variant A (MAVLink upload mission / GOTO) chỉ viết thêm
nếu B2=yes khi UAV về tay (chưa rõ ngày, 2026-10-15).
**Khoảng cách target→lính = tam giác phân GPS** (GPS UAV + **alt** + góc chúi camera +
FOV + pixel → lat/lon target → khoảng cách 2D tới lính) — thay model pixel-scale phẳng
(`PIXEL_TO_METER`, `heretic_phase4_hud.py:29`, chỉ đúng khi UAV bay thẳng trên đầu +
chĩa xuống) vì UAV bay vòng quanh vị trí lính, không bay trên đầu.
W8: tích hợp full (tracking +
model 8 class + camera 360P + telemetry qua VPN) với 3 chế độ degradation và link-loss test.
M4 done = AC6 + AC8.

## Requirements

**Functional**
- Cone FOV: vị trí UAV (từ `TelemetryFeed`) + hướng bay → đa giác cone (FOV 90°, tầm ~300m)
  vẽ lên minimap, chuyển động theo UAV.
- Tuần tra: lộ trình waypoint (5 điểm) quanh vị trí người được bảo vệ. **Variant A**
  (MAVLink hỗ trợ — B2): upload mission tự động. **Variant B** (không hỗ trợ): route
  gợi ý vẽ trên minimap + danh sách console, phi công bay tay theo.
- **Follow mode** (yêu cầu giảng viên 2026-10-16): có target nguy hiểm trong `warn_range`
  → UAV bay theo vị trí ước tính của target — sim: `uav_patrol_sim.py` chuyển waypoint
  sang vị trí target mỗi tick (smoothing centroid track 5 khung); real: MAVLink GOTO
  (variant A) / HUD chỉ hướng + khoảng cách cho phi công (variant B). Target ra khỏi
  `warn_range` → UAV về route tuần tra.
- **FOV indicator**: target trong/ngoài cone FOV → badge HUD "MỤC TIÊU TRONG TẦM NHÌN" /
  "NGOÀI TẦM NHÌN" — dot-in-polygon test (rẻ, không ăn fps).
- **Khoảng cách target→lính (tam giác phân GPS)**: thay model pixel-scale phẳng
  (`PIXEL_TO_METER = 0.05` — chỉ đúng khi UAV thẳng trên đầu + chĩa thẳng xuống,
  tâm ảnh = lính). Model mới: pose UAV (lat/lon + **alt**) + camera (pitch, FOV) +
  heading + pixel target → **lat/lon target trên mặt đất** → khoảng cách + hướng tới
  lính (cả hai có GPS). Sai số kỳ vọng ±10–15% (do độ chính xác alt + FOV chi phối).
  Input: `alt` thêm vào payload UDP 8888; pitch = gắn cố định (đo 1 lần);
  **FOV + alt verify/đo khi UAV về → check-list B1**.
- 3 chế độ: **FULL** (video + vị trí) / **POS-ONLY** (mất video) / **LOCAL** (mất mọi link) —
  badge chế độ hiện trên HUD; chuyển chế độ ≤5s, không crash.
- `--sim` chạy full pipeline offline (route sim + video file).

**Non-functional**
- `TelemetryFeed` không đổi (TTL 5s là cơ chế degradation có sẵn).
- Không crash ở mọi tổ hợp link đứt/khôi phục.
- Chạy 10 phút liên tục trên laptop 4GB VRAM.

## Architecture

```
TelemetryFeed.relative_positions() (không đổi) ──► vị trí UAV (dx, dy)
hướng UAV: MAVLink (A) / 2 điểm GPS cách 5s (B) / --uav-heading (thủ công)
  → tactical_uav_fov.py: fov_cone(uav_xy, heading_deg, fov_deg=90, range_m=300) → polygon (dx, dy)
  → draw_minimap (tactical_hud_renderer.py:55) + tham số cone → fillPoly trong minimap

uav_patrol_sim.py: list waypoint (lat, lon) → interpol 5 m/s → phát UDP 8888 1Hz
  {"id":"uav","lat","lon","t"} (đúng format hardware-bom §5) → TelemetryFeed (closed loop sim)
  + vẽ đường route lên minimap
  Follow mode: có target trong warn_range → waypoint = vị trí target (centroid track,
  smoothing 5 khung) → UAV "bay theo" target; hết target → về route tuần tra

tactical_uav_fov.py: point_in_cone(target_xy, cone) → bool → badge HUD
  "MỤC TIÊU TRONG TẦM NHÌN" / "NGOÀI TẦM NHÌN"

tactical_geolocation.py (mới): uav_pose(lat, lon, alt) + (pitch, fov) + heading + pixel (u, v)
  → α = pitch + φ(v);  d = h·tan(α)  (h = alt)
  → target_xy = chân UAV (nadir) + d·(heading + ψ(u))  → (lat, lon) target
  → distance_m + bearing tới lính (2D mặt đất) — thay pixel-scale của
  calculate_tactical_telemetry (heretic_phase4_hud.py:41-57); interface gater không đổi
  (vẫn nhận distance_m + bearing)

Variant A only: uav_mavlink_controller.py (pymavlink): connect radio USB →
  MISSION_ITEM_INT upload → ARM + TAKEOFF → follow waypoint

Chế độ (heretic_phase4_hud.py):
  video_ok = cap.read() sống;  pos_ok = feed.fresh("uav")
  FULL = video_ok & pos_ok;  POS-ONLY = !video_ok & pos_ok;  LOCAL = !pos_ok
  → badge text qua renderer; TTL 5s tự vô hiệu dữ liệu cũ
```

## Related Code Files

**Create**
- `tactical_uav_fov.py` — `fov_cone(...) → [(dx,dy), ...]` (toạ độ equirectangular local, cùng hệ `tactical_telemetry_feed.py:79-80`) + hàm `draw_fov_cone(frame, ox, oy, px_per_m, cone)` + `point_in_cone(target_xy, cone) → bool` (FOV indicator) để renderer không phình.
- `uav_patrol_sim.py` — lộ trình waypoint, phát UDP 8888 1Hz (**+ trường `alt`**), vẽ route, **follow mode** (bay theo vị trí target).
- `uav_mavlink_controller.py` — **chỉ nếu variant A** (B2=yes); pymavlink.
- `tactical_geolocation.py` — tam giác phân GPS: `target_ground_pos(uav_latlon, alt, pitch_deg, fov, heading_deg, pixel) → (lat, lon)` + `distance_bearing(target, soldier) → (m, hướng)`.
- `test_degradation_modes.py` — bật full → kill video → kill telemetry → assert chuyển chế độ + không crash.

**Modify**
- `tactical_hud_renderer.py` — `draw_minimap` (`:55`) thêm tham số `uav_cone=None`; `render_hud` (`:129`) thêm `mode_text` badge + text **FOV indicator**.
- `heretic_phase4_hud.py` — tính heading + cone, truyền vào `render_hud`; phát hiện chế độ; flag `--uav-heading`; **khoảng cách target→lính qua `tactical_geolocation`** (thay pixel-scale); `make_sim_frame` chiếu ground truth → pixel (sim UAV bay vòng).

**Delete** — không.

## Implementation Steps

1. **W7d1** — `tactical_uav_fov.py`: `fov_cone(uav_dx, uav_dy, heading_deg, fov_deg=90.0,
   range_m=300.0)` → 5–7 điểm đa giác (đỉnh tại UAV); `draw_fov_cone(...)` alpha-blend.
2. **W7d2** — `tactical_hud_renderer.py:55` `draw_minimap`: thêm `uav_cone=None`;
   gọi `draw_fov_cone` sau khi vẽ chấm UAV.
3. **W7d3** — `heretic_phase4_hud.py`: heading = `atan2` của 2 vị trí UAV cách 5s trong feed
   (giữ buffer nhỏ); fallback `--uav-heading`; truyền cone vào `render_hud`.
   + `tactical_geolocation.py`: pose UAV + pixel → lat/lon target
   (α = pitch + φ, d = h·tan α); khoảng cách + hướng tới lính = 2D GPS
   (thay `calculate_tactical_telemetry` pixel-scale; interface gater không đổi).
4. **W7d4** — `uav_patrol_sim.py`: 5 waypoint quanh vị trí lính (bán kính 50–80m),
   tốc độ 5 m/s, phát UDP 8888 1Hz (format `hardware-bom.md` §5 **+ trường `alt`**);
   vẽ đường route (dashed) lên minimap. **Follow mode**: có target trong `warn_range` →
   waypoint = vị trí target (centroid track, smoothing 5 khung); hết target → về route
   (yêu cầu giảng viên 2026-10-16: UAV đi cùng theo vật thể).
5. **W7d5** — FOV indicator: `point_in_cone` + badge HUD; **variant tuần tra B build trước**
   (route gợi ý: route trên map + print danh sách waypoint console cho phi công + HUD chỉ
   hướng/khoảng cách khi follow) — chạy được mọi trường hợp, không phụ thuộc UAV.
   **Quy trình đo FOV + verify alt → check-list B1** (bay 30m, đánh dấu 2 điểm cách 10m,
   đếm pixel; nominal sim tới lúc đó: h=30m, FOV 60°).
   Nếu B2=yes (khi UAV về tay): viết thêm `uav_mavlink_controller.py`
   (pymavlink: connect `COMx`, upload MISSION, ARM, TAKEOFF, GOTO mục tiêu).
6. **W8d1** — `heretic_phase4_hud.py`: phát hiện chế độ FULL/POS-ONLY/LOCAL mỗi khung
   (rẻ: 2 flag boolean); badge qua `render_hud(mode_text=...)`.
7. **W8d2** — `test_degradation_modes.py`: source file + sender UDP → FULL; kết thúc file
   video → POS-ONLY; kill sender → LOCAL ≤5s; assert không crash, log chuyển chế độ.
8. **W8d3** — tích hợp full 10 phút: model 8 class (W4) + source 360P (W6) + telemetry VPN
   (W5) + FOV cone + **geolocation** (sim: chiếu ground truth → pixel; khoảng cách =
   tam giác phân GPS, không còn pixel-scale); ghi hình; kiểm tra badge + fps + không crash.
9. **W8d4** — bay thật (nếu UAV + trời cho phép): FOV theo hướng bay thật (AC6 real);
   nếu không bay được: sign-off bằng sim + bench, ghi lý do.

## Success Criteria

- [ ] `python heretic_phase4_hud.py --sim` + `uav_patrol_sim.py`: cone FOV hiện đúng hướng,
      di chuyển theo route waypoint — **AC6** (sim)
- [ ] Follow mode: `--sim` + target di động → UAV sim bay theo vị trí target (khoảng cách
      UAV→target giảm khi target tiến lại), hết target → về route — **AC6**
- [ ] FOV indicator: target trong cone → badge "TRONG TẦM NHÌN"; ngoài → "NGOÀI TẦM NHÌN" — **AC6**
- [ ] Geolocation: `--sim` UAV bay vòng (ground truth) → khoảng cách target→lính sai
      <15%, hướng đúng — **AC6** (nuôi gater `distance_m`, interface không đổi)
- [ ] Bay thật (nếu bay được): cone lệch hướng bay thực <45° — **AC6** (real)
- [x] `python test_degradation_modes.py` PASS: FULL→POS-ONLY→LOCAL, mỗi chuyển ≤5s, không crash — **AC5/AC8** (14/12: PASS 10/10 check, LOCAL sau 4.9s ≤ TTL 5s, không crash; `--sim` không đổi)
- [x] Chạy tích hợp 10 phút: ≥15fps, không crash, badge chế độ hiện — **AC8** (15/12 W8d3, GPU 2: model **6c** + clip K2 cyclops4 13.9 phút + telemetry + `--geo`; 24,990/24,990 frames, median **61.4 FPS** (min 30.0 sau warmup 5.3s), 0 traceback; `[MODE] - -> FULL` + badge; capture live FULL→POS-ONLY khi EOF. Lưu ý: số này là SERVER — AC8 laptop ✓ đo lại 17/12: FP16 median 30,3 (27,5–34,8) / FP32 median 24,5 (18,3–27,2) trên clip k2_4_combat, cả hai vượt ≥15 (đóng câu hỏi mở #3); phát hiện + fix bug heading-from-movement trong lúc chạy — xem weekly-261214-w5-w8.md)
- [ ] `git diff tactical_telemetry_feed.py` **additive-only** (~8 dòng: optional field `alt/hdg/pitch` + `extra()`; `fresh()`/`relative_positions()`/TTL không đổi ký nghĩa) — ràng buộc interface (nới 04/12: roadmap W7 yêu cầu `alt` vào payload)

## Risk Assessment

| Rủi ro | Mitigation |
|--------|-----------|
| Không có heading UAV (không MAVLink, GPS thưa/UAV đứng yên) | Heading từ 2 điểm cách 5s; UAV đứng yên → `--uav-heading` thủ công; ghi rõ giới hạn trong đồ án |
| MAVLink link không ổn định (variant A) | Fallback variant B (bay tay theo route gợi ý) — AC6 vẫn đạt qua sim + route; thời gian A chỉ là "nice to have" |
| `tactical_hud_renderer.py` vượt 200 dòng | Hàm vẽ cone tách sẵn trong `tactical_uav_fov.py`; renderer chỉ gọi |
| Chạy 10 phút OOM VRAM 4GB | YOLO `--cpu` (SLM giữ GPU) — fallback đã có từ Phase 4 cũ, stress test chính ở W10 |
| Bay thật bị thời tiết/sân bay chặn | PDR §7 cho phép "replay video 360P"; demo vẫn đạt AC11, ghi lý do không bay thật |
| Follow target jitter (vị trí target ước tính ±30–50%) | Smoothing centroid 5 khung; chỉ follow khi track ổn định (confidence ≥0.5, ≥10 khung); sim chấp nhận sai số, ghi rõ trong báo cáo |
| **alt/FOV của UAV được cấp chưa biết** (input của tam giác phân) | B1: đo khi UAV về (bay 30m, marker 10m, đếm pixel) + verify alt; tới đó sim dùng nominal h=30m, FOV 60°; re-verify thực trước W9; sai số ±10–15% truyền vào ngưỡng gater 100m → kiểm tra ở W8d3 |
