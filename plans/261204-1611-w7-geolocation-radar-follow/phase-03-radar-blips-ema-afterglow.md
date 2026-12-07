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

- **Priority:** P1 · **Status:** completed (07/12) · **Effort:** 3.5h · **Blocked by:** Phase 02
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

- [x] `tactical_radar_blips.py`: constants (`EMA_TAU_S=0.4`, `AFTERGLOW_S=2.5`, `STALE_LIVE_S=0.5`)
- [~] ~~`enu_from_latlon(latlon, soldier_latlon)`~~ — **BO (YAGNI)**. `ground_latlon` khong
  duoc them vao `tactical` (quyet dinh phase 02) nen ham nay khong co loi goi nao. Do
  500 diem 0.5–300m: polar→Cartesian **sai so 5.68e-14 m** → ENU that khong can nua.
- [x] `BlipStore.update` EMA theo thoi gian (`a = 1 - exp(-dt/TAU)`, lan dau = snap).
  Do duoc: nhay 30m qua 2.0s o 15 FPS = `29.797862`, o 35 FPS = `29.797862`, cong thuc
  lien tuc `30·(1-exp(-2/0.4))` = `29.797862` — trung tuyet doi 6 chu so. So du sau 5τ = 0.202m.
- [x] `BlipStore.items(now)` → state `live`/`fading`; `prune(now)`; `__len__`. Bounded:
  500 track lien tieu + prune moi khung → `len=3`.
- [x] `enemy_blips` — **chi polar** (`distance_m` + `angle_deg`), khong uu tien
  `ground_latlon` (see `enu_from_latlon` o tren). `person` + `side=friendly` bi loc.
- [~] ~~`friendly_blips(feed, soldier_latlon)`~~ — **BO (DRY)**. `minimap_units_from_feed`
  (`tactical_targets.py:123-139`) da loc node `"uav"` va tra Cartesian `(dx, dy)` san trong
  `(uav_frac, gps_units)`. Viet them mot ham doc feed lan nua = hai noi loc `"uav"` lech
  nhau mot ngay. **Them vao do:** `frame_blips(store, tactical, dangerous, gps_units, now)`
  la driver per-frame ma plan chua duyet — dong doi GPS di thang (state `live`, khong EMA,
  khong afterglow) vi feed 1Hz cho `a = 1-exp(-1/0.4) = 0.92` moi goi (gan nhu khong mem)
  va `relative_positions` da loc stale bang `STALE_AFTER_S=5s` (afterglow 2.5s chi la tre
  them 2.5s). Store chi that su can cho dich.
- [x] `blips_from_legacy(tactical_data, gps_units)` (adapter cho `blips=None`)
- [x] Renderer: gop 2 vong blip → 1 vong co state; `draw_minimap(frame, blips, ...)`.
  chung minh 2 vong cu trung nhau truoc khi gop: 7 heading × 300 diem, **max lech 9.59e-14**.
- [x] Renderer: `render_hud(..., blips=None)` + legacy adapter; giu ring/N-arrow/soldier/UAV-dot
- [x] HUD: `BlipStore` + loc `DANGEROUS_TARGETS` + `side=="enemy"` + `update`/`prune`/`items`
- [x] HUD: nap o ca nhap `--sim` (`:198-202`) va vong live (`:276-281`)
- [x] OQ3 (bo cham UAV) — **GIU** theo quyet dinh user; comment giai thich tai
  `tactical_hud_renderer.py:117`. Khong tu xoa.
- [x] `test_radar_blips.py`: EMA — buoc nhay 30m → `a=0.1535` o 15 FPS, dx 34.606;
  doc lap FPS (15 == 35 == exact); so du sau 5τ = 0.202m
- [x] `test_radar_blips.py`: afterglow — live ≤0.5s, fading 0.5–2.5s, het sau 2.5s,
  `prune` tra 1 + `len==0`
- [x] `test_radar_blips.py`: EMA khong tiep tuc chay khi fading — `items(101.0)[:2] ==
  items(102.0)[:2] == (5.0, 7.0)`
- [x] `test_radar_blips.py`: keying — `trk:<id>` khi co track_id, `det:<class>` khi khong;
  `person` va `side=friendly` khong vao list. (Node id friendly khong qua store — see `frame_blips`.)
- [x] `test_radar_blips.py`: vi tri pixel — blip 40m Bac → cham dan dung pixel exact RED
- [x] `test_radar_blips.py`: heading-up — `heading_deg=0` (nhin Dong) blip Dong nam **tren**;
  `heading_deg=None` (North-up) blip Dong nam ben phai
