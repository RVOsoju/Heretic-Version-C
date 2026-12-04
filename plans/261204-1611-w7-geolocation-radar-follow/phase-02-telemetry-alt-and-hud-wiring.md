# Phase 02 — UDP `alt` (+`hdg`) + HUD pose wiring + modularize HUD

## Context Links

- Spec: `../261015-1637-phase5-3-month-roadmap/phase-04-fov-patrol-and-integration.md:42-48,54,100-102,112-116,151`
- RoR "feed khong doi + alt optional": `../261015-1637-phase5-3-month-roadmap/plan.md:29-30`
- PDR S4 (la ban drone correct bearing): `../../docs/project-overview-pdr.md:52`
- Firmware payload: `../../docs/hardware-bom.md:110-126` (JSON `:118`)
- Code hien tai: `../../tactical_telemetry_feed.py:39,42-52,62-67,69-82`
  · `../../heretic_phase4_hud.py:34,46-63,66-93,96-104,107-123,181-183,198-212,274-299`
  · `../../udp_position_sender.py:19,24-29,83-84`
  · `../../tactical_tracker.py:25-30,52-58`

## Overview

- **Priority:** P1 · **Status:** pending · **Effort:** 4h · **Blocked by:** Phase 01
- 3 VIỆC trong 1 phase (cung nhom file `heretic_phase4_hud.py` → khong tach duoc):
  1. **Transport**: them truong optional `alt` (+ `hdg` tuong lai) vao payload UDP 8888,
     doc additive trong `TelemetryFeed` — khong doi `fresh()`/`relative_positions()`/TTL.
  2. **Modularize**: `heretic_phase4_hud.py` dang **307 dong** (da > 200) va se them ~50 →
     tach phan "build tactical data per frame" sang `tactical_targets.py` **truoc khi** noi
     geolocation, khong de file phinh ~430 dong.
  3. **Geolocation wiring**: flag `--geo` (mac dinh OFF) + pose UAV moi khung +
     `telemetry_from_pixel` thay pixel-scale, fallback anchor khi thieu du lieu.

## Key insights

1. `TelemetryFeed._listen` (`:42-52`) chi luu `(lat, lon, recv_time)`; `alt` bi mat tai
   day. Sua **additive**: thu gom cac truong tuy chien vao `self._extra[id]`, them accessor
   `extra(node_id, name, max_age_s)` — cung TTL `STALE_AFTER_S` (`:23`) nhu `fresh()`.
   Mot lan sua nay phuc vu ca `alt` (W7) lan `hdg` (la ban drone Mini 2, PDR:52) → khong
   phai mo file "khong duoc dung" nay lan thu hai.
2. **Backward-compat 2 chieu**: (a) gui cu khong `alt` → `extra()` tra `None` → HUD dung
   nominal/fallback; (b) nhan cu khong doc `alt` → payload van hop le (JSON them key khong
   lam mat du lieu). Firmware ESP32 chua viet (`hardware-bom.md:110`) → sua docs §5 ngay
   de firmware viet sau dung format.
3. **Ground-contact pixel = bottom-center** `(x1+x2)/2, y2` (`heretic_phase4_hud.py:76`
   da co `x1,y1,x2,y2`) — chan vat can dung tren mat dat, khong phai centroid (centroid
   cua nguoi 1.7m o 30m bay = ~0.85m tren mat dat → sai he thong ~+8m range).
