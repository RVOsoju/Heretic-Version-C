# Phase 03 — Radar blips: EMA smoothing + afterglow

## Context Links

- Quyet dinh user 02/12: `../261015-1637-phase5-3-month-roadmap/plan.md:57-63`
  (blip dich theo `track_id` + dong doi theo node-id; **EMA + afterglow 2–3s**; bo log
  duong bay; bo cham UAV — xem OQ3)
- PDR S4 + §7 step 6: `../../docs/project-overview-pdr.md:52,119`
- Spec phase-04 (minimap/cone da bo 11/16): `../261015-1637-phase5-3-month-roadmap/phase-04-fov-patrol-and-integration.md:30,94`
- Code hien tai: `../../tactical_hud_renderer.py:30-31,59-62,65-137,164-196`
  (`draw_minimap` 73 dong: ring `:84-87`, dich polar `:90-99`, dong doi GPS `:102-111`,
  cham UAV `:113-119`, mui ten N `:121-133`, tam linh `:136-137`)
  · `../../heretic_phase4_hud.py:107-123` (`minimap_units_from_feed`)
  · `../../tactical_telemetry_feed.py:69-82` (`relative_positions`, da la Cartesian dx/dy)
- Loai danger: `../../tactical_slm.py:37` (`DANGEROUS_TARGETS`, 5 class — `person` loai)

## Overview

- **Priority:** P1 · **Status:** pending · **Effort:** 3.5h · **Blocked by:** Phase 02
- Mot noi duy nhat ve **Cartesian blip** `(dx_east, dy_north)` quanh linh, 2 nguon
  (dich + dong doi), 1 store co EMA + afterglow, renderer chi ve theo state.
- Xoa duong ve rieng biet `units` (polar) va `gps_units` (Cartesian) trong renderer →
  1 vong lap duy nhat (DRY: hien `:90-99` va `:102-111` gan giong nhau ~90%).

## Key insights

1. **Da co san**: xoay heading-up (`_rot_xy` `:59-62`, `phi` `:78`) + mui ten N (`:121-133`)
   + ring 25/50/100m (`:84-87`) + mau RED/BLUE (`:20-21`). **Khong viet lai** — chi thay
   2 vong blip bang 1 vong blip-co-state.
2. **EMA theo thoi gian, khong theo so khung**: `a = 1 - exp(-dt/TAU_S)` (TAU 0.4s).
   EMA theo so khung (a=0.35 moi khung) se mem/khong tuy khung hinh 15 vs 35 FPS →
   blip bi tre khac nhau tuy may. `dt` lay tu timestamp cua chinh frame (khong dong ho
   thu hai).
3. **Afterglow = 3 state**, khong can alpha blending (OpenCV draw hinh khong co alpha
   truoc khi `addWeighted` ca frame → dat):
   `live` (moi cap nhat ≤ 0.5s) = cham dan + vien · `fading` (0.5–2.5s, **dung tai vi tri
   cuoi**, khong tiep tuc EMA) = vien hong mau dim · > 2.5s = xoa khoi dict (bounded).
4. **Keying**: dich = `track_id` (khong co track_id — sim/`--demo` → key `"det:<class>"`,
   bounded, khong phat sinh blip moi khung); dong doi = node id (loai `"uav"` nhu
   `minimap_units_from_feed:115` dang lam). `BlipStore.prune(now)` xoa key qua afterglow →
   khong roi bo (gater `last_warned` tung bi review noi len loi nay, `tactical_slm.py:82`).
5. **`person` khong len radar la dich**: chi blip dich khi class ∈ `DANGEROUS_TARGETS`.
   Loc o **cho goi trong HUD** (module blips khong import `tactical_slm` → khong keu
   `requests`, giu module blips pure). Dong doi da nhan biet (`side == "friendly"`) → ve
   xanh, khong canh bao (da co `heretic_phase4_hud.py:203`).
