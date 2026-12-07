---
title: "W7 — GPS triangulation + radar blips + FOV badge + follow (variant B)"
description: "Ke hoach cap file cho khoi W7: tactical_geolocation.py (tam giac phan GPS), blip radar EMA + afterglow, badge trong/ngoai tam nhinh, follow variant B (sim closed-loop), khong MAVLink."
status: in-progress
priority: P1
effort: 18.5h
branch: main
tags: [w7, geolocation, radar, blips, fov-badge, follow-mode, uav-sim, ac6]
created: 2026-12-04
---

# W7 — Geolocation + radar blips + FOV badge + follow (variant B)

Spec goc (authoritative): `../261015-1637-phase5-3-month-roadmap/phase-04-fov-patrol-and-integration.md` + roadmap `plan.md:42` (W7), `:57-63` (quyet dinh 02/12), `:95-98` (B1/B2/B4), `:113` (AC6) + PDR `docs/project-overview-pdr.md:52,90`. Day la **ban thuc thi cap file** — khong nghi lai yeu cau. **Simulation-first** (chua co node GPS vat ly B4; Mini 2 moi ve → B1/B2/B3 con mo). W8 (3 che do degradation FULL/POS-ONLY/LOCAL) **khong** thuoc plan nay; W7 chi dam bao geolocation fail graceful ve object-height anchor (`tactical_height_anchor.py:25-30`).

## Current state (verified 04/12 — doc lai truoc khi code)

- Chua co `uav_*.py`/`tactical_geolocation.py`/`tactical_uav_fov.py`; cone FOV ve minimap **da bi xo** theo user 11/16 (commit `d03ac0c5`) → khong tao lai module cone.
- Heading-up radar + mui ten N **da co** (`tactical_hud_renderer.py:59-62,78,121-133`) → chi noi dung blip co state, khong viet lai minimap.
- Dist target→soldier hien = pixel-scale phang (`HUD:34,46-63,77-78`); `TelemetryFeed` chi luu `(lat,lon,recv_time)`, **khong** doc `alt` (`tactical_telemetry_feed.py:39,47-48`).
- `person` = dan thuong, loai khoi canh bao (`tactical_slm.py:37`); renderer 196 dong, HUD 307 dong (>200 → modularize trong W7).
- `test_telemetry_chain.py` = **19 PASS** (chay that 04/12); `docs/laptop-deployment-guide.md:48` ghi "11/11" = stale → phase 06 sua.

## Phases (`*` = file moi)

| # | Phase | Files (own) | Effort | Deps |
|---|-------|-------------|--------|------|
| 01 | [Geolocation math](./phase-01-geolocation-math.md) | `tactical_geolocation.py`*, `test_geolocation.py`* | 3h | — |
| 02 | [UDP alt + HUD wiring + modularize](./phase-02-telemetry-alt-and-hud-wiring.md) | `tactical_telemetry_feed.py`, `heretic_phase4_hud.py`, `udp_position_sender.py`, `tactical_targets.py`*, `test_telemetry_chain.py`, `docs/hardware-bom.md` | 4h | 01 |
| 03 | [Radar blips EMA + afterglow](./phase-03-radar-blips-ema-afterglow.md) | `tactical_radar_blips.py`*, `tactical_hud_renderer.py`, `test_radar_blips.py`* | 3.5h | 02 |
| 04 | [FOV badge + follow guidance](./phase-04-fov-badge-and-follow-guidance.md) | `tactical_hud_badges.py`*, `tactical_hud_renderer.py` | 2h | 01,03 |
| 05 | [UAV patrol sim + follow variant B](./phase-05-uav-patrol-sim-and-follow.md) | `uav_route.py`*, `uav_patrol_sim.py`*, `tactical_sim_scene.py`*, `tactical_targets.py`, `test_telemetry_chain.py` | 4.5h | 02,04 |
| 06 | [Integration verify + docs](./phase-06-integration-verify-and-docs.md) | `docs/laptop-deployment-guide.md`, roadmap `plan.md`, `docs/journals/`, `.gitignore` | 1.5h | all |

**01→02→03→04→05→06 tuan tu** (02–05 sua `heretic_phase4_hud.py`; 03/04 sua `tactical_hud_renderer.py`) → khong song song cung file; chi 01 (thuan toan) lam truoc duoc. 1 commit/phase → rollback `git revert` doc le. Test matrix day du: phase 06 ("Ma tran test").

**Progress (07/12): 3/6 phase xong** — 01 (geolocation math, da review + fix), 02 (UDP alt + HUD wiring), 03 (radar blips EMA + afterglow, **46/46 check**; ma tran day du 115 PASS / 0 FAIL). Con lai 04 (FOV badge), 05 (UAV patrol sim), 06 (integration + docs). So lieu chi tiet + deviation tung phase nam trong `phase-0X-*.md` (muc "Todo List" da tick + "Thay doi hanh vi" / "Bai hoc da tra loi").

