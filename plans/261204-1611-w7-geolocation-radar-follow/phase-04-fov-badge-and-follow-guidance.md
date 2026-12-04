# Phase 04 — FOV badge ("trong/ngoài tầm nhìn") + follow guidance HUD

## Context Links

- Spec: `../261015-1637-phase5-3-month-roadmap/phase-04-fov-patrol-and-integration.md:30,40-41,72-73,122-126,145`
- Quyet dinh 11/16 (bo cone ve minimap, GIU badge text): `../261015-1637-phase5-3-month-roadmap/plan.md:42`
  + commit `d03ac0c5` (da xoa `CAM_FOV_DEG`/`_cone_points`/`_in_fov` khoi renderer)
- PDR AC6 + §7 step 3: `../../docs/project-overview-pdr.md:90,114`
- Geometry da san: `tactical_geolocation.py` (`point_in_camera_view`, phase 01)
- Renderer: `../../tactical_hud_renderer.py:34-39` (`_text`), `:140-161` (`draw_alert_bar`),
  `:164-196` (`render_hud`) — hien **196 dong**, phase 03 nen xuong ~185
- Follow guidance: phase-04:36-39 (variant B = HUD chi huong + khoang cach cho phi công)

## Overview

- **Priority:** P1 · **Status:** pending · **Effort:** 2h · **Blocked by:** Phase 01, Phase 03
- 2 thanh phan HUD moi, dat trong module **rieng** (`tactical_hud_badges.py`) de renderer khong vuot 200 dong:
  1. **Badge FOV**: "MUC TIEU TRONG TAM NHINH" / "MUC TIEU NGOAI TAM NHINH" (treng/vang,
     tren cung, giua) — geometry = `point_in_camera_view` (phase 01), **khong** da giac.
  2. **Follow guidance (variant B)**: khi `--follow` va co target nguy hiem trong
     `warn_range` → HUD in huong + khoang cach tu UAV den target cho **phi công bay tay**,
     + in danh sach waypoint route ra console 1 lan luc khoi dong.
- Variant A (MAVLink GOTO) **NGOAI PHAM VI** (B2 chua verify). Interface
  `uav_route.follow_waypoint()` (phase 05) giu cho A them sau khong phai viet lai.

## Key insights

1. **Khong con cone ve tren minimap** — commit `d03ac0c5` da xoa no theo quyet dinh user
   11/16 (roadmap `plan.md:42`). W7 **khong** tao lai `tactical_uav_fov.py`/`fov_cone`
   (phase-04:63,94 con ghi dau vet do) — badge chi la **text**, re (< 0.1ms), khong fillPoly.
2. **Thong nhat FOV 60° vs 90° (OQ2)**: 90°/~300m la thong so cua *cone ve minimap* da
   bo. Con badge = **camera that** → dung `NOMINAL_FOV_DEG = 60.0` (nominal, B1 do sau) +
   `MAX_RANGE_M = 300.0` (chan ray xa). **Mot nguon duy nhat** = `CameraPose` cua phase 01
   → badge, geolocation va sim cung mot bo so, khong lech nhau. Neu user muon badge theo
   "vung phu 90°" → chi doi `--cam-fov 90`, khong sua code.
3. **Badge chi co nghia khi pose va detection khong hoa quan** — da phan tich:
   - Detected trong frame + `--geo` ON → ground position round-trip ve pixel cu → badge
     luon "TRONG" (self-consistent, dung nhung khong thong tin).
   - **Badge flip-that** khi: (a) UAV quay/dich chuyen nhanh — pose 1Hz (UDP) bi tre hon video 15–30 FPS; (b) gimbal pitch that khac `--cam-pitch` (Mini 2 co gimbal 3 truc
     **dieu huong duoc**, khong co dinh — spec phase-04:47 gia dinh "pitch = gắn cố định");
     (c) target chi co tren radar (afterglow blip, phase 03) chua duoc detect lai;
     (d) `--geo` OFF (khong pose) → khong the xac dinh → badge = "NGOAI/KHONG XAC DINH".
   → **Demo/phai test phai la (a)/(c)**: phase 05 sim cho UAV quay huong khac target →
   badge flip. Khong test badge bang "detected target" thuong (se luon True, fake-pass).
