# Phase 05 — UAV patrol sim + follow mode (variant B) + HUD live sim scenario

## Context Links

- Spec: `../261015-1637-phase5-3-month-roadmap/phase-04-fov-patrol-and-integration.md:32-39,66-70,95-96,117-124,141-147`
- User 16/10 (follow mode): `../261015-1637-phase5-3-month-roadmap/plan.md:196-198`
- PDR S4 + §7 step 2/5/8: `../../docs/project-overview-pdr.md:52,113-118,121`
- AC6 (sim): `docs/project-overview-pdr.md:90` · AC2 W7 re-verify: `:86`
- Sender mau: `../../udp_position_sender.py:32-44` (`PositionSim` closed-form), `:71-91` (vong phat UDP)
- Geometry: `tactical_geolocation.py` (`ground_to_pixel`, `pixel_to_ground`, `offset_latlon`)
- Scene hien tai: `../../heretic_phase4_hud.py:126-150` (`make_sim_frame`), `:217-239` (nhap `--sim`)

## Overview

- **Priority:** P1 · **Status:** pending · **Effort:** 4h · **Blocked by:** Phase 02, Phase 04
- 3 vien:
  1. `uav_route.py` — hinh hoc route/follow **dung chung** boi sim (actor) va HUD (guidance
     cho phi công) → DRY, va la **diem goi duy nhat** ma variant A (MAVLink GOTO) thay vao
     sau nay khong phai viet lai phan con lai.
  2. `uav_patrol_sim.py` — bay vong 5 waypoint quanh vi tri Linh (5 m/s), phat UDP 8888
     1Hz **co `alt`**, in route + guidance ra console cho phi công bay tay; `--follow-est`
     nghe estimate tu HUD (UDP 8889, 2Hz) → follow **closed-loop** (khong circular).
  3. `tactical_sim_scene.py` + HUD `--sim-seconds N` — scenario co ground truth: target
     di chuyen that → `ground_to_pixel` → box → pipeline that (detect-proxy) → geolocation
     → blip → badge → PNG dinh ky. Day la noi duy nhat AC6 sim duoc do.

## Key insights

1. **Closed-loop follow (chon nay, OQ6)**: neu sim tu follow ground-truth script cua no
   thi AC6 "UAV bay theo vi tri target" la **circular** (no theo no minh) → bi boc lap
   (giong GT-circularity da bi review W1 noi `test_360p_precision.py`). Vi vay: HUD
   **publish** vi tri target ma **no tu uoc tinh** (tu geolocation) → sim **follow cai do**
   → neu geolocation sai, sim bay den cho sai (that), va do luong duoc sai so hieu ung.
   Chi them ~20 dong 2 chieu (HUD send 1 goi 2Hz; sim recv + deque 5 mau).
2. **Smoothing 5 mau** (spec phase-04:38,70 "centroid track 5 khung"): o chieu huong sim,
   estimate den 2Hz → 5 mau = 2.5s. Sim giu `deque(maxlen=smooth_window)` + tinh centroid;
   **HUD** cung smoothing centroid 5 khung tren pixel/ground (noi tính toán that) → ca 2
   deu dung so 5, khong 1 ben bi bo qua.
3. **Follow chi khi target on dinh** (phase-04:162): confidence ≥ 0.5 **va** track ≥ 10
   khung. Sim (detect-proxy) luon "on dinh" → dat nguong duoc; thuc te (chua co UAV) →
   logic nam trong `uav_route.follow_ready(track_frames, conf)` de test duoc ma khong can bay.
4. **Standoff 25–40m** (khong bay vao target): da verify vung phu o `tilt 60°` (pitch −30°)
   = 27–141m tu nadir (phase 01 bang so 4) → standoff **30m** giu target trong vung phu;
   standoff 10m se ra ngoai vung (gan < 27m) → badge "NGOAI TAM NHINH" sai that.
   `follow_waypoint(..., standoff_m=30.0)` la mac dinh.
5. **`--sim-seconds` (mac dinh 0 = thang 16 buoc cu)** → giu 100% hanh vi cu (test/regression
   an toan), scenario moi la nhap them. Khong viet lai `make_sim_frame` (no van dung cho
   thang cu + `test_tracking.py:137`); scenario moi dung `ground_to_pixel` + box size tu
   `height_anchor_scale` (nhat quan object-height anchor da test o W2).