6. **Legacy path phai song** de test cu khong sua: `render_hud(..., blips=None)` → tu
   chuyen `tactical_data` (polar `distance_m`/`angle_deg`) + `gps_units` thanh blip
   "live" → 1 duong ve duy nhat. `test_telemetry_chain.py:86,130,133` goi theo cach cu.
7. **Cham UAV (OQ3)**: PDR:52 + roadmap 02/12 ghi "bo cham UAV (DJI Fly da hien)".
   Day la quyet dinh user → **khong tu xoa**; plan nay de 1 TODO rieng (mac dinh **giu**,
   `_draw_uav_dot`), chi xoa khi user confirm. Xoa thi `uav_frac` thanh tham so chet →
   phai cap nhat 3 loi goi trong test.

## Requirements

**Functional**
- `BlipStore`: `update(key, dx, dy, ts, side)` (EMA, lan dau = snap), `items(now)` →
  `[(dx, dy, side, state)]` (state ∈ `{"live","fading"}`), `prune(now)`, `__len__`.
- `enemy_blips(tactical, soldier_latlon)` → `[(key, dx, dy, ts, "enemy")]`: uu tien
  `t["ground_latlon"]` (phase 02) → ENU; else polar `(distance_m, angle_deg)` →
  `dx = d·cos(a)`, `dy = d·sin(a)` (cung quy uoc goc `tactical_hud_renderer.py:26-28`).
- `friendly_blips(feed, soldier_latlon)` → `[(node_id, dx, dy, ts, "friendly")]` tu
  `relative_positions`, loai `"uav"`.
- `blips_from_legacy(tactical_data, gps_units)` → list blip "live" (adapter cho `blips=None`).
- `render_hud(..., blips=None)`; `draw_minimap(frame, blips, heading_deg=None, uav_frac=...)`.
- HUD: moi khung `store.update(...)` cho dich (da loc `DANGEROUS_TARGETS` + `side=="enemy"`)
  va dong doi → `store.prune(now)` → `render_hud(..., blips=store.items(now))`.

**Non-functional**
- `tactical_radar_blips.py` ≤ 150 dong; `tactical_hud_renderer.py` **≤ 200** sau khi gop
  2 vong blip (hien 196 → ky vong ~185).
- CPU: `items()` + EMA O(n_blip), n ≤ ~20 → < 0.1ms; khong cap nhat numpy frame.
- Afterglow khong duoc tiep tuc di chuyen blip (vi tri dong bang) — neu khong "ma" se
  nhin giong anh guong, khong phan biet duoc mat target.
- Comment vi khong dau, khong ref plan.

## Architecture

```
per frame (HUD):
  tactical[] (co ground_latlon? / distance_m+angle_deg)      feed.relative_positions(soldier)
        │ loc: side=="enemy" AND class in DANGEROUS_TARGETS         │ loai "uav"
        ▼                                                            ▼
  enemy_blips(...)  ──► [(track_id|det:class, dx, dy, ts, "enemy")]   friendly_blips(...)
        └───────────────────────┬────────────────────────────────────┘
                                ▼
                     BlipStore.update(key, dx, dy, ts, side)
                       EMA: a = 1 - exp(-dt/0.4); lan dau snap
                       last_seen[key] = ts  (fading dung vi tri cuoi)
                                │
                     BlipStore.prune(now)  (xoa > AFTERGLOW_S = 2.5s)
                                ▼
                     items(now) → [(dx, dy, side, "live"|"fading")]
                                ▼
   render_hud(blips=...) → draw_minimap: xoay _rot_xy(phi) → pixel → ve
        live   = cham dan R5 + vien R8 (do = dich, xanh = dong doi)
        fading = vien hong R6 mau dim (khong cham dan)
```

## Related Code Files

**Create**
- `tactical_radar_blips.py` (~140 dong): `EMA_TAU_S`, `AFTERGLOW_S`, `STALE_LIVE_S`,
  `BlipStore`, `enemy_blips`, `friendly_blips`, `blips_from_legacy`, `enu_from_latlon`.
- `test_radar_blips.py` (~140 dong).