**Deviation phase 03 — pham vi file rong hon bang khai bao.** Bang o tren khai bao 03 chi
sua `tactical_radar_blips.py`, `tactical_hud_renderer.py`, `test_radar_blips.py`. Sau khi
user chot 6 cay quyet dinh 07/12 (xem muc *"Quyet dinh cua user 07/12"* trong
`phase-03-*.md`), phase 03 con sua them: `heretic_phase4_hud.py` (dong ho ao `--sim` +
default `--model` 6c), `tactical_targets.py` (bo `uav_frac`), `test_telemetry_chain.py`,
`test_360p_precision.py` (cong nguong P/R), `CLAUDE.md` (8-class → 6-class), 16 PNG
`sim_hud_*.png`. **He qua:** commit 03 khong con revert doc lap nua — no dung chung mot
commit voi default weight + dong ho sim. Chap nhan, vi 6 quyet dinh do lien quan
cheo nhau (M-5 lam M-10 vo nghia; M-2 va M-2b phai chung cung mot schema).

**Phat sinh tu quyet dinh 07/12 lan 2 — hai muc khong thuoc phase 03.** User hoi day du noi
dung M-10 + anh huong `--uav-node` truoc khi chot.

1. **M-10 (ty le cham UAV +13.6%) → XOA luôn, khong hai sang P04.** M-5 da xoa cham co loi,
   va co che gay loi (hai quy uoc px/m khac nhau cho cung mot y "100 m = meo map") da mat ve
   mat cau truc: codebase chi con **mot** diem quy doi px/m duy nhat trong `draw_minimap`.
   Sua 1 dong se doi toa do moi khung hinh — tra chi phi do cho mot code path da chet.
   **Khong ghi viec gi vao P04.**
2. **`--uav-node` khop hardcode `"uav"` → chuyen sang P05**, khong phai P04. Ly do P04:
   `phase-04-fov-badge-and-follow-guidance.md:110` khai bao "**khong** doi `draw_minimap`",
   ma :138/:157/:168 deu bat `wc -l renderer ≤ 200` — renderer dang **dung exact 200 dong**,
   khong con cho. Ly do P05: `uav_patrol_sim.py` la sender UAV **that** dau tien nen quy uoc
   node id moi load-bearing. Chi tiet + bang chung `FakeFeed` + buoc 9 + success criterion
   nam trong `phase-05-*.md`. Do cot Files cua P05 o bang tren co them
   `tactical_targets.py` + `test_telemetry_chain.py`, effort 4h → 4.5h.

## Key decisions (so lieu + chi tiet: phase 01–06)

1. **Geodesy = equirectangular ENU, `math` thuan** (khong pyproj/dependency moi), tai dung `EARTH_M_PER_DEG_LAT`+`cos(lat)` cua feed `:25,80` — sai so <0.3m o do lon 300m. *(p01)*
2. **Mot mo hinh pinhole duy nhat, 2 chieu**: `pixel_to_ground` (inverse = geolocation) + `ground_to_pixel` (forward = sim + badge), round-trip **exact 0.0000 m** → badge khong can da giac/point-in-polygon rieng (DRY: 1 ham geometry cho ca 3 noi). *(p01, p04)*
3. **Error budget (Monte-Carlo da chay): pitch la dai so** — ±3° → ~11%, ±5° → ~19% range; alt ±3m → ~10%; pixel ~2%; FOV ~0% tai tam anh. GT 100m → median 3.4%/p90 8.5% → **±10–15% dat** neu pitch do ±3° (B1). *(p01)*
4. **Vung phu dat chi voi tilt 60° (pitch −30°) = 27–141m** (45° → 15–59m; 30° → 6–33m) → nominal **−30°** de phu duong kinh canh bao 100m khi UAV vong 60–80m (OQ5). *(p01)*
5. **Guard ray bat buoc** (failure mode da tai hien that): alpha ∉(1°,89°) | |psi|≥89° | pixel ngoai frame | d>300m → `None` → fallback anchor. Khong guard: target phia sau camera project ra u≈cx va inverse **mirror** no (sai 200%). *(p01)*
6. **`alt`/`hdg`/`pitch` optional; `TelemetryFeed` sua ADDITIVE** (`_extra` + `extra(id,name)`, `alt` parse trong try/except rieng) → khong doi `fresh()`/`relative_positions()`/TTL → transport-swap 1 dong van dung (OQ1). *(p02)*
7. **Ground-contact pixel = bottom-center box** `(cx,y2)` (vat can dung tren mat dat), khong phai centroid; gater interface (`distance_m`/`bearing`/`track_id`) **khong doi**. *(p02)*
8. **Blip = 1 bieu dien duy nhat `(dx_east,dy_north)` quanh linh** — dich (geolocation, else polar fallback) + dong doi (feed, loai `"uav"`) quy ve Cartesian roi qua `BlipStore` (EMA theo **thoi gian** `a=1-exp(-dt/0.4s)` + afterglow 2.5s + prune) → renderer chi biet 1 kieu du lieu; `render_hud(..., blips=None)` legacy adapter giu test cu nguyen van. *(p03)*
9. **Follow variant B chi**: `uav_route.py` (route+guidance, sim va HUD dung chung) + `uav_patrol_sim.py` (broadcast 1Hz co `alt`; `--follow-est` nghe estimate 2Hz tu HUD → **closed-loop**, 5 mau centroid, het hieu → ve route). **Khong MAVLink** (B2) → variant A sau nay chi them module goi `follow_waypoint()`, khong viet lai phan con lai (OQ6). *(p04, p05)*
10. **`--geo` mac dinh OFF** (hanh vi cu = anchor; rollback = bo flag); badge **ASCII khong dau** (HERSHEY khong ve duoc dau tieng Viet), console/template giu dau; tach `tactical_targets.py` tu HUD (≤230 dong); module pure **khong** import `tactical_slm` (tranh keu `requests`) → loc `DANGEROUS_TARGETS` o cho goi trong HUD. *(p02–p04)*