6. **Sim UAV quay huong khac target** → badge FOV flip (phase 04 Key insight 3). Scenario
   mac dinh: UAV bay vong, **nose huong tiep tuyen** (cassation) → target o ben trong vung
   phu theo bearing, ngoai theo heading → badge doi trang thai theo thoi gian → bang chung
   badge song. Muon badge "TRONG" lien tuc thi `--sim-point-at-target` (nose huong target).
7. **Khong MAVLink** (B2): `uav_patrol_sim.py` chi la **moi truong UDP**. Variant A sau
   nay = them `uav_mavlink_controller.py` doc `uav_route.next_waypoint()` +
   `follow_waypoint()` → khong phai sua route geometry, khong sua sim, khong sua HUD.

## Requirements

**Functional**
- `uav_route.py`:
  - `PATROL_RADIUS_M = 60.0`, `PATROL_POINTS = 5`, `PATROL_SPEED_MPS = 5.0`, `FOLLOW_STANDOFF_M = 30.0`.
  - `patrol_route(center_latlon, radius_m, n=5, start_deg=0.0)` → `[(lat,lon),...]` (dong,
    ban kinh deu, cach deu theo compass).
  - `leg_guidance(uav_latlon, waypoint)` → `(bearing_compass_deg, dist_m)`.
  - `follow_waypoint(uav_latlon, target_latlon, standoff_m=30.0)` → `(lat,lon)` cach target
    `standoff_m` ve phia UAV (khong can thanh target).
  - `follow_ready(track_frames, conf, min_frames=10, min_conf=0.5)` → `bool`.
  - `advance(latlon, waypoint, speed_mps, dt)` → `(latlon, arrived_bool)` (di deu, den noi
    = dist < speed·dt + 1m).
- `uav_patrol_sim.py` (CLI):
  `--target IP` (mac dinh 127.0.0.1) · `--port 8888` · `--lat/--lon` (tam route = Linh) ·
  `--radius 60` · `--speed 5` · `--alt 30` · `--interval 1.0` · `--duration 0` ·
  `--follow-est` · `--est-port 8889` · `--smooth-window 5` · `--est-timeout 3.0` ·
  `--point-at-target` (nose huong target khi follow).
  - Vong: chon waypoint (route hoac follow-centroid) → `advance` → phat
    `{"id":"uav","lat":...,"lon":...,"alt":...,"t":...}` → in `[{t:6.1f}s] leg {i}/5 bearing {b}° dist {d}m`
    (route suggestion cho phi công bay tay) 1 lan/giay.
  - `--follow-est`: listener UDP 8889 (thread rieng, `daemon=True`, giong
    `tactical_telemetry_feed.py:42-55`) → deque 5 mau → centroid; qua `--est-timeout` khong
    con tin hieu → **ve route** (spec phase-04:39).
  - **Khong** import cv2/torch/ultralytics (chi `argparse/json/math/socket/threading/time/collections`).
- `tactical_sim_scene.py`:
  - `SimScene(start_ground=(dx_east,dy_north), speed_mps=1.4, t0=None)` — target GT di
    deu (vi du tu 120m huong Tay → Linh → 20m), `ground_at(t)`.
  - `frame_and_box(t, pose, frame_w, frame_h)` → `(frame, box, gt_ground)` — GT →
    `ground_to_pixel` → box (chieu cao = `CLASS_HEIGHT_M["person"] / scale` tu
    `sim_frame_scale`? **khong**: dung `height_anchor_scale` nguoc — box_h = 1.7/scale where
    scale = `sim_frame_scale`... xem buoc 3 duoi day) → ve hinh nguoi giong `make_sim_frame:146-149`.
  - `publish_estimate(latlon, ip, port, now)` — goi UDP `{"id":"est-target","lat","lon","t"}`.
  - Neu `ground_to_pixel` tra `None` (target ngoai vung phu/khoang cach) → **khong** ve box
    (target om trong anh) → pipeline khong detect → gater im → **dung** (day la hanh vi
    that, khong ep box vao frame).