**Modify**
- `tactical_hud_renderer.py` — `draw_minimap` (bo 2 vong `:90-111`, thay bang vong blip
  co state), `render_hud` (them `blips=None`, legacy adapter), giu nguyen ring/N-arrow/
  soldier-center/UAV-dot (tru khi OQ3 confirm).
- `heretic_phase4_hud.py` — tao `BlipStore` canh `TrackStore` (`:215`), cap nhat + prune +
  truyen `blips=` tai ca 2 noi goi `render_hud` (`:230`, `:291`).

**Delete** — khong (chi thay the khoi code ve blip cu trong renderer).

## Implementation Steps

1. `tactical_radar_blips.py`: hang so + `enu_from_latlon(latlon, soldier_latlon)` (tai dung
   `EARTH_M_PER_DEG_LAT`, `cos(lat)` — giong `tactical_telemetry_feed.py:79-80`).
2. `BlipStore`: dict `key → [dx, dy, ts, side]`; `update` EMA bang `1 - exp(-dt/TAU)`;
   `items(now)` tra state theo `now - ts`; `prune(now)` xoa key > `AFTERGLOW_S`.
3. `enemy_blips` / `friendly_blips` / `blips_from_legacy`.
4. Renderer: `draw_minimap(frame, blips, heading_deg=None, uav_frac=(0.15,0.18))` — 1 vong
   for loop, xoay `_rot_xy`, clamp trong map (`:95-96` dang co, giu), ve theo state.
   `render_hud(..., blips=None)`: `if blips is None: blips = blips_from_legacy(tactical_data, gps_units)`.
5. HUD: `store = BlipStore()` (`:215`), trong vong live (`:284-292`) va nhap sim (`:229-231`):
   loc dich nguy hiem → `update` → `prune` → `items` → `render_hud(blips=...)`.
6. `test_radar_blips.py` (pattern `test_telemetry_chain.py`).
7. Verify: `py_compile` + `wc -l` + `--sim` (khong `--geo`) ra PNG radar co blip + `test_telemetry_chain.py` PASS toan bo (>= 22 check) + `test_tracking.py`.

## Todo List

- [ ] `tactical_radar_blips.py`: constants (`EMA_TAU_S=0.4`, `AFTERGLOW_S=2.5`, `STALE_LIVE_S=0.5`)
- [ ] `enu_from_latlon(latlon, soldier_latlon)` (equirect, tai dung hang so feed)
- [ ] `BlipStore.update` EMA theo thoi gian (`a = 1 - exp(-dt/TAU)`, lan dau = snap)
- [ ] `BlipStore.items(now)` → state `live`/`fading`; `prune(now)`; `__len__`
- [ ] `enemy_blips` (uu tien `ground_latlon`, else polar `distance_m`+`angle_deg`)
- [ ] `friendly_blips` (tu `relative_positions`, loai `"uav"`)
- [ ] `blips_from_legacy(tactical_data, gps_units)` (adapter cho `blips=None`)
- [ ] Renderer: gop 2 vong blip (`:90-111`) → 1 vong co state; `draw_minimap(blips, ...)`
- [ ] Renderer: `render_hud(..., blips=None)` + legacy adapter; giu ring/N-arrow/soldier/UAV-dot
- [ ] HUD: `BlipStore` + loc `DANGEROUS_TARGETS` + `side=="enemy"` + `update`/`prune`/`items`
- [ ] HUD: nap o ca nhap `--sim` (`:229`) va vong live (`:289`)
- [ ] TODO OQ3 (bo cham UAV) — **giu** neu chua confirm; comment giai thich vi sao con do
- [ ] `test_radar_blips.py`: EMA — buoc nhay 30m → sau 1 update ≈ `a·30`, hoi quy ve < 1m sau ~2s
- [ ] `test_radar_blips.py`: afterglow — ngung update → con `fading` o t+1.0s, het sau 2.5s, `len(store)==0` sau `prune`
- [ ] `test_radar_blips.py`: EMA **khong** tiep tuc chay khi fading (vi tri bang gia tri cuoi)
- [ ] `test_radar_blips.py`: keying — 2 `track_id` = 2 blip; `track_id=None` → 1 blip `"det:<class>"`; node id → blip friendly; `"uav"` bi loai
- [ ] `test_radar_blips.py`: `person` (class dan thuong) **khong** tao blip dich (loc o HUD — test qua helper loc)
- [ ] `test_radar_blips.py`: vi tri pixel tren radar — blip `(dx=30, dy=0)` → tam khoi pixel do gan `cx + 30·px_per_m`
- [ ] `test_radar_blips.py`: heading-up — `heading_deg=90` (nhin Bac) blip Bac `(0,+30)` nam **tren** tam
- [ ] `test_radar_blips.py`: legacy — `render_hud(..., gps_units=...)` (khong blips) van ve + khong doi anh so voi truoc khi refactor (cung so pixel khac nhau 0)
- [ ] Chay: `test_radar_blips.py`, `test_telemetry_chain.py` (PASS toan bo, >= 22 check), `test_tracking.py`, `test_link_loss.py`, `--sim`
- [ ] `wc -l`: blips ≤150, renderer ≤200