- [x] `test_radar_blips.py`: legacy — duong **DICH** byte-identical voi HEAD (**0/1020**
  to hop, do lai 07/12 — so lieu lan truoc trong file nay SAI, xem duoi). Duong
  **DONG MINH GPS** moi khong con "0 pixel khac nhau", va chi khi vuot 100m.
  → xem "Thay doi hanh vi" duoi day, **can user chot**.
- [x] `test_radar_blips.py`: them **9 check** cho `frame_blips` — driver per-frame duy
  nhat ma ca hai nhanh HUD dung, truoc day **0 test nao cham**. Coverage `trace.Trace`
  xac nhan dong 150–153 truoc day THIEU → nay **COVERED**. Kem gate pixel qua
  `render_hud` (truoc chi test truc tiep `draw_minimap`) + nhanh blip dong doi fading
  (truoc day "chay chet", khong check nao).
- [x] Ma tran day du (07/12): `test_radar_blips` **42/42** · `test_telemetry_chain`
  22/22 · `test_link_loss` 7/7 · `test_geolocation` 33/33 · `test_tracking` 7/7 ·
  `test_360p_precision` exit 0. Tong **111 PASS / 0 FAIL / 6 exit 0**. 3 lan chay lien
  tiep → 1 md5 duy nhat (tat dinh). `--sim` mot vong = 15 alert / 1 quiet (baseline).
- [~] `wc -l`: blips **152** (vuot 2 dong so muc tieu ≤150), renderer **200** (dung
  nguat), HUD **299**, test **346** (vuot 73% nguat 200 — nhieu nhat repo, ke sau
  `test_geolocation.py` 214). **Khong tach**: hai nua (store/toan vs pixel/render) Phu
  thuoc nhau, tach se sinh import-tu-test-file. Ghi nhận deviation, xu ly o phase 06.

## Thay doi hanh vi duy nhat cua buoc nay (CAN USER CHOT)

Gop 2 vong blip xong, mot vong phai chon kieu clamp. **Hai vong cu khong giong nhau o
cho nay**: vong polar (dich) clamp *khoang cach* ve `WARN_RANGE_M`; vong Cartesian
(`gps_units`) khong clamp khoang cach, chi clamp *pixel*.

Chon **clamp ban kinh** cho ca hai (vong polar cu da lam vay, va no khop voi y doc san
cua renderer: "100m = mep map").

### Pham vi that su — do lai 07/12 (so lieu lan truoc trong muc nay SAI)

Diff pixel **HEAD vs hien tai** tren luoi 17 khoang cach (10→1000m) × 10 goc × 6 heading
= **1020 to hop**, tach rieng tung duong:

| duong | to hop khac nhau | ket luan |
|---|---|---|
| **DICH** (`tactical_data` → vong polar cu) | **0 / 1020** | **byte-identical.** `HEAD:tactical_hud_renderer.py:92` da co `d = min(float(dist), WARN_RANGE_M)` san → gop hai vong **khong doi gi ca** voi dich |
| **DONG MINH** (`gps_units` → vong Cartesian cu) | 629 / 1020, **tat ca > 100m** | ≤100m byte-identical; chi don vi GPS vuot 100m moi bi anh huong |

→ Success Criteria "cung so pixel khac nhau 0" **DAT** cho duong dich — va duong chi
nay la duong duy nhat HUD thuc su dung (`--sim` khong co feed GPS nen `gps_units` rong).
Chi duong dong minh GPS moi can user chot.

### Ba he qua cho don vi dong minh vuot 100m

Don vi 140m Bac, North-up (ban kin **do tu pixel**, khong hardcode — de INFO khong lech
khi hinh hoc map doi):

| | cu (chi clamp pixel) | moi (clamp ban kinh) |
|---|---|---|
| pixel | `(1168, 16)` — bi day ra **top edge** | `(1168, 24)` — nam **dung vong 100m** |
| ban kin ve duoc | **109.1m** (khong trung vong nao) | **100.0m** |
| sai so so voi 140m that | **30.9m** | **40.0m** |

**Sua loi so lieu**: bang lan truoc ghi "sai so true-range cu ~40m / moi 0". **Ngoc
nguoc** — "0" chi nghia "nam dung tren vong", khong nghia "range dung". Theo true-range
thi vong moi **te hon** o case truc (40.0m > 30.9m).

