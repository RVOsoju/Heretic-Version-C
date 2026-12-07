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
  **Luu y (07/12): toan bo line number muc nay la cua trang thai TRUOC khi phase 03 sua.
  Khoi "cham UAV `:113-119`" da bi xoa hoan toan theo quyet dinh M-5 — doc lai file truoc
  khi dung lam vi tri can sua.**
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

**Da chot het 07/12 (xem "Quyet dinh cua user 07/12" duoi day):** I-1 (dong ho ao + doi 16 PNG),
M-2 + M-2b (schema 6c + default weight), M-10 (xoa, khong sua gi ca).
**Giữ theo ly do:** `BLUE_DIM` + nhanh friendly-fading (M-4) la 1 ternary, renderer la ham
ve thuan tuy net input ma caller gui; bo no = layering chinh sach caller vao renderer, va
phase 05 (UAV patrol sim) co the can don vi friendly di qua store. **Da them 2 check
pixel (07/12)** → nhanh nay duoc cover, khong con "chay chet".

## Quyet dinh cua user 07/12 — đã chốt cả 7 mục

User trả lời cả 7 mục trong một lần. Ghi lại để không hỏi lại.

| # | Mục | Quyết định | Đã làm |
|---|-----|-----------|--------|
| 1 | Clamp bán kính blip | **GIỮ** (theo khuyến nghị) | Không sửa gì. Success Criteria đường dịch **đạt** (0/1020 tổ hợp byte-identical), không phải waive. Regression đồng minh đường chéo 110–154 m được **chấp nhận có chủ đích** |
| 2 | I-1 — blip PNG sim lệch 12–30 m | **Phương án (a)** — clock nhân tạo, đổi cả 16 PNG | `SIM_FRAME_DT_S = 1.0`, `SIM_T0_S = 0.0` trong `heretic_phase4_hud.py`; wall clock chỉ còn đo `--sim-seconds` |
| 3+4 | M-2 (box "DICH" cho class không alert) + M-2b (default weight) | **Schema 6c** cho cả hai | Renderer nhận `dangerous_targets` từ caller (không import `tactical_slm` — sẽ kéo `requests` vào đường render); class không alert → box xám `CIVILIAN`, nhãn "DAN THUONG". `--model` default → `weights/yolo26s-military-6c-1280.pt` |
| 5 | M-5 — chấm UAV | **BỎ** (đảo quyết định OQ3 "giữ" ngày 02/12) | Xóa 9 dòng vẽ chấm + nhãn trong `draw_minimap`, xóa hằng `GREEN`; `minimap_units_from_feed` trả list trần (bỏ `uav_frac`) và pop node `uav`; PDR §S4 giờ khớp code |
| 6 | M-10 — chấm UAV sai tỷ lệ +13.6% | **XÓA luôn, không hoãn sang P04** (user chốt lần 2, 07/12) | Không sửa gì. M-5 đã xóa chính cái chấm có lỗi, và cơ chế gây lỗi cũng đã mất về mặt cấu trúc — xem §"M-10: đã xác nhận xóa" bên dưới. **Không ghi việc gì vào phase 04** |
| 7 | Line ref stale ở phase 04 | Cập nhật trước khi làm P04 | **Chưa làm** — để P04 |

### Bằng chứng sau khi sửa (đo 07/12, không ước lượng)

**I-1 — EMA.** Chạy `BlipStore` trực tiếp trên đúng 16 khoảng cách của sim:

| clock | lệch max |
|---|---|
| thật, 0.1 s/khung (lỗi cũ) | **30.29 m** |
| ảo, 1.0 s/khung (mới) | **0.89 m** |

Lý thuyết `(1−a)·Δmax = 0.0821 × 10 = 0.82 m` — đo được 0.89 m, nhất quán.

**I-1 — vị trí blip.** Centroid pixel đỏ trong khung minimap, d ≥ 25 m (vùng không bị
marker SOLDIER bán kính 10 px che): **khớp tuyệt đối** `ey = int(cy − ema·0.88)` tại cả
9 giá trị (28, 32, 36, 45, 54, 62, 71, 80, 89). Ở d ≤ 15 m centroid bị kéo ra ~2 px vì
marker che nửa blip gần tâm — artifact của phép đo, không phải lỗi EMA.

**I-1 — tái lập được.** Clock ảo khiến 16 PNG **byte-identical** qua 3 lần chạy (`diff -rq`).
Trước đó mỗi lần `--sim` làm bẩn 16 file đang track vì phase nhấp nháy phụ thuộc wall clock.

**I-1 — pha nhấp nháy.** `blink_on = int(now*2) % 2`; bước đúng 1.0 s → `2i` luôn chẵn
→ phase bị alias thành **hằng số** trên mọi khung, và `SIM_T0_S = 0.0` đặt hằng số đó ở
**BẬT**. Xác nhận: 15/15 PNG `_alert` có chữ vàng trên banner. (Base 0.5 sẽ cho 16 PNG
với thanh cảnh báo **rỗng màu xám** — banner mất chữ.)

**M-2.** `test_radar_blips.py` thêm 4 check: person kèm `dangerous_targets` → **0 pixel
đỏ** và **1352 pixel** `CIVILIAN`; không truyền → **1537 pixel đỏ** (đường cũ không đổi);
`enemy_blips` vẫn trả `[]` cho person.

**M-2b.** COCO-80 (`yolo26n.pt`, default cũ) **có** `bus`/`boat` nhưng **không có**
`soldier`/`military_vehicle` → lệnh mặc định cũ vẽ box "DICH" cho bus/boat mà không alert,
đồng thời hai class alert quan trọng nhất không bao giờ fire. Default 6c-1280 đóng cả hai.