## Backwards compat + cut line

Payload cu (khong `alt`) chay 100% (`extra()` → `None` → nominal/fallback); `render_hud` cu van ve dung (`test_telemetry_chain.py:86,130,133` khong sua); gater/SLM/template **khong cham** — chi `distance_m`/`bearing` doi nguon khi `--geo` ON; khong sua `tactical_height_anchor.py`/ `tactical_slm.py`/`tactical_tracker.py`/`tactical_video_source.py`; `test_telemetry_chain_out.png` (dang track, hien sach) phai con **rong** sau refactor renderer.

**Cut line (con 2 ngay 04–06/12)** — P0: phase 01+02+03+04 (AC6 sim: geo + blip + badge) · P1: phase 05 chi `uav_route.py` + `uav_patrol_sim.py` (patrol + route console, bo closed-loop)
**+ fix `uav_node` (buoc 9, ~4 dong + 1 test — thuoc P1 vi khong thuoc closed-loop)** · P2 (chuyen W8d1): `tactical_sim_scene.py` + est publish + soak 10 phut.

## OQ — DA CHOT 04/12 (user chot #6/#8; con lai tu quyet theo bang chung, ghi duoi day)

1. **Da roi**: sua tieu chi spec phase-04:151 thanh **additive-only diff** (roadmap W7 yeu cau
   `alt` trong payload UDP thang hon; `fresh()`/`relative_positions()`/TTL khong doi).
   Verified by grep phase-04:151 + roadmap plan.md:42.
2. **CameraPose = 1 nguon duy nhat** FOV: mac dinh 60°, muon 90° thi `--cam-fov 90` — khong
   sua code. (User decision 11/16: bo cone visual, giu text badge — KHONG tao lai module cone.)
3. **BO cham UAV tren minimap** — quyet dinh da record 02/12 (PDR:52 + plan.md:42,60 "DJI Fly
   da hien"), verified by grep 04/12 → ap dung trong phase 03, khong phai cau hoi moi.
4. **Badge ASCII khong dau** — HERSHEY khong ve duoc dau; renderer hien tai da ASCII-fold
   toan bo (verified `tactical_hud_renderer.py:34-39`); console/template giu dau day du.
5. **Pitch nominal −30°** (tilt 60° → vung phu 27–141m, phu duong kinh canh bao 100m khi UAV
   vong 60–80m) — CLI override den khi do FOV/alt/pitch thuc te (bay test dau Tuan 04–06/12).
6. **Closed-loop follow, cut line P2** (USER CHOT 04/12): phase 05 chay open-loop truoc;
   HUD publish estimate 2Hz qua UDP 8889 + sim bay theo (centroid 5 mau) la buoc cuoi —
   het thoi gian W7 thi tran sang W8d1. AC6 do duoc loi geolocation that, khong circular.
7. **`OPTIONAL_FIELDS = (alt, hdg, pitch)`**; W7 chi tieu thu `alt`. `hdg` da dat cho la ban
   drone HMC5883 (PDR:52); fallback heading = 2 diem GPS (`uav_heading_deg`) hoac `--uav-heading`.
8. **TAO `README.md`** o repo root (USER CHOT 04/12) — noi dung ngan tu CLAUDE.md + PDR,
   dat trong phase 06 (docs).