He qua lan truoc chua ghi — o map la **vuong** nen duong cheo dai hon truc: nua chieu
sau clamp pixel = 96px = **109.1m tren truc** nhung **154.3m o duong cheo**.

| khoang cach | huong truc | huong cheo |
|---|---|---|
| 100–109m | cu bi cat → ~108m; moi 100m → **moi ro hon** (tren vong co nhan) | cu **exact** ≤1.1m; moi 100m → **moi te hon** ≤9.6m |
| 110–154m | cu ~108m; moi 100m (ca hai deu sai, moi nhat quen thuoc) | cu **exact** 110→152.5m; moi 100m → **te hon den 52m** |
| >154m | cu bi cat → ~108m; moi 100m | cu bi cat → ~152m; moi 100m |

**Danh doi can chot**: vong cu exact den 154m o huong cheo, vong moi luon 100m. Chon
clamp ban kinh = **chap nhan mat do chinh xac o huong cheo** de doi lai (a) nhat quan
giua hai duong — het bug "cung 140m, khac huong, hai hanh vi" ma reviewer chi ra; (b)
don vi vuot vach luc nao cung nam tren vong 100m: "it nhat 100m, dung huong do" thay vi
"bi nam o vung goc khong nhan".

**Muc do khan cap**: thap. Don vi dong minh chi ton tai khi `--telemetry` + node GPS
that (B4 — chua ve, dat 04/12). `--sim` khong co no. Neu node that bay >100m xa linh
thi moi anh huong; do chinh xac 100m tren map la chap nhan duoc cho mot don vi **khong
phai de doi**.

## Success Criteria

- [x] `test_radar_blips.py` PASS toan bo (≥ 12 check), exit 0 → **42/42 PASS** (33 ban
  dau + 9 check moi cho `frame_blips` / gate qua `render_hud` / nhanh dong doi fading).
- [x] **Duong dich byte-identical voi HEAD** — diff pixel 1020 to hop (17 khoang cach ×
  10 goc × 6 heading), max khac **0px**. Day la bang chung manh nhat: Success Criteria
  "cung so pixel khac nhau 0" **dat**, khong phai duoc kien hang.
- [x] `frame_blips` (driver per-frame duy nhat) duoc cover — `trace.Trace` xac nhan
  dong 150–153 truoc day THIEU → nay COVERED.
- [x] `test_telemetry_chain.py` khong regression → PASS (legacy path con song).
- [x] `--sim` ra `sim_hud_*m_*.png` co blip do. **Xac minh o muc pixel** (khong doi so
  mau — mask mau tung bao dong gia vi mui ten N ve SAU blip va AA tren len no): render
  cung input hai lan, lan khac duy nhat `blips`, hieu anh → pixel blip. Ket qua 16 khung
  sim: khung dau **SNAP** 95.45m (true 95), 14/16 khung ≥5m ve **dung pixel EMA du bao
  (sai so 0.00px)**; 2 khung <5m le ≤1px vi marker lich (ve sau blip) che cung trong blip
  (do ra: o 1m mat 22px, bbox 17 hang thay vi 19) — thu tu ve do la dung. Blip dich Tay
  khi `heading_deg=-180` nam **tren** map (tam `(100.0, 16.0)`, truc x dung `100.0`).
  PNG that `sim_hud_95m_alert.png`: `(1168,28) = (0,0,255)`, doi xung 95m ve Nam trong.
- [x] Renderer `wc -l` ≤ 200 → **200 OK** (dung nguat, khong con cho cho phase 04 — xem
  risk duoi); blips module ≤ 150 → **152** (vuot 2 dong).
- [x] Do hieu nang — **do truc tiep, khong can chay clip that**. FPS that bi YOLO inference
  chi phoi nen do Nguyen vong lap moi la chi so dung:
  | | 5 blip | 20 blip |
  |---|---|---|
  | `frame_blips` (store + EMA + prune) | 9.7 µs | 33.5 µs |
  | vong blip trong `draw_minimap` (hieu so voi 0 blip) | +0.040 ms | +0.199 ms |
  | **tong duong blip** | **0.050 ms** | **0.233 ms** |
  | % nganh kinh khung @30 FPS (33.333 ms) | 0.15% | **0.70%** |

  Muc tieu plan "< 0.1ms" danh cho store+EMA: do duoc **0.034 ms** @20 blip → dat.
 Renderer cu cung co 2 vong blip (polar + Cartesian) ve cung so luong hinh nen khong co
  cong viec OpenCV them; vong moi chi them `math.hypot` + clamp ban kinh (~1-2 µs/blip).