4. **Chu khong dau la bat buoc, khong phai lua chon**: `cv2.putText` + font HERSHEY
   (`tactical_hud_renderer.py:38-39`) **khong** ve duoc dau tieng Viet (da xac nhan bang
   cach renderer hien dang ASCII hoa toan bo: `"DICH"`, `"DONG DOI"`, `"AN TOAN - KHONG
   CANH BAO"` `:155,179`). Spec ghi "MỤC TIÊU TRONG TẦM NHÌN" → thuc te =
   `"MUC TIEU TRONG TAM NHINH"`. Font TTF (PIL) = dependency moi → bi loai theo rang buoc.
   **Console** (canh bao template, route waypoint) van dung dau day du (`tactical_slm.py:56`).
5. **Target nao de danh gia badge?** = target nguy hiem **gan nhat** — trung voi lua chon
   cua gater/SLM (`tactical_slm.py:138` `closest = min(alerting, ...)`). Neu khong co target
   nguy hiem → khong ve badge (khong ghi "NGOAI" vo nghia).
6. **Follow guidance (variant B) = 2 thong tin cho phi công**: `dist_m` (UAV→target) +
   `bearing_compass` (UAV→target) + ten waypoint dang bay. In console route 1 lan
   (khong lap moi khung — spam). HUD: 1 dong goc trai duoi, cap nhap moi khung (re).

## Requirements

**Functional**
- `tactical_hud_badges.py`:
  - `FOV_IN_TEXT = "MUC TIEU TRONG TAM NHINH"`, `FOV_OUT_TEXT = "MUC TIEU NGOAI TAM NHINH"`,
    `FOV_UNKNOWN_TEXT = "MUC TIEU KHONG XAC DINH TAM NHINH"` (khi `--geo` OFF).
  - `draw_fov_badge(frame, in_view)` → None/True/False/None(khong ve).
  - `draw_follow_guidance(frame, dist_m, bearing_compass, waypoint_label=None)` → 1 dong
    "FOLLOW: 45m HUONG DONG" (+ mui ten don gian bay theo bearing, tuy chon).
  - `follow_line(dist_m, bearing_compass) -> str` (pure, de test khong can ve).
- HUD: `--follow` flag; moi khung xac dinh target gan nhat → `point_in_camera_view(pose,
  target_ground, w, h)` → `draw_fov_badge`; khi `--follow` + target trong `warn_range` →
  `draw_follow_guidance` + in route 1 lan (`uav_route.patrol_route`, phase 05 — neu phase
  05 chua xong thi in route don gian tu `--uav-node` pose, khong chan phase nay).
- `render_hud(..., fov_in_view=None, follow_guidance=None)` → goi 2 ham badge (chi khi
  khac None) — renderer khong tu tinh toan geometry.

**Non-functional**
- `tactical_hud_badges.py` ≤ 120 dong; `tactical_hud_renderer.py` **≤ 200** sau phase nay.
- Chi import `cv2`, `math`, `tactical_geolocation` (khong import `tactical_slm` → khong
  keu `requests`; loc target do HUD lo).
- < 0.2ms/frame (2 lan `putText` + 1 mui ten) → khong anh huong AC8.
- Text HUD **ASCII hoa khong dau**; console text duoc dau day du.
- Comment vi khong dau, khong ref plan/phase/OQ.

## Architecture

```
HUD moi khung:
  tactical[] ──loc danger + side==enemy──► closest = min(distance_m)      (giong tactical_slm.py:138)
        │                                        │
        │ (co ground_latlon? phase 02)           │
        ▼                                        ▼
  point_in_camera_view(pose, ground, w, h)   follow_line(dist, bearing)  (khi --follow)
        │  = ground_to_pixel + in-frame            │
        ▼                                        ▼
  render_hud(fov_in_view=True/False/None,   draw_follow_guidance(frame, ...)
             follow_guidance="FOLLOW: ...")      → goc trai duoi, 1 dong
        │
        ▼
  tactical_hud_badges.draw_fov_badge / draw_follow_guidance  (frame in → frame out)
        ▼
  tactical_hud_renderer.render_hud  (gioi han: chi goi badge, khong tinh geometry)
```