4. **`tracker.update` phai nhan distance hieu luc** (`heretic_phase4_hud.py:89`):
   `TrackStore.approach()` = `(d0-d1)/dt` tu `dist_m` da luu (`tactical_tracker.py:52-58`)
   → truyen distance GPS (neu co) thi approach tu dong theo GPS (PDR:86 AC2 "W7 re-verify
   tren tam Giac phan GPS"). `velocity()` (px × scale) khong doi.
5. **3 tang degradation** (khong can state machine W8):
   `--geo` OFF → anchor (hanh vi cu 100%) · `--geo` ON + du pose → GPS triangulation ·
   `--geo` ON + thieu mot mon → nominal (alt/pitch) hoac anchor (khong co vi tri UAV /
   ray invalid) + **log 1 lan** (khong log moi khung — spam console, an FPS).
6. **Heading UAV ≠ heading linh**: `--heading` (`heretic_phase4_hud.py:181-183`) = huong
   **linh** ( xoay radar, da co). Moi truong `--uav-heading` = huong **mui UAV/camera**
   (azimuth camera→target). Dat ten khong trung lap, comment giai thich ro.
7. **Flicker risk (da nhan dien, chua fix)**: distance chuyen giua 2 model (GPS ↔ anchor)
   trong cung track co the khich gater bao lai (`tactical_slm.py:91-102` nguong −10m/−1m).
   W7: **do va ghi** (dem so lan doi model trong sim), chua them stickiness — neu sim cho
   > 2 lan/10s thi moi them sticky per-track (1 dong state), khong pre-build (YAGNI).

## Requirements

**Functional**
- `TelemetryFeed.extra(node_id, name, max_age_s=STALE_AFTER_S)` → `float | None`;
  `OPTIONAL_FIELDS = ("alt", "hdg", "pitch")` — chi luu truong nam trong bang, con lai bo
  qua. `alt` = co nguoi tieu dung ngay (geolocation); `hdg` (la ban drone Mini 2 HMC5883,
  PDR:52) va `pitch` (gimball 3 truc dieu huong duoc → pitch that thay vi `--cam-pitch`
  co dinh) = **dat cho truoc, chua co nguoi tieu dung o W7** — ly do: file nay duoc coi
  la "khong sua", mot lan them tuple nay tranh lan sua thu hai (khong phai tinh nang moi,
  chi la 1 tuple + comment).
- `udp_position_sender.py --alt FLOAT` (mac dinh `None` = **khong** gui key `alt` → payload
  cu nguyen ven) + `--hdg FLOAT` (tong tu, cho bench la ban drone).
- HUD flags: `--geo` (bat triangulation) · `--uav-node` (mac dinh `"uav"`) ·
  `--cam-alt FLOAT` (None → doc `extra("uav","alt")` → None nhat `NOMINAL_ALT_M`) ·
  `--cam-fov FLOAT` (mac dinh `NOMINAL_FOV_DEG`) · `--cam-pitch FLOAT` (mac dinh
  `NOMINAL_PITCH_DEG`, quy uoc DJI: 0 = ngang, am = chui xuong) ·
  `--uav-heading FLOAT` (compass, override thu cong khi UAV dung yen/khong la ban).
- `build_tactical_data(..., pose=None)` → khi `pose` khac None, moi box goi
  `telemetry_from_pixel(pose, ((x1+x2)/2, y2), soldier_latlon, w, h)`; ket qua khong None
  → dung `(distance_m, bearing, angle_deg)` + luu `t["ground_latlon"]`; None → giu nguyen
  duong anchor cu. `pose=None` (mac dinh, `--geo` OFF) → **hanh vi cu dang 100%**.
- Log 1 lan khi vao vong loop: `[GEO] ON alt=30.0m pitch=-30 fov=60 heading=<nguon>`
  hoac `[GEO] OFF — dung object-height anchor`.

**Non-functional**
- `tactical_telemetry_feed.py` 142 → ≤ 160 dong; `heretic_phase4_hud.py` 307 → **≤ 230**
  sau khi tach `tactical_targets.py` (≤ 180 dong) + them wiring.
- Khong doi chu ky ham nao ma test dang goi: `enemies_payload`, `minimap_units_from_feed`,
  `make_sim_frame`, `calculate_tactical_telemetry` (van ton tai, duoc import lai tu
  module moi → `test_telemetry_chain.py:17` va `test_tracking.py:22` **chi doi duong dan
  import**, khong doi logic).
- Template alert + gater + SLM: **khong cham** (kenh template van chinh, 0ms).
- Comment vi khong dau, khong ref plan/phase/finding.

## Architecture

```
ESP32/sim: {"id":"uav","lat","lon","t", "alt":30.0, "hdg":137.0?}   (alt/hdg optional)
     │ UDP 8888
     ▼
TelemetryFeed._listen ──► _latest[id]=(lat,lon,t)   (cu, khong doi)
                     └──► _extra[id]={"alt":..,"hdg":..}  (moi, additive)
     │                                  │
     │ fresh(id) → (lat,lon)|None       │ extra(id,"alt") / extra(id,"hdg") → float|None
     ▼                                  ▼
relative_positions(soldier) ──► radar    build_uav_pose(feed, args, now) → CameraPose|None
                                          heading: args.uav_heading > extra("hdg") > 2 diem GPS
     │                                                 │
     └────────────────────────────┐                    ▼
                                  │            build_tactical_data(..., pose=pose)
                                  │              per box: bottom-center pixel
                                  │                → telemetry_from_pixel → (dist, label, angle)
                                  │                → None → height_anchor_scale (cu)
                                  ▼                    │
                        render_hud(...)          tracker.update(tid, ts, cx, cy, dist_hieu_luc, scale)
                                                      │
                                            enemies_payload → gater → template alert (KHONG DOI)
```

## Related Code Files

**Create**
- `tactical_targets.py` (~170 dong): chuyen tu HUD — `PIXEL_TO_METER`, `SOLDIER_GPS`,
  `is_friendly`, `calculate_tactical_telemetry`, `build_tactical_data`, `enemies_payload`,
  `minimap_units_from_feed` + moi `build_uav_pose(feed, args, now)`, `resolve_uav_heading(...)`.
- `docs/` — khong (chi `docs/hardware-bom.md` sua §5).

**Modify**
- `tactical_telemetry_feed.py` — `_extra` + `OPTIONAL_FIELDS` + `extra()` + docstring
  (ghi `alt`/`hdg` optional, gui cu van chay).
- `heretic_phase4_hud.py` — import tu `tactical_targets` (giu ten symbol de test import
  lai duoc nhat: `from tactical_targets import build_tactical_data, enemies_payload, ...`),
  flags moi, goi `build_uav_pose` moi khung, truyen `pose` vao `build_tactical_data`.
- `udp_position_sender.py` — `--alt`, `--hdg` (chi gui khi duoc truyen).
- `test_telemetry_chain.py` — doi import (`:17`) + them 3 check `alt`.
- `docs/hardware-bom.md:110-126` — §5: payload them `alt` (m) va `hdg` (deg) **optional**,
  ghi ai gui (node GPS = alt tu ap ke; drone = la ban), va "thieu truong nay → HUD tu
  fallback, khong crash".

**Delete** — khong (ham cu duoc chuyen, khong xoa hanh vi).

## Implementation Steps

1. `tactical_telemetry_feed.py`: them `OPTIONAL_FIELDS`, `self._extra = {}` (`:39` canh
   `_latest`), trong `_listen` sau khi parse: gom `{k: float(v) for k, v in pkt.items() if k
   in OPTIONAL_FIELDS}` (try/except `ValueError, TypeError` → bo qua gia tri rac, van giu
   vi tri); them `extra()`; cap nhat docstring dau file.
2. Tach `tactical_targets.py`: cut-toan-bo 7 symbol tren tu HUD (`:34-123`) + comment giu
   nguyen; HUD thay bang import. **Chay ngay** `test_telemetry_chain.py` + `test_tracking.py`
   + `--sim` → phai y het cu (baseline truoc khi them bat cu logic moi nao).
3. `udp_position_sender.py`: them 2 flag; chi `json.dumps` khi `args.alt is not None`.
4. `tactical_targets.py`: `resolve_uav_heading(args, feed, hist, now)` — thu tu
   `args.uav_heading` → `feed.extra(node, "hdg")` → `uav_heading_deg(2 diem GPS cach nhau
   ≥2m/≥2s)` (giu buffer 2 phan tu trong HUD, khong class moi).
5. `tactical_targets.py`: `build_uav_pose(feed, args, node_id, now)` → `CameraPose|None`:
   `feed.fresh(node_id)` None → None (khong geolocation); `alt` = `args.cam_alt` ??
   `feed.extra(node,"alt")` ?? `NOMINAL_ALT_M` (+ dem so lan fallback de log 1 lan).
6. `heretic_phase4_hud.py`: flags moi (`:181` canh `--heading`) + goi `build_uav_pose`
   trong vong loop (`:274-299`) va trong nhap `--sim` (`:217-239`) + log 1 lan.
7. `build_tactical_data(..., pose=None, soldier_latlon=None, frame_wh=None)`: nap
   `telemetry_from_pixel` (bottom-center) → override `distance_m`/`bearing`/`angle_deg` +
   them `t["ground_latlon"]`; truyen distance hieu luc vao `tracker.update`; dem
   `geo_used`/`geo_fallback` de log cuoi session (1 dong).
8. `test_telemetry_chain.py`: doi import `:17` sang `tactical_targets` (giu
   `make_sim_frame` tu HUD neu khong chuyen no) + them 3 check o cuoi (truoc `tx.close()`):
   goi co `alt` → `extra == 30.0`; goi khong `alt` → `extra is None`; `fresh()`/
   `relative_positions()` khong doi gia tri.
9. `docs/hardware-bom.md` §5: cap nhat payload + ghi chu optional.
10. Verify: `py_compile` 5 file + 3 test script + `--sim` 16/16 + `--sim --geo` (khong
    crash, log ON) + bench `udp_position_sender.py --id uav --alt 30 --duration 10` song
    song `heretic_phase4_hud.py --telemetry --geo --sim --sim-seconds 10`.

## Todo List

- [ ] `TelemetryFeed`: `OPTIONAL_FIELDS = ("alt","hdg","pitch")` + `self._extra` + gom trong `_listen` (try/except gia tri rac rieng khoi khoi vi tri)
- [ ] `TelemetryFeed.extra(node_id, name, max_age_s=STALE_AFTER_S)` + docstring optional
- [ ] `git diff tactical_telemetry_feed.py` **chi additive** (khong doi `fresh`/`relative_positions`/`point_offset`/`flat_dist_m`/`is_friendly_by_gps`) — dan bang o bao cao (OQ1)
- [ ] Tach `tactical_targets.py` (7 symbol) + HUD import lai
- [ ] Baseline sau tach: `test_telemetry_chain.py` 20/20 + `test_tracking.py` PASS + `--sim` 16/16
- [ ] `udp_position_sender.py --alt/--hdg` (khong gui key khi None)
- [ ] `resolve_uav_heading` (args > UDP hdg > 2 diem GPS)
- [ ] `build_uav_pose` (fresh → None; alt 3 tang fallback; dem lan fallback)
- [ ] HUD flags: `--geo --uav-node --cam-alt --cam-fov --cam-pitch --uav-heading` + help tieng Viet khong dau
- [ ] HUD: goi `build_uav_pose` moi khung (vong live + nhap sim) + log 1 lan trang thai GEO
- [ ] `build_tactical_data`: bottom-center pixel → `telemetry_from_pixel` → override + `ground_latlon`
- [ ] `build_tactical_data`: truyen distance hieu luc vao `tracker.update`
- [ ] Dem `geo_used`/`geo_fallback` + log cuoi session (1 dong)
- [ ] `test_telemetry_chain.py`: doi import + 3 check `alt` (co/khong/anh huong `fresh`)
- [ ] `docs/hardware-bom.md` §5: `alt` (m) + `hdg` (deg) optional + ai gui + fallback
- [ ] `py_compile` + chay lai 3 test + `--sim` + bench 2 tien trinh (sender `--alt 30` + HUD `--geo`)
- [ ] `wc -l`: feed ≤160, HUD ≤230, targets ≤180

## Success Criteria

- `test_telemetry_chain.py` **PASS toan bo** (baseline **19 check** — do 04/12; sau khi cong 3 check moi = **22**), exit 0.
- `test_tracking.py` PASS, `test_link_loss.py` PASS (khong regression).
- `--sim` (khong `--geo`) ra **16/16 khung giong het truoc khi sua** (so sanh PNG byte-
  level hoac it nhat cung alert/quiet pattern + gater nhip 10m/1m).
- `--sim --geo` khong crash, log `[GEO] ON` voi gia tri nominal, khong doi so luong khung.
- Bench: sender `--alt 30` → HUD log `[GEO] ON alt=30.0m` (doc tu UDP, khong nominal);
  sender khong `--alt` → log `alt=30.0m (nominal, thieu truong alt)`.
- `git diff --stat tactical_telemetry_feed.py` ≈ +10/−2, **khong** dong nao sua chu ky ham
  cong chung (dan cu the trong bao cao phase nay).
- `wc -l heretic_phase4_hud.py` ≤ 230; `tactical_targets.py` ≤ 180; `tactical_telemetry_feed.py` ≤ 160.

## Risk Assessment

| Risk | L | I | Mitigation |
|------|---|---|------------|
| Doi `TelemetryFeed` pha vi tri "interface bat xu pham" (phase-04:151) | M | M | Chi additive + test backward-compat 3 check + **hoi user truoc khi cham** (OQ1) — khong tu doi tieu chi |
| Tach module lam doi import → test cu fail | M | M | Buoc 2 chi cut/paste, chay ngay 3 test; giu ten symbol nguyen ven |
| `--geo` ON lam doi canh bao (distance khac model) → regressive demo | M | H | Mac dinh **OFF**; chi bat khi co pose that/sim; log so lan fallback; A/B `--sim` co/khong `--geo` |
| Distance flicker GPS↔anchor khich gater bao lap | M | M | Dem so lan doi model (buoc 7); neu > 2 lan/10s trong sim → them sticky per-track (fix nho, khong pre-build) |
| GPS UAV stale (TTL 5s) giua bay → pose cu, distance sai | M | M | `build_uav_pose` goi `fresh()` moi khung → het TTL = None = anchor (dung da co); khong giu pose cu |
| `hdg` tu la ban drone chua co phan cuong | H | L | Chi la optional field; fallback 2 diem GPS + `--uav-heading`; ghi gioi han trong docs |
| HUD van > 200 dong sau khi tach | M | L | Do bang `wc -l` o Success Criteria; neu con > 230 → chuyen nhap `--sim` sang `tactical_sim_scene.py` (phase 05) |

## Security Considerations

UDP 8888 la mang rieng WPA2 (W5), khong auth, khong ma hoa — **khong doi** trang thai nay
(W7 khong them surface moi). Payload JSON tu node la **untrusted**: `extra()` phai
try/except gia tri rac (khong de `float("abc")` crash listener thread — `_listen` da co
`except Exception: continue` `:51-52` nhung gia tri rac se *mat ca vi tri* neu khong tach
rieng → dat viec doc alt trong block rieng de vi tri van duoc luu). Khong log toa do
chi tiet ra console o che do that (chi sim/bench) — giam rui ro in toa do bi nhin thay.

## Next Steps

- Phase 03: blips dung `t["ground_latlon"]` (neu co) → Cartesian; else polar fallback.
- Phase 05: sim broadcast `alt`; HUD publish estimate.
- W8: doi mac dinh `--geo` ON sau khi do B1 (FOV/alt/pitch that).