- [ ] Afterglow quan sat duoc trong sim — **khong quan sat duoc**: sim khong co trang
  thai mat box giua cac khung (moi khung deu co target). Da test bang unit test
  (`fading` dung vi tri cuoi, het sau 2.5s) + xac nhan tren PNG. Quan sat that can
  clip UAV that → de lai phase 06.

## Bai hoc da tra loi (ghi lai de khong lam lai)

1. **Mask mau de xac minh blip = sai.** Renderer ve ring → blip → cham UAV → **mui ten N**
   → cham lich. Mui ten N `(0,220,255)` thickness 2 + LINE_AA ve **sau** blip; blip nam
   trong ~2px cua no se bi AA tron thanh `(0,45,255)` — van do vuot troi nhung khong con
   exact `RED`. Mask `(r>150)&(g<100)&(b<80)` con bat ca pixel AA cua ring xanh
   `(11,34,153)`/`(10,36,155)` → centroid bi keo ve mui ten N, bao "ban kinh 58.2m cho
   target 95m". **Ket luan: diff voi baseline `blips=[]`, khong doi mau.**
2. **`--sim` khong co dinh (non-deterministic) o muc byte** (`blink_on = int(now*2) % 2
   == 0`, nhap 2Hz theo dong ho that). Gate "so sanh byte PNG" vo nghia. **Log thi co dinh.**
3. **Gater sat hoa theo so vong**: `should_alert` pop key khi `distance >= warn_range`
   (100m). Mot vong 95→1 chi 1 quiet (90m). Nhung gater song het process, vong 2 `last_warned
   = 1.0` va 95m < 100m nen key khong bao gio pop → **moi vong sau im tinh vinh vien**.
   `--sim-seconds N` lap lai vong qua `while True` nen `--sim --sim-seconds 6` ra ALL QUIET
   — **khong phai regression**. Bat ky gate "dem alert" nao phai dung **mot vong**
   (`--sim` khong `--sim-seconds`).
4. **`python -I` imply `-P`** → thu tuc chay khong duoc them vao `sys.path`, import
   `tactical_hud_renderer` fail. Da xac nhan khong co file nao trong repo che stdlib
   ("shadowing stdlib: NONE") nen convention cu `.venv/bin/python test_x.py` (khong `-I`)
   an toan. `-I` chi can cho script scratch trong `/tmp`.
5. **Bai hoc #1 bi lap lai — va lan nay do chinh toan bo minh.** Viet gate pixel moi cho
   `render_hud`, toi dung lai helper loc mau cu va no **THAT BAI** o mau
   `(82.4m, 90.6°, heading 180)`: `phi = −90°` nen mui ten N chi huong Dong, cung huong
   voi blip → mui ten ve sau che het pixel do. Gate 40 mau cu PASS **chi vi seed hien
   tai khong sinh ra to hop do** — mot qua bom hen bao, khong phai mot gate xanh.
   **Da chuyen ca 2 gate sang diff-against-baseline (`blip_near`)** va xoa helper loc mau.
   Rules: moi gate pixel moi tu dung diff-baseline; va **mot check PASS voi mot seed
   khong chung minh no dung** — phai tim co ton tai input lam no fail.
6. **Do ra thi sai theo nhieu hon mot cach.** Lan nay: (a) helper do ban kin lay centroid
   cua *moi pixel BLUE* → bi cham lich o tam (cung mau, ve sau) keo ve 0 → bao "40 m" cho
   moi khoang cach; (b) `trace.Trace` khong co `runcall` (la `runfunc`). Ca hai deu nam
   sau khi da viet ket luan. **Do thanh co so truoc khi ket luan, khong sau.**

## Review 07/12 (code-reviewer, doc lap) — 8.5/10, 0 Critical

Bao cao day du: `../../plans/reports/reviewer-0712-phase03-radar-blips.md`. Reviewer tu
so hoa lai moi thu (khong tin so trong plan nay) va **dong y** ca 3 quyet dinh chu dich.
No chi ra asymmetry cu con la **loi that**, khong chi la khac biet phong cach: cung 140m,
don vi huong truc bi ve sai ban kinh **109m** (khong trung vong nao), don vi cheo giu
**dung** 140m nhung nam o vung goc khong nhan → cung range, khac huong, hai hanh vi.