- HUD flags: `--sim-seconds N` (0 = thang cu) · `--sim-out PREFIX` (mac dinh `sim_w7`) ·
  `--sim-save-every S` (mac dinh 5.0) · `--publish-est` (2Hz, chi khi `--sim-seconds`) ·
  `--sim-point-at-target` (nose UAV huong target thay vi tiep tuyen).

**Non-functional**
- Moi file ≤ 200 dong (`uav_route` ≤ 90, `uav_patrol_sim` ≤ 180, `tactical_sim_scene` ≤ 160).
- Sim 60s khong > 5% CPU mot long (khong YOLO trong nhap sim — detect-proxy = box tu GT,
  khong chay model → nhanh, lap lap duoc tren server khong co GPU).
- PNG khong ghi qua nhieu: `--sim-save-every 5` → 12 anh/60s (khong phong `sim_hud_*.png` cu).
- Comment vi khong dau, khong ref plan/phase/OQ/finding.

## Architecture

```
   ┌────────────────────────── LAPTOP (HUD) ──────────────────────────┐
   │ tactical_sim_scene.SimScene.ground_at(t)   (GT target, 1.4 m/s)  │
   │        │ ground_to_pixel(pose) → (u,v) → box (anchor scale)      │
   │        ▼                                                         │
   │ build_tactical_data(pose=...) → pixel_to_ground → dist/bearing   │
   │        │                    └─► ground_latlon (uoc tinh)         │
   │        ├─► gater → template alert (khong doi)                    │
   │        ├─► BlipStore → radar blip (phase 03)                     │
   │        ├─► point_in_camera_view → badge FOV (phase 04)           │
   │        └─► publish_estimate(ground_latlon) ── UDP 8889, 2Hz ──┐  │
   │ TelemetryFeed ◄── UDP 8888, 1Hz {"id":"uav","alt":30,...} ─┐  │  │
   └──────────────────────────────────────────────────────────── │──┘  │
                                                                 ▼  ▼
   ┌──────────────── uav_patrol_sim.py (may/thu 2, hoac cung may) ─────┐
   │ waypoint = patrol_route[i]  (khong --follow-est)                   │
   │          = centroid(5 mau estimate)  (--follow-est, con tin hieu)  │
   │ advance(...) → phat UDP 8888 + in "leg i/5 bearing dist" console   │
   └────────────────────────────────────────────────────────────────────┘
   Variant A (sau nay, B2=yes): uav_mavlink_controller.py doc cung
     uav_route.next_waypoint()/follow_waypoint() → MISSION_ITEM_INT/GOTO. Khong sua A,B,C.
```

## Related Code Files

**Create**
- `uav_route.py` (~90 dong) · `uav_patrol_sim.py` (~180 dong) · `tactical_sim_scene.py` (~160 dong)

**Modify**
- `heretic_phase4_hud.py` — flags moi + nhap `--sim-seconds` (chi them ~40 dong; neu vuot
  230 → chuyen nhap sim sang `tactical_sim_scene.run_sim_loop(...)` va HUD chi goi 1 ham
  → **uu tien cach chuyen nay**, giu HUD duoi 230 dong).
- `test_geolocation.py` — them check `uav_route` (patrol 5 diem/cach deu, standoff, advance,
  follow_ready) + round-trip `ground_to_pixel` ↔ `pixel_to_ground` trong scenario sim.
- `tactical_targets.py` — them tham so `uav_node` cho `minimap_units_from_feed` (buoc 9).
  Day la phase dau tien co mot **sender UAV that**, nen quy uoc node id moi load-bearing.
- `test_telemetry_chain.py` — them check doi ten node UAV (bo hardcode `"uav"`).
- `docs/laptop-deployment-guide.md` — phase 06 (khong o day).

**Delete** — khong. (`make_sim_frame` + thang 16 buoc cu giu nguyen.)

## Implementation Steps

1. `uav_route.py`: 4 ham thuan toan + hang so. Test ngay (chua can HUD/sim).
2. `uav_patrol_sim.py`: vo vong patrol + phat UDP (copy cau truc `udp_position_sender.py:71-91`
   nhung waypoint-based thay vi `PositionSim` don tuyen) + console guidance.