## Success Criteria

- `test_radar_blips.py` PASS toan bo (≥ 12 check), exit 0.
- `test_telemetry_chain.py` khong regression — so `PASS` >= 22 (baseline 19 check do 04/12 + 3 check phase 02), exit 0 → chung to legacy path con song.
- `--sim` ra `sim_hud_*m_*.png` co blip do (dich) + xanh (dong doi khi `--telemetry`),
  blip **muot** khi target di chuyen (khong nhay cac-cac).
- Renderer `wc -l` ≤ 200; blips module ≤ 150.
- Do hieu nang: `[FPS]` trong vong live khong giam so voi truoc khi refactor (khong
  them ~0.1ms/frame) — so sanh 30 khung truoc/sau.
- Afterglow quan sat duoc trong sim: tat target (ket thuc frame co target) → blip con
  ~2.5s roi mat dan (ghi lai vao journal phase 06).

## Risk Assessment

| Risk | L | I | Mitigation |
|------|---|---|------------|
| EMA theo so khung → blip bi tre khac nhau 15 vs 35 FPS | M | M | EMA theo `dt` (`1-exp(-dt/TAU)`) + test voi 2 ty le khung |
| Blip roi bo (key khong bao gio prune) → RAM tang + ve mac | M | M | `prune(now)` moi khung + test `len(store)==0` sau afterglow |
| `track_id=None` (sim/demo) → blip moi key moi khung (nhot nhieu) | H | M | Key `"det:<class>"` bounded (toi da 5 class × 2 side = 10) + test |
| Sau khi refactor, test cu fail vi doi signature | M | M | `blips=None` mac dinh + legacy adapter; chay `test_telemetry_chain.py` ngay sau buoc 4 |
| Xoa cham UAV khi chua duoc confirm (dao nguoc quyet dinh user) | L | M | Mac dinh **giu**; TODO OQ3 rieng, chi xoa sau khi user chot |
| Renderer vuot 200 dong sau khi them badge (phase 04) | M | L | Gop 2 vong blip truoc (tiet ~20 dong) → con cho cho phase 04; do `wc -l` o ca 2 phase |
| Blip dich sai vi tri khi `--geo` OFF (polar fallback) | M | L | Polar fallback = chinh duong cu (`:90-99`) → khong te hon; test ca 2 nguon |

## Security Considerations

Khong input mang moi. `key` la string tu `track_id`/node id — **khong** dung key lam ten
file/lenh (chi trong dict) → khong co injection. Vi tri blip clamp trong map
(`:95-96`) → GPS rac (vi du node gui lat/lon 0,0) khong lam vo vong lap ve.

## Next Steps

- Phase 04: badge FOV + follow guidance (cung file renderer → tuan tu sau phase nay).
- Phase 05: sim de blip dich di chuyen that (target GT) → EMA/afterglow co du lieu that.