## Related Code Files

**Create**
- `tactical_hud_badges.py` (~110 dong).

**Modify**
- `tactical_hud_renderer.py` — `render_hud` them 2 tham so `fov_in_view=None`,
  `follow_guidance=None` + 2 loi goi badge (≈ +8 dong); **khong** doi `draw_minimap`.
- `heretic_phase4_hud.py` — flag `--follow`; xac dinh `closest` danger target; goi
  `point_in_camera_view`; chuan bi `follow_guidance`; in route console 1 lan (khi `--follow`).
  Neu file vuot 230 dong → chuyen doan "chon target gan nhat + badge" sang
  `tactical_targets.py` (phase 02 so huu) thay vi them vao HUD.
- `test_telemetry_chain.py` — **khong** sua (legacy `render_hud` van mac dinh None → khong ve badge).

**Delete** — khong. (Khong tao `tactical_uav_fov.py` — cone da bo theo user 11/16.)

## Implementation Steps

1. `tactical_hud_badges.py`: text constants + `draw_fov_badge` (mau treng `GREEN`/vang
   `YELLOW` tai dung `tactical_hud_renderer.py:20-23` — import mau tu renderer de DRY,
   hoac dinh lai neu tao vong import; uu tien: badge import `_text` tu renderer? → **khong**,
   `_text` la ham private → viet 6 dong `put_text` rieng trong badge module, hoac doi `_text`
   thanh `put_text` public trong renderer (chon cach thu 2 — sach hon, 1 doi ten + 3 loi goi).
2. `follow_line(dist_m, bearing_compass, label=None)` → `"FOLLOW: 45m HUONG DONG"`
   (bearing compass → 8 huong: Bac/Dong-Nam/… ASCII khong dau).
3. `draw_follow_guidance` (1 dong + tuy chon mui ten don so voi bearing).
4. Renderer: doi `_text` → `put_text` (giu ham `_text` = alias 1 dong de khong pha test
   khac? khong co test nao goi `_text` → doi thang), them 2 tham so badge + goi.
5. HUD: flag `--follow`; ham nho `closest_danger_target(tactical)` (dùng `DANGEROUS_TARGETS`
   da import `:27`); goi `point_in_camera_view` khi `pose` co va co `ground_latlon`;
   truyen vao `render_hud` o ca 2 noi (`:230`, `:291`).
6. HUD: in route console 1 lan khi `--follow` (neu `uav_route` chua ton tai → in 5 waypoint
   tinh tu pose + ban kinh mac dinh `PATROL_RADIUS_M = 60.0`, import tu `uav_route` khi phase
   05 xong — giu 1 cho import duy nhat, khong nhan ban).
7. Verify: `py_compile` + `--sim --geo --follow` (PNG co badge + dong follow) +
   `test_telemetry_chain.py` PASS toan bo (>= 22 check) + `wc -l` renderer ≤ 200, badges ≤ 120.

## Todo List

- [ ] `tactical_hud_badges.py`: text constants ASCII (IN/OUT/UNKNOWN) + `follow_line()`
- [ ] `draw_fov_badge(frame, in_view)` — treng/vang/xam, vi tri tren cung giua, `_text` co bong dem
- [ ] `draw_follow_guidance(frame, dist_m, bearing_compass, label=None)` + `bearing_to_8way()`
- [ ] Renderer: `_text` → `put_text` (public) + cap nhat 3 loi goi noi bo
- [ ] Renderer: `render_hud(..., fov_in_view=None, follow_guidance=None)` + goi badge
- [ ] HUD: flag `--follow` + `closest_danger_target(tactical)` (loc `DANGEROUS_TARGETS` + `side=="enemy"`)
- [ ] HUD: goi `point_in_camera_view(pose, ground_latlon, w, h)` → `fov_in_view` (None khi khong `--geo`)
- [ ] HUD: `follow_guidance` khi `--follow` + target < `WARN_RANGE_M` (import tu renderer `:31`)
- [ ] HUD: in route console **1 lan** khi `--follow` (khong lap moi khung)
- [ ] HUD: badge + follow o ca nhap `--sim` (`:230`) va vong live (`:291`)
- [ ] Test badge (trong `test_geolocation.py` hoac file rieng): pose + target trong band → True; ngoai band/phia sau → False; `--geo` OFF → None (khong ve)
- [ ] Test `follow_line`: 45m/90° → "FOLLOW: 45m HUONG DONG"; bearing 0/45/90/…/315 → 8 ten ASCII
- [ ] Test ASCII-only: moi string trong `tactical_hud_badges.py` + `tactical_hud_renderer.py` khong chua ky tu dau tieng Viet (scan bang `unicodedata`/regex `[À-ỹ]`)
- [ ] Test renderer khong regression: `render_hud(...)` khong truyen badge → anh giong het truoc khi sua
- [ ] Chay: `test_geolocation.py`, `test_radar_blips.py`, `test_telemetry_chain.py`, `test_tracking.py`, `--sim`, `--sim --geo --follow`
- [ ] `wc -l`: renderer ≤200, badges ≤120, HUD ≤230

## Success Criteria

- `--sim --geo --follow` ra PNG co badge FOV + dong follow; badge **doi** trang thai khi
  sim quay UAV huong khac target (phase 05) — bang chung badge khong phai hard-code.
- `--sim` (khong `--geo`) → badge = "KHONG XAC DINH" hoac khong ve (chon 1 va ghi ro trong
  docs); anh con lai giong het cu.
- `test_telemetry_chain.py` PASS toan bo (>= 22 check) + `test_tracking.py` PASS (legacy `render_hud` khong doi).
- `grep -P "[À-ỹ]" tactical_hud_badges.py tactical_hud_renderer.py` → **0** ket qua
  (chi console/template moi duoc dau).
- `wc -l tactical_hud_renderer.py` ≤ 200 (module hoa bat buoc theo CLAUDE.md).
- Khong tao file cone/FOV moi tren minimap (xac nhan `git status` khong co
  `tactical_uav_fov.py`) — dung voi quyet dinh 11/16.

## Risk Assessment

| Risk | L | I | Mitigation |
|------|---|---|------------|
| Badge luon "TRONG" (self-consistent) → feature chet, demo gia | H | M | Test/phai sim phai gay lech pose (UAV quay) hoac dung blip afterglow; Success Criteria yeu cau badge **doi** trang thai |
| Pitch gimbal that khac nominal (Mini 2 gimbal dieu huong duoc) | H | M | `--cam-pitch` override + them `"pitch"` vao `OPTIONAL_FIELDS` (phase 02) de doc tu drone sau; ghi gioi han trong docs + journal |
| Chu co dau in ra man hinh → vo hieu (obox giong nhau) | M | M | ASCII-only test (todo list) + sample PNG xem bang mat truoc khi ket phase |
| Renderer vuot 200 dong | M | M | Badge nam o module rieng; renderer chi +8 dong goi; do `wc -l` o Success Criteria |
| vong import (badge ↔ renderer) | M | L | Badge khong import renderer; neu can `_text` → doi ten ham thanh public trong renderer truoc (buoc 4) |
| Follow guidance nhieu hon 1 dong → chat HUD | L | L | 1 dong + tuy chon mui ten; khong popup, khong modal |
| Nham xuong `--heading` (lich) thay `--uav-heading` (UAV) | M | M | Ten flag khac nhau ro + comment giai thich + test heading resolver (phase 02) |

## Security Considerations

Khong input mang moi; chi ve text tinh tren frame. Badge/follow text **khong** chua toa do
chi tiet (chi khoang cach + huong) → khong ro rui ro in toa do ra man hinh khi quay phim
demo (ghi hình demo = AC11, man hinh co the xuat hien trong bao cao).

## Next Steps

- Phase 05: sim tao lech pose (UAV quay) → badge flip that; `--follow` + route console dung
  `uav_route.py`; HUD publish estimate cho sim follow.
- W8: mode badge (FULL/POS-ONLY/LOCAL) cung module `tactical_hud_badges.py` (noi dung tu nhien, khong pha file nay).