**Da sua ngay (loi comment tu sinh ra, khong doi hanh vi):**
- `tactical_radar_blips.py:19-20` — comment ghi "4000 diem den 148m, sai so 0.0000m" la
  so cua **probe scratch**, khong phai cua test shipped. Do lai theo test that: 500 diem
  0.5–300m, max 5.68e-14m.
- `tactical_hud_renderer.py:117` — plan tick `[x]` "comment giai thich vi sao GIU cham
  UAV" nhung comment cu chi mo ta, khong noi vi sao giu. Da bo sung (khong nhac den plan
  artifact), kem hệ quả neu xoa: `uav_frac` thanh tham so chet + 3 loi goi test phai doi.

**Chua sua — can user chot (xem "Cau hoi mo" duoi day):** I-1 (dong ho sim vs PNG),
M-2 (schema 6c vs 8c, CLAUDE.md stale), M-10 (ty le cham UAV +13.6%, co tu truoc).
**Giữ theo ly do:** `BLUE_DIM` + nhanh friendly-fading (M-4) la 1 ternary, renderer la ham
ve thuan tuy net input ma caller gui; bo no = layering chinh sach caller vao renderer, va
phase 05 (UAV patrol sim) co the can don vi friendly di qua store. **Da them 2 check
pixel (07/12)** → nhanh nay duoc cover, khong con "chay chet".

## Cau hoi mo (chua giai quyet — can user)

1. **Clamp bán kính blip — cần user chốt** (đã sửa phạm vi 07/12, xem mục
   *"Thay doi hanh vi duy nhat cua buoc nay"* phía trên — số liệu ở đó đã được đo lại từ
   `git show HEAD:`). Tóm lại: đường **dịch byte-identical (0/1020 tổ hợp)** nên Success
   Criteria **đạt**, không phải waive; chỉ đường **đồng minh GPS >100 m** bị ảnh hưởng,
   trong đó có một regression chưa ghi trước đây: đơn vị đồng minh **đường chéo 110–154 m**
   vốn exact (vòng cũ vẽ tới 154 m theo đường chéo) nay bị clamp về 100 m → sai tới 52 m.
   **Khuyến nghị: GIỮ clamp** (đổi lại độ chính xác hướng chéo để lấy nhất quán giữa hai
   đường + mọi đơn vị vượt tầm nằm trên vòng 100 m có nhãn). **Khẩn cấp thấp**: B4 chưa về,
   `--sim` không có đơn vị đồng minh.
2. **I-1 (Important, duy nhất mức cao):** PNG sim committed có blip **lệch 12–30 m** so với
   khoảng cách trong tên file (sim đi 95→1 m trong ~1.6 s ≈ 59 m/s; EMA trễ = v·τ → true
   1 m cho blip 13.5 m). Đây **không phải lỗi đường live** (5 m/s → trễ 2 m ≈ 1.8 px).
   Nhưng PNG này đang được track và dùng làm bằng chứng acceptance headless. Chọn:
   (a) sim dùng clock nhân tạo `now = sim_t0 + i*1.0` → a=0.918/khung, blip sát true
   distance, nhưng đổi cả 16 PNG; (b) giữ nguyên + in 1 dòng cảnh báo + ghi plan.
3. **M-2:** radar lọc theo `DANGEROUS_TARGETS` (5 class) nhưng vòng bbox **không lọc** →
   video vẽ box đỏ "DICH" còn minimap im lặng. Với weight **6c** thì vô hại (schema chốt
   01/12 là `person` + 5); chỉ ảnh hưởng weight 8c/COCO legacy. Kèm: **CLAUDE.md vẫn ghi
   "8-class / 7 class alert"** trong khi PDR:53 ghi 6 class → tài liệu stale. Bằng chứng
   có ngày: `prepare_heretic_6c_dataset.py:26` ghi rõ re-scope 8c → 6c ngày **01/12**
   (bỏ bus + boat), và `tactical_slm.py:37` đã khớp 6c. Chỉ CLAUDE.md là chưa theo.
   **Tester 07/12 tìm ra cùng một vấn đề từ đầu kia:** `DANGEROUS_TARGETS`
   (`tactical_slm.py:37`) chỉ có 5 class nên **`bus` và `boat` không alert *và* không lên
   radar** — chúng nằm ở *cả hai* danh sách. Đã xác minh ở HEAD
   (`git show HEAD:tactical_slm.py`) nên đây là **có từ trước, không phải regression của
   phase 03**. Nếu chốt schema 6c thì vô nghĩa (6c không có bus/boat); nếu quay lại 8c
   thì phải thêm `bus`, `boat` vào `DANGEROUS_TARGETS` *và* sửa CLAUDE.md cho khớp.
   → Đây chính là câu hỏi schema đã mở (M-2), tester chỉ tình cờ đi tới từ phía khác.

   **Mức độ thực tế cao hơn tester nghĩ** (tôi đo thêm 07/12): `--model` default là
   `yolo26n.pt` = **COCO-80**, mà COCO **có** `bus` và `boat`. Nghĩa là lệnh mặc
   định `python heretic_phase4_hud.py` — không cần weight 8c nào — đã vẽ box đỏ "DICH"
   cho bus/boat mà không alert, không lên radar. Kèm theo: COCO không có `soldier` cũng
   không có `military_vehicle`, nên hai class alert quan trọng nhất **không bao giờ fire**
   với model mặc định. Đây là lý do M-2b (đổi default) và M-2 nên chốt cùng nhau.