3. Box size trong `tactical_sim_scene`: **dung nguoc** `sim_frame_scale(frame_w, alt, fov)`
   (`tactical_height_anchor.py:33-35`) → `scale = 2·alt·tan(fov/2)/W`; box_h = `1.7/scale`
   (giong `make_sim_frame:138`) → `height_anchor_scale` doc lai dung 1.7m (da test W2:
   sai 1.2–1.3%). **Khong** biet tai ham scale khac.
4. `tactical_sim_scene.SimScene` + `frame_and_box` (ve hinh nguoi don gian, khong can
   dep; muc tieu la duong pipeline + do duoc sai so).
5. HUD: flags + nhap `--sim-seconds` (goi `SimScene`, moi tick: `frame_and_box` →
   `build_tactical_data(results_proxy=...)`. **Luu y**: `build_tactical_data` nhan `results`
   YOLO — nhap sim can duong vao khong co model → tao 1 object "proxy results" toan box
   (chi co `.boxes[0].cls/.xyxy/.id`) **hoac** tach `build_tactical_from_boxes(boxes, ...)`
   trong `tactical_targets.py` (phase 02) va HUD live goi y. **Chon cach thu 2** (sach hon,
   khong fake object YOLO) — them TODO vao phase 02 neu chua co.
6. HUD: `--publish-est` (goi UDP 2Hz, `socket` mo 1 lan ngoai vong loop, khong mo dong).
7. `uav_patrol_sim.py --follow-est`: listener thread + deque + centroid + timeout → ve route.
8. Verify E2E (2 tien trinh, cung may, `127.0.0.1`):
   `.venv/bin/python heretic_phase4_hud.py --sim --sim-seconds 60 --telemetry --geo --follow --publish-est`
   + `.venv/bin/python uav_patrol_sim.py --follow-est --duration 60` → kiem tra:
   (a) PNG co blip + badge + follow line; (b) badge doi trang thai; (c) khoang cach
   UAV→target giam khi follow, tro ve route khi het target; (d) log geolocation:
   median |dist_est − dist_gt| / dist_gt < 15%.
9. **Truyen `uav_node` thay vi hardcode `"uav"`** — user chot 07/12; bang chung day du o
   `phase-03-radar-blips-ema-afterglow.md`, muc *"Hai phat hien moi"* (b).

   Hai noi suy ra **cùng một node id tu hai nguon khac nhau**:
   - `tactical_targets.py:132` — `rel.pop("uav", None)`, **hardcode**.
   - `heretic_phase4_hud.py:204,278` — `build_uav_pose(feed, args, args.uav_node, ...)` doc
     CLI (`--uav-node`, default `"uav"` tại `:118`).

   → Chay `--uav-node X` voi X ≠ `"uav"` thi node X khong bi pop, va **hien thanh mot blip
   dong minh xanh** tren radar. Da verify bang `FakeFeed` (UAV +30 m Dong / +20 m Bac,
   `ally-1` −5 m): node `"uav"` → 1 blip dung; node `"mini2"` hoac `"operator"` → 2 blip.

   Viec can lam (~4 dong + 1 test):
   1. `minimap_units_from_feed(feed, soldier_latlon, uav_node="uav")` + `rel.pop(uav_node, None)`.
      Default `"uav"` giu hanh vi cu 100% — cùng với `docs/network-setup.md:407` (option T1
      chay `--id uav`) va so do UDP o muc Architecture tren, ca ba deu da dung `"uav"`.
   2. Hai loi goi truyen `uav_node=args.uav_node`: `heretic_phase4_hud.py:214` va `:294`.
      **Chi chu**: 2 dong so do la `:214`/`:294`, khong phai `:204`/`:278` (do la
      `build_uav_pose`) — doc lai file truoc khi sua.
   3. `test_telemetry_chain.py` (goi tai `:74`): them check doi ten node sang `"mini2"` →
      van **1** blip dong doi, khong con blip UAV.
   4. Docstring `tactical_radar_blips.py:112` noi "da loc node `uav`" → doi theo tham so.

   **Bẫy cho chính phase này**: `udp_position_sender.py:51` dat ten la **`--id`** (khong
   phai `--node`) voi default **`ally-1`**. `uav_patrol_sim.py` phai phat `"id": "uav"` — neu
   de nguon default, `--uav-node uav` khong bao giờ khớp voi node thuc te va UAV lai thanh
   blip xanh, lan lan nay voi mot sender that nen kho phat hien hon.

   **Muc do khan cap: thap.** Lo latent (ba nguồn đã thống nhất `"uav"`, khong tai lieu nao
   ghi `--uav-node X` ≠ `"uav"`) va khong anh huong an toàn — blip chi nam tren minimap,
   `evaluate_alert` loc `side == "enemy"` tu `tactical` ma UAV khong bao giờ vao `tactical`.
   Lam no vi phase nay tao ra node id that dau tien.

## Todo List

- [ ] `uav_route.py`: constants + `patrol_route` (5 diem, ban kinh R, cach deu)
- [ ] `uav_route.py`: `leg_guidance` (bearing compass + dist) + `advance` (di deu, arrived)
- [ ] `uav_route.py`: `follow_waypoint(standoff_m=30)` + `follow_ready(min_frames=10, min_conf=0.5)`
- [ ] `test_geolocation.py`: check `uav_route` (5 diem/cach deu R±0.01m; standoff 30±0.1m; advance 5 m/s sau 1s = 5m; follow_ready False khi < 10 khung)
- [ ] `uav_patrol_sim.py`: vong patrol + phat UDP 8888 co `alt` + `--alt/--radius/--speed/--duration`
- [ ] `uav_patrol_sim.py`: console route suggestion (waypoint i/5, bearing, dist) 1 lan/giay
- [ ] `uav_patrol_sim.py --follow-est`: listener 8889 (daemon thread) + deque(smooth_window=5) + centroid
- [ ] `uav_patrol_sim.py`: estimate qua `--est-timeout 3s` → quay ve route (khong dung, khong crash)
- [ ] `tactical_sim_scene.py`: `SimScene.ground_at(t)` (GT target 120m→20m, 1.4 m/s)
- [ ] `tactical_sim_scene.py`: `frame_and_box(t, pose, w, h)` — `ground_to_pixel` → box 1.7/scale → ve; `None` → khong co target (khong ep box)
- [ ] `tactical_sim_scene.py`: `publish_estimate(latlon, ip, port)` (1 socket, 2Hz)
- [ ] `tactical_targets.py`: tach `build_tactical_from_boxes(boxes, ...)` de sim proxy khong fake object YOLO (TODO phase 02)
- [ ] `tactical_targets.py`: `minimap_units_from_feed(..., uav_node="uav")` + `rel.pop(uav_node, None)`; 2 loi goi HUD (`:214`, `:294`) truyen `args.uav_node`; docstring `tactical_radar_blips.py:112` doi theo
- [ ] `uav_patrol_sim.py`: payload `"id": "uav"` — KHONG dung default `ally-1` cua `udp_position_sender.py:51`; neu khong, `--uav-node uav` khong bao gio khop va UAV thanh blip xanh
- [ ] `test_telemetry_chain.py`: check doi ten node (`"mini2"`) van chi 1 blip dong doi
- [ ] HUD: flags `--sim-seconds --sim-out --sim-save-every --publish-est --sim-point-at-target`
- [ ] HUD: nhap `--sim-seconds` (mac dinh 0 = thang 16 buoc cu, khong doi)
- [ ] HUD: PNG dinh ky `--sim-save-every` (ten co timestamp + trang thai alert/quiet)
- [ ] Verify E2E 2 tien trinh 60s: badge flip + UAV follow + dist < 15% (ghi so lieu vao journal)
- [ ] Chay lai toan bo test: `test_geolocation`, `test_radar_blips`, `test_telemetry_chain`, `test_tracking`, `test_link_loss`
- [ ] `wc -l`: route ≤90, sim ≤180, scene ≤160, HUD ≤230

## Success Criteria

- `--sim --sim-seconds 60 --telemetry --geo --follow --publish-est` + `uav_patrol_sim.py
  --follow-est` chay 60s **khong crash**, ra ≥ 10 PNG, console co duong dan route.
- **AC6 (sim)**: khi target < `WARN_RANGE_M` (100m) va `follow_ready` → waypoint sim =
  vi tri target (uoc tinh) → **khoang cach UAV→target giam**; target ra qua 100m/het →
  UAV **tro ve route** (ghi so cu the: dist UAV→target tai t0 vs t1 vs t2).
- **AC6 (sim)**: khoang cach target→Linh tu geolocation **sai < 15%** so ground truth
  (median tren ≥ 20 mau trong 60s) + bearing dung (sai < 15°).
- **AC6 (sim)**: badge FOV **doi** it nhat 1 lan trong buoi chay (bang chung khong hard-code).
- **AC2 (W7 re-verify)**: `approach_mps` tinh tu distance GPS hop le (so voi GT 1.4 m/s,
  sai < 10% khi target thang hang ve Linh) — ghi so vao journal.
- **Doi ten node UAV khong doi hanh vi** (buoc 9): `--uav-node mini2` + sender phat
  `"id": "mini2"` → radar **van** khong con blip UAV, chi con blip dong doi that. Bang chung
  la `test_telemetry_chain.py`, khong phai nhin bang mat.
- Thang `--sim` cu (khong `--sim-seconds`): 16/16 khung **giong het** truoc khi sua.
- 5/5 test script PASS; khong file nao > 200 dong (tru HUD ≤ 230).
- `git diff --stat` khong co `tactical_slm.py`/`tactical_tracker.py`/`tactical_height_anchor.py`/`tactical_video_source.py`.

## Risk Assessment

| Risk | L | I | Mitigation |
|------|---|---|------------|
| Follow circular (sim theo script cua no) → AC6 gia | M | H | Chon closed-loop `--follow-est` (HUD publish estimate); neu user chot script (OQ6) → ghi ro "circular" trong bao cao |
| Sim khong chay duoc YOLO tren server (khong GPU) | M | M | Nhap sim **khong** chay model (detect-proxy tu GT box) → chay duoc moi may; van `--sim` cu khong model |
| Target ngoai vung phu → khong co box → pipeline chay yen | H | M | Scenario chon pitch/alt phu (tilt 60°, R UAV 60–80m, target 20–120m da verify); log so tick "khong co target" de biet |
| 2 process can 2 port (8888 + 8889) → xung dot khi chay nhieu lan | M | L | `--port/--est-port` doi duoc + `SO_REUSEADDR` (giong `tactical_telemetry_feed.py:36`); test port 8897/8896 trong unit test |
| Sim UAV quay lap lap (heading tu 2 diem GPS, UAV cham) | M | M | `--sim-point-at-target` + `--uav-heading` override; ghi gioi han (UAV dung yen → heading khong xac dinh duoc) |
| Est publish lam cham vong loop (blocking send) | L | L | UDP send non-blocking thuc chat; 1 goi/0.5s; do FPS `[FPS]` truoc/sau |
| Variant A sau nay phai viet lai | L | M | Route geometry + follow decision nam trong `uav_route.py` (pure) → A chi can module MAVLink moi goi no |
| File HUD vuot 230 dong sau khi them sim loop | M | M | Chuyen nhap sim sang `tactical_sim_scene.run_sim_loop` (buoc 5, uu tien cach chuyen nay) |

## Security Considerations

`uav_patrol_sim.py` va HUD publish **lang nghe/gui UDP khong auth** trong mang rieng
WPA2 (quyet dinh W5) → giu nguyen, khong them binding/ma hoa (YAGNI). Listener est
phai loc: chi nhan `id == "est-target"` + `lat/lon` la so hop le trong [-90,90]/[-180,180]
→ node gui rac khong lam sim bay sai (va khong crash thread). Khong in toa do ra console
o che do bay that (chi sim/bench).

## Next Steps

- Phase 06: chay toan bo test + cap nhat docs (`laptop-deployment-guide` §3, roadmap W7,
  journal) + ghi so lieu AC6/AC2 vao bao cao tuan.
- W8: 3 che do degradation + soak 10 phut + bay that (neu Mini 2 ve) + doi mac dinh `--geo`.