### Hai phát hiện mới, không nằm trong 7 mục — đã chốt 07/12

**a) M-10: ĐÃ XÁC NHẬN XÓA.** User hỏi đầy đủ nội dung M-10 + ảnh hưởng của `--uav-node` trước
khi quyết, rồi chốt "xóa như đề xuất". Không sửa code, không test mới, không đổi khung nào,
**không ghi việc gì vào phase 04**.

Lỗi gốc là **hai quy ước tỷ lệ khác nhau cho cùng một ý "100 m = mép map"**:

| Đường | Công thức | UAV ở 100 m vẽ ra |
|---|---|---|
| Blip địch/đồng minh — **đúng** | `px_per_m = (s/2 − 12)/WARN_RANGE_M = (100−12)/100 = 0.88` tại `draw_minimap`; vòng 100 m vẽ ở `int(100 × 0.88) = 88` px | 88 px, tự nhất quán |
| Chấm UAV — **sai** | `minimap_units_from_feed` tính `fx = 0.5 + clamp(uav/WARN_RANGE_M, −1, 1) × 0.5` → 100 m cho `fx = 1.0`; renderer rồi nhân `dx = (fx − 0.5) × s` = `0.5 × 200` | **100 px** = 113.6 m |

100/88 = 1.1364 → **+13.6%**. Chấm UAV nằm ngoài vòng 100 m đúng 12 px ≈ 13.6 m; 50 m thành
56.8 m. Lỗi chỉ tồn tại trên đường chấm UAV vì đường blip chưa từng nhân với `s`.

**Sao xóa được thay vì sửa 1 dòng:** M-5 xóa 9 dòng vẽ chấm; tham số `uav_frac` biến mất khỏi
cả `draw_minimap` lẫn `render_hud`; `minimap_units_from_feed` trả **mét** `(dx, dy, 'friendly')`
thay vì phân số. Codebase chỉ còn **một** điểm quy đổi px/m duy nhất (`draw_minimap`, dòng
`px_per_m = (s / 2 - 12) / WARN_RANGE_M`), nên cơ chế "hai quy ước xung đột" không thể tái diễn.
Sửa 1 dòng sẽ đổi toạ độ mọi khung hình — chi phí đó trả cho một code path đã chết.

**b) `--uav-node` không khớp với `"uav"` hardcode (có từ trước) → SỬA Ở PHASE 05.** User chốt
07/12: không sửa trong phase 03, đưa vào `phase-05-uav-patrol-sim-and-follow.md`.
`minimap_units_from_feed` pop `rel.pop("uav", None)` — hardcode — trong khi `build_uav_pose`
dùng `args.uav_node`. Chạy `--uav-node X` với X ≠ `"uav"` thì node X **không** bị pop → sau M-5
nó hiện thành một **blip đồng minh xanh** trên radar.

Đã verify bằng `FakeFeed` (UAV ở +30 m Đông / +20 m Bắc, `ally-1` ở −5 m Đông):

| `--uav-node` | Blip nhận được | Kết quả |
|---|---|---|
| `uav` | `[(-5.0, 0.0, 'friendly')]` | đúng — UAV bị loại |
| `mini2` | `[(30.0, 20.0, 'friendly'), (-5.0, 0.0, ...)]` | **sai** — UAV thành blip xanh |
| `operator` | giống `mini2` | **sai** như trên |

**Latent, không phải bug đang cháy:** ba nguồn đã thống nhất `"uav"` — default `--uav-node`
(`heretic_phase4_hud.py`), `docs/network-setup.md:407` (option T1 chạy `--id uav`), và chính sơ
đồ UDP trong phase 05. Không tài liệu nào ghi `--uav-node X` với X ≠ `"uav"`.

**Không ảnh hưởng an toàn:** blip chỉ nằm trên minimap; `evaluate_alert` lọc `side == "enemy"` từ
`tactical`, và UAV không bao giờ vào `tactical`.

**M-5 làm tình huống này TỐT HƠN, không tệ hơn** (tự sửa lại nhận định hôm nay): trước đây
`--uav-node mini2` sinh **2** artifact sai — chấm xanh lá ở vị trí fallback **bịa** `(0.15, 0.18)`
*vì* key `"uav"` không tồn tại, **cộng** blip mini2; sau M-5 chỉ còn **1** — blip ở vị trí
**thật**, chỉ bị gắn nhãn "friendly" sai.

### Kiểm tra sau khi sửa (07/12)

| Test | PASS | FAIL |
|---|---|---|
| `test_radar_blips.py` | 46 | 0 |
| `test_geolocation.py` | 33 | 0 |
| `test_telemetry_chain.py` | 22 | 0 |
| `test_link_loss.py` | 7 | 0 |
| `test_tracking.py` | 7 | 0 |
| `test_360p_precision.py` | P 0.74 ≥ 0.70, R 0.79 ≥ 0.75 | exit 0 |

**115 PASS / 0 FAIL.** `test_360p_precision.py` trước đây **không có assert nào** — chỉ
fail khi crash, không cho tín hiệu regression. Đã thêm cổng P ≥ 0.70 / R ≥ 0.75 +
`sys.exit(1)`, và kiểm chứng cổng **thật sự fail** bằng cách hạ `P_MIN` lên 0.99 → exit 1,
in `[FAIL]`, rồi khôi phục file. Baseline P 0.74 / R 0.79 giữ nguyên sau khi đổi default.

Dung lượng file: `tactical_hud_renderer.py` trở về đúng **200** dòng (bằng HEAD) sau khi
rút 2 khối chú thích thêm cho M-2 — không phải 203.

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