4. **M-2b:** `--model` default vẫn là `yolo26n.pt` (COCO-80) và help text còn gợi ý
   `yolo26s-military-8c-k2.pt` — có đổi sang 6c không?
5. **M-5:** PDR ghi "bỏ chấm UAV (DJI Fly đã hiện)", quyết định user OQ3 ghi "giữ".
   Mâu thuẫn tài liệu chưa giải — cái nào thắng?
6. **M-10 (có từ trước, ngoài diff này):** chấm UAV **sai tỷ lệ +13.6%** —
   `minimap_units_from_feed` chia `/WARN_RANGE_M` rồi `draw_minimap:118` nhân `* s` (200px)
   thay vì `* (s-24)` (176px). Đo: UAV 50 m → vẽ 56.8 m; 100 m → **113.6 m, nằm NGOÀI
   vòng 100 m** dù docstring ghi "canh = 100 m". Sửa 1 dòng nhưng đổi vị trí chấm UAV ở
   mọi khung → nên tách khỏi diff phase 03 (giữ tính chất "1 commit/phase → revert riêng").
7. Reviewer ghi chú: `plans/261015-.../phase-04-fov-patrol-and-integration.md:101,110`
   còn tham chiếu `draw_minimap (:55)` + signature cũ → cập nhật line number trước khi
   làm phase 04.

## Risk Assessment

| Risk | L | I | Mitigation |
|------|---|---|------------|
| EMA theo so khung → blip bi tre khac nhau 15 vs 35 FPS | M | M | EMA theo `dt` (`1-exp(-dt/TAU)`) + test voi 2 ty le khung |
| Blip roi bo (key khong bao gio prune) → RAM tang + ve mac | M | M | `prune(now)` moi khung + test `len(store)==0` sau afterglow |
| `track_id=None` (sim/demo) → blip moi key moi khung (nhot nhieu) | H | M | Key `"det:<class>"` bounded (toi da 5 class × 2 side = 10) + test |
| Sau khi refactor, test cu fail vi doi signature | M | M | `blips=None` mac dinh + legacy adapter; chay `test_telemetry_chain.py` ngay sau buoc 4 |
| Xoa cham UAV khi chua duoc confirm (dao nguoc quyet dinh user) | L | M | Mac dinh **giu**; TODO OQ3 rieng, chi xoa sau khi user chot |
| Renderer vuot 200 dong sau khi them badge (phase 04) | **H** | M | **Da thanh hien thuc**: renderer dung **200/200** dong sau khi gop 2 vong blip (tiet duoc ~20 dong nhưng comment giai thich clamp + OQ3 an chỗ đó lại). Phase 04 PHAI tach `draw_minimap`/`draw_alert_bar` sang module rieng truoc khi them badge, khong con duoc dua vao "con cho" |
| Blip dich sai vi tri khi `--geo` OFF (polar fallback) | M | L | Polar fallback = chinh duong cu (`:90-99`) → khong te hon; test ca 2 nguon |

## Security Considerations

Khong input mang moi. `key` la string tu `track_id`/node id — **khong** dung key lam ten
file/lenh (chi trong dict) → khong co injection. Vi tri blip clamp trong map
(`:95-96`) → GPS rac (vi du node gui lat/lon 0,0) khong lam vo vong lap ve.

## Next Steps

- Phase 04: badge FOV + follow guidance (cung file renderer → tuan tu sau phase nay).
- Phase 05: sim de blip dich di chuyen that (target GT) → EMA/afterglow co du lieu that.
