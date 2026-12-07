# Review phase 03 — Radar blips (EMA + afterglow)

**Ngay:** 07/12 · **Reviewer:** code-reviewer · **Pham vi:** working tree chua commit (so voi HEAD `cdde37e4`)
**Rang buoc:** chi doc + bao cao. Khong sua file, khong commit, khong chay test suite (tester agent dang chay song song).
Chi chay 2 snippet probe doc lap trong `/tmp` (arithmetic EMA + import/render smoke), khong ghi file nao trong repo.

**Status:** DONE_WITH_CONCERNS · **Diem:** 8.5/10
**Critical: 0 · Important: 1 (artifact PNG, khong phai loi code) · Minor: 10 (9 trong diff + 1 co tu truoc)**
**Ket luan ngan:** khong co loi Critical/Important nao o muc code. Legacy path tuong thich lui day du.
Quyet dinh clamp ban kinh: dong y (da so hoa lai). Finding lon nhat = PNG sim hien blip lech 12-30m
so voi ten file.

## File review

| File | Trang thai | LOC |
|---|---|---|
| `tactical_radar_blips.py` | moi | 152 (muc tieu <=150, vuot 2) |
| `tactical_hud_renderer.py` | sua | 198 (OK) |
| `heretic_phase4_hud.py` | sua | 299 (HEAD 292 — vuot 200 tu truoc) |
| `test_radar_blips.py` | moi | 255 (>200, nhieu nhat repo) |
| `sim_hud_*m_*.png` | 13 sua + 15 xoa | — |

Doc them de doi chieu hop dong: `tactical_targets.py`, `tactical_slm.py`, `tactical_telemetry_feed.py`,
`tactical_geolocation.py`, `docs/project-overview-pdr.md`, plan phase-03 + plan.md.

## Tong quan

Khong co loi Critical. Khong crash, khong mat data, khong loi security, khong breaking change voi
caller trong repo. EMA theo thoi gian (khong theo so khung) la lua chon dung va duoc test doi chieu
voi nghiem dong. Legacy path con song, gate pixel viet doc lap (khong goi lai code moi) — lam phap
tot. Clamp ban kinh: **to dong y**, da so hoa lai (duoi day).

Finding lon nhat khong nam o code ma o **artifact**: 15 PNG `sim_hud_*m_alert.png` duoc sinh lai
trong thay doi nay hien thong so blip khong bang khoang cach trong ten file.

## Findings (uu tien giam dan)

### IMPORTANT-1 — PNG sim: blip lech 12-30m so voi distance trong ten file (artifact, khong phai loi code)

- **No:** `heretic_phase4_hud.py:185-207` (vong `--sim`) + 15 `sim_hud_*m_alert.png` (modified) +
  `plans/.../phase-03-...md` muc Success Criteria.
- **Vấn đề:** sim di 95m -> 1m trong 16 khung, moi khung `time.sleep(0.1)` => van doc ~100 m/s.
  EMA tre bang `v * tau`. Do bang chinh `BlipStore` (probe doc lap, khong chay test suite):

  | true (m) | blip (m) | lech (m) |
  |---|---|---|
  | 95 | 95.00 | 0.00 (snap khung dau) |
  | 55 | 76.85 | 21.85 |
  | 15 | 45.29 | **30.29 (peak)** |
  | 8 | 30.79 | 22.79 |
  | 1 | 13.47 | 12.47 |

  => `sim_hud_1m_alert.png` ve blip o ban kinh 13.5m, `sim_hud_15m_alert.png` o 45.3m, trong khi
  banner canh bao ghi "1m"/"15m". PNG nay duoc commit + duoc plan va `docs/journals/` dung lam
  bang chung acceptance headless.
- **Khong phai loi o duong live:** 5 m/s -> tre 2.0m; 0.88 px/m => 1.8px, khong nhin thay. Chi sim
  moi hieu luc vi no di cham hon 20 lan toc do that.
- **Muc do:** Important (chat luong bang chung, khong phai correctness).
- **Fix (2 lua chon, lead/user quyet):**
  - (a) sim dung clock nhan tao: `now = sim_t0 + i * 1.0` trong vong `for distance in [...]`
    (a = 1-exp(-1/0.4) = 0.92 moi khung -> blip sat true distance sau 2 khung). Tac dung phu:
    `blink_on` doi mau lien khung thay vi moi 5 khung (von da non-deterministic theo dong ho that).
  - (b) giu nguyen + in 1 dong `[SIM] blip tre v*tau ~30m (clock sim 100 m/s, khong phai toc do that)`
    + ghi vao plan de nguoi sau khong hoi lai.

### MINOR-2 — Radar loc theo `DANGEROUS_TARGETS` nhung vong bbox khong loc -> video noi "DICH", radar im lang

- **No:** `tactical_radar_blips.py:117` (`t.get("target") not in dangerous_targets`) vs
  `tactical_hud_renderer.py:181-187` (vong bbox khong loc).
- **kich ban:** `--video assets/bus-360p.mp4 --model weights/yolo26s-military-8c-k2.pt` (dung weight
  ma `heretic_phase4_hud.py:85` + CLAUDE.md con khuyen nghi) -> `bus` bi loai khoi radar (khong nam
  trong `DANGEROUS_TARGETS = {soldier, car, motorcycle, truck, military_vehicle}`, `tactical_slm.py:37`)
  nen khong co blip, nhung van co box do + nhan "DICH" tren video. Tuong tu voi `person` va moi
  class COCO khi chay default `--model yolo26n.pt`.
- **Nhe di:** voi weight 6c (`weights/yolo26s-military-6c*.pt`) thi khong mat gi — schema chot
  2026-12-01 (PDR:53) la `person + 5`, nen `DANGEROUS_TARGETS` dung 100%. Day la he qua cua viec
  loc radar theo allowlist canh bao, chi hien khi dung weight 8c/COCO da deprecated.
- **Ghi chú tai lieu (bao lead):** CLAUDE.md van ghi "8-class schema ... The other 7 classes alert"
  va vi du lenh dung `yolo26s-military-8c-k2.pt` — stale so voi PDR:53 (6 class, bo `bus`+`boat`)
  va so voi `DANGEROUS_TARGETS`. CLAUDE.md la thu agent doc dau tien -> nen sua (docs-manager).
- **Muc do:** Minor. **Fix:** hoac chap nhan + ghi 1 dong o call site ("radar = class biet canh bao"),
  hoac loc `person` thay vi allowlist 5 class (giu day coverage radar cu). Doi allowlist canh bao
  (`DANGEROUS_TARGETS`) la thay doi hanh vi canh bao -> ngoai pham vi phase 03, can user chot.

### MINOR-3 — `render_hud` nhan friendly blip qua 2 kenh, mot kenh bi bo qua im lang

- **No:** `tactical_hud_renderer.py:189-191` (`if blips is None: blips = blips_from_legacy(...)` —
  khi `blips` khac None thi `gps_units` bi bo qua hoan toan) + `heretic_phase4_hud.py:200-202` va
  `:278-281` (ca hai deu truyen `gps_units` LAN VA `blips=` da chua san `gps_units` ben trong).
- **kich ban:** khong gay loi ngay. Rui ro: lan sau nguoi ta sua `frame_blips` (bo phan appends
  friendly) ma quen `render_hud` van van `gps_units` -> mat sach blip xanh tren minimap, khong crash,
  khong test nao bat (test chi check `out.shape`).
- **Muc do:** Minor (thiet ke / rui ro tuong lai).
- **Fix 1 dong:** bo `gps_units` khoi 2 call site moi (`render_hud(frame, tactical, alert, now,
  uav_frac, blips=blips)`) — param van con cho duong legacy; hoac them 1 dau dong vao docstring:
  "`gps_units` bi bo qua khi `blips` khac None".

### MINOR-4 — `BLUE_DIM` + nhanh friendly-fading khong toi duoc tu duong ship nao

- **No:** `tactical_hud_renderer.py:30` (`BLUE_DIM`) va `:107-112`.
- **Chung minh khong toi được:** `enemy_blips` (`tactical_radar_blips.py:122`) hardcode `"enemy"`;
  `frame_blips:153` gan `STATE_LIVE` cho toan bo `gps_units`; `blips_from_legacy:135-136` cung gan
  `STATE_LIVE` het. => `state == STATE_FADING` suy ra `side == "enemy"`. Chi toi được neu tay xây
  tuple `(friendly, fading)` — khong co noi nao lam (test_radar_blips.py:187 chi test enemy-fading).
- **Muc do:** Minor (YAGNI). **Fix:** xoa `BLUE_DIM` + rut nhanh con `color = RED if ... else BLUE`,
  hoac giu vi doi xung + them 1 check pixel cho friendly-fading (hien nhanh nay untested).

### MINOR-5 — Plan tick `[x]` cho mot comment khong ton tai (`tactical_hud_renderer.py:117`)

- **No:** plan phase-03 Todo: "`[x]` OQ3 (bo cham UAV) — GIU theo quyet dinh user; comment giai
  thich tai `tactical_hud_renderer.py:117`. Khong tu xoa."
- **Thuc te:** khoi `:117-123` khong xuat hien trong `git diff -U0`; comment duy nhat la
  `# UAV (xanh la): vi tri tu feed hoac mo phong` (co tu truoc, khong noi vi sao GIU).
- **Tai sao important hon mot comment:** PDR:4 va PDR:52 (cap nhat 02/12) ghi **"bo cham UAV (DJI
  Fly da hien"**. Nghia la tai lieu.chinh dang va quyet dinh user dang mang nhau. Comment nay chinh
  la thu chan mot lot YAGNI sau nay xoá no (va khi do `uav_frac` thanh tham so chet -> phai sua 3
  loi goi test). **Khong de xuat xoa cham UAV** — chi de y plan/ma khong khop.
- **Muc do:** Minor (do chinh xac plan + thieu mot comment co that su can).

### MINOR-6 — So lieu trong comment module khong khop artifact nao trong repo

- **No:** `tactical_radar_blips.py:19-20`: "do 4000 diem den 148m, sai so 0.0000m".
- **Thuc te:** `test_radar_blips.py:169-175` = **500** diem, **0.5-300m**; plan ghi sai so
  **5.68e-14 m**. Khong no nao trong repo sinh ra "4000 diem" hay "148m".
- **Muc do:** Minor. **Fix:** doi comment theo test shipped ("500 diem 0.5-300m, <1e-13 m") hoac
  bo so lieu.

### MINOR-7 — Gap test (khong phai loi code)

`test_radar_blips.py`:
1. Gate pixel cho duong legacy chi chay qua `draw_minimap` truc tiep (`:203-216`); qua
   `render_hud(blips=None)` chi check `out.shape` (`:243`). Mot loi trong `blips_from_legacy`
   (vi du dao dx/dy khi co `angle_deg`) chi bi bat mot nua (`:231-237` chi test nhanh thieu
   `angle_deg` + `gps_units`).
2. Khong check class ngoai `DANGEROUS_TARGETS` (bus/boat) -> khong blip (lien quan MINOR-2).
3. Khong check dich >100m. **Da tu verify nen rui ro thap:** old `min(140,100)=100.0` == new
   clamp ban kinh `100.0` -> identical.
4. Friendly-fading khong cover (lien quan MINOR-4).

### MINOR-8 — LOC file

blips 152 (vuot muc tieu 150 cua plan 2 dong) · test 255 (vuot nguat 200) ·
`heretic_phase4_hud.py` 299 (HEAD 292, +7 — vuot 200 tu truoc, diff nay khong gay ra) ·
renderer 198 OK. Plan da tu ghi nhan + ly do khong cat. Bao cao theo dung yeu cau, khong yeu cau cat.

### MINOR-9 — Nano / convention

- `tactical_hud_renderer.py:175`: dong docstring bi diff chạm van con "mũi tên N" co dau, trong khi
  toan bo comment moi khong dau ( dung convention repo).
- `BEARING_ANGLE` (`tactical_radar_blips.py:34`) trung gia tri voi `BEARING_COMPASS`
  (`tactical_telemetry_feed.py:33`) — 2 ban sao cua cung mot bang 4 phuong vi. Khong ton/khong giam
  (truoc do moi module mot ban). Gop lai duoc nua thi phai import feed (keo `socket`/`threading`)
  vao module dang co tinh "pure chi so hoc" -> hien trang nay chap duoc.
- Artifact git: 15 `sim_hud_*_quiet.png` (tracked) bi xoa + 13 file sua. Commit message nen neu ly
  do (Bai hoc #3 trong plan: mot vong 95->1 chi 1 quiet o 90m; gater bao hoa theo so vong nen vong
  2 = ALL QUIET).
- **Ngoai pham vi diff, chi nhac 1 lan:** `tactical_telemetry_feed.py:104` duyet
  `self._latest.items()` trong khi thread `_listen` (`:53`) ghi cung dict -> co the noi
  `RuntimeError: dictionary changed size during iteration` khi mot node id moi xuat hien dung luc
  doi tuong. Xac suat rat thap (2-3 node, GIL), khong thuoc diff nay, khong xu ly o day.

### MINOR-10 — **CO TU TRUOC, ngoai pham vi diff**: cham UAV sai ty le khoang cach +13.6%

- **No:** `tactical_targets.py:133-134` (m -> fraction) + `tactical_hud_renderer.py:118`
  (`fraction -> pixel` nhan `* s` = 200px, trong khi 100m = 88px theo `px_per_m = (s/2-12)/WARN_RANGE_M`).
- **kich ban (so hoa bang probe):** UAV that 25m -> ve 28.4m · 50m -> ve 56.8m · 100m -> ve 113.6m
  (nam **ngoai** vong 100m, ma `minimap_units_from_feed` docstring ghi "canh = 100m"). Sai so he so
  1.136 = `(s/2) / (100m * px_per_m)`.
- **Tai sao to noi len dù khong thuoc diff:** (1) no lien quan truc tiep den quyet dinh clamp ban
  kinh (muc 3 cua pham vi) — sau thay doi nay minimap co 3 quy uoc range khac nhau tren cung mot
  ban do; (2) no la loi **hien thi sai khoang cach** tren mot HUD dan so — nguoi lau doc "UAV nam
  tren vong 50m" nhung no o 56.8m; (3) fix re.
- **Fix 1 dong (neu lead muon):** `tactical_hud_renderer.py:118` doi `* s` thanh `* (s - 24)`
  (= 2 * (s/2 - 12) = 176px = 2 * 100m * px_per_m). Tac dung: vi tri UAV mac dinh `(0.15, 0.18)`
  va `UAV_FAR` trong test doi (chi cosmetic). **KHONG sua trong diff nay** — khac file, khac module,
  khong phai muc tieu phase 03; de lai mot finding rieng hoac gop vao phase 04/06.
- **Muc do:** Minor (pre-existing, doc lap vs blip).

## Da verify PASS (khong tim thay loi)

- **EMA `dt <= 0`** (clock lui / 2 frame cung timestamp): `update` (`:54-60`) giu nguyen vi tri,
  khong EMA nguoc. Probe: sau `update(ts=50)` roi `update(ts=10)` -> `items` tra vi tri cu
  `(1.0, 1.0)`, `prune(10.0)` khong xoá key nay, khong crash, khong leak.
- **Snap lan dau** (`:50-52`): blip xuat hien dung cho, khong truot tu tam map.
- **Doc lap FPS:** `a = 1 - exp(-dt/tau)`; test doi chieu 15 vs 35 FPS voi nghiem dong
  `30*(1-exp(-2/0.4))` = 29.797862, so du sau 5 tau = 0.202m (< 1m).
- **RAM bounded:** `frame_blips:152` goi `prune(now)` moi khung; khong track_id -> key `det:<class>`
  (bounded theo so class) thay vi key moi theo khung.
- **Khong chia 0:** clamp ban kinh co guard `r > WARN_RANGE_M` (`:98`); `EMA_TAU_S` la hang khac 0.
- **`person` khong len radar** (`:117`) + `side=friendly` khong vao danh sach blip dich.
- **Khong trait bay ra ngoai `try`:** `frame_blips` khong co duong raise voi du lieu ma
  `build_tactical_data` / sim sinh ra (`distance_m` float, `angle_deg` float, `target` str).
  NaN -> `ValueError` tai `int()` trong renderer, nhung duong CU cũng vay (`min(nan,100)=nan`)
  => khong phai regression.
- **Tuong thich lui `render_hud`:** `blips` them cuoi signature (thu 9) -> 3 call site positional
  `test_telemetry_chain.py:87,131,134` (<= 6 arg) khong anh huong. Data cua test (`test_telemetry_chain.py:80`:
  `person`, 5.0m, `bearing: "Tây"` co dau, khong `angle_deg`) -> `_angle_of` fallback
  `BEARING_ANGLE["Tây"]` = 180 (key trung khop ca hai chuoi) => giong het duong cu; 5m <= 100m nen
  khong khac clamp; thu tu z-order (dich roi den dong doi) giu nguyen.
- **`draw_minimap` doi thu tu tham so** (`uav_frac` tu vi tri 2 -> 4): day la breaking change,
  nhung grep toan repo (`.py` + `.md`) khong con call site nao ngoai `render_hud:191` va
  `test_radar_blips.py`. Goi cu theo positional -> **TypeError to** (da verify: "takes from 2 to 4
  positional arguments but 5 were given"), khong im lang sai.
- **Khong circular import:** renderer -> blips (chi `math`); targets -> renderer (`WARN_RANGE_M`).
  `tactical_radar_blips` khong import `tactical_slm` nen khong keu `requests` vao duong render
  (dung nhu comment `:105-106`). `heretic_phase4_hud.py` da import `tactical_slm` tu truoc
  (`call_ollama`) nen them `DANGEROUS_TARGETS` khong tao dependency moi.
- **`polar_to_enu` la nghịch đảo CHINH XÁC** (khong xap xi) cua `range_bearing` +
  `angle_from_compass` (`tactical_geolocation.py:72-96`): `dx = d*cos(90-c) = d*sin(c)` = thanh
  phan Dong, `dy = d*sin(90-c) = d*cos(c)` = thanh phan Bac. Doc lap voi dau `(%)360` va voi goc
  am (`calculate_tactical_telemetry` tra (-180,180]). => cut `enu_from_latlon` (YAGNI) la dung.
- **Cut `friendly_blips` (DRY) la dung:** `minimap_units_from_feed` (`tactical_targets.py:123-139`)
  da `rel.pop("uav")` + tra `(dx, dy)` Cartesian san; viet them ham doc feed lan nua = 2 noi loc
  `"uav"` lech nhau.
- **Friendly di thang qua store (khong EMA) la hop ly:** feed 1Hz -> `a = 1-exp(-1/0.4) = 0.918`
  (gan nhu khong mem) + `relative_positions` da loc stale bang `STALE_AFTER_S=5s` > `AFTERGLOW_S=2.5s`.
- **`frame_blips` KHONG phai lop trung gian thua:** 2 call site trung nhau hoan toan
  (`heretic_phase4_hud.py:200` va `:278`), no giu invariant "prune roi moi items" + chinh sach
  cho friendly di thang. Optional (khong bat buoc): thanh method `store.frame(...)` de invariant
  nam trong class — neu mai sau ai goi `items()` ma quen `prune()` thi RAM phinh.

## Ve quyet dinh clamp ban kinh (muc 3 trong pham vi) — **DONG Y**

Da so hoa lai doc lap (khong tin so lieu trong plan):

| | old | new |
|---|---|---|
| dich 140m (vong polar cu da clamp khoang cach) | r = 100.0 | r = 100.0 -> **identical** |
| dong doi 140m Bac, North-up | pixel `(1168, 16)` = top edge, 96px tu tam = **109m** (true 140m -> sai 31m; va khong trung vong 100m=88px vong nao) | `(1168, 24)` = 88px = **dung vong 100m** (true 140m -> sai 40m, nhung tuong thich voi vong no duong) |
| dong doi 140m chech (NE) | khong bi clamp pixel -> 123px = **dung 140m** nhung **nam ngoai vong 100m**, o vung goc khong duoc nhan | clamp ve vong 100m |

Nhan xet:
1. **Old asymmetry la that va no la loi:** cung mot khoang cach 140m, don vi huong truc (Bac/Nam/
   Dong/Tay) bi day ra edge voi ban kinh **sai** (109m), don vi chech giu **dung** ban kinh (140m)
   nhung ve o vung goc khong co nhan. Hai don vi cung range, khac huong -> hai hanh vi khac nhau
   tren cung mot ban do. Day chinh la thu ma viec gop 2 vong blip muon xoa. **Giu nguyen asymmetry
   = giu nguyen hanh vi phu thuoc huong.**
2. Clamp ban kinh khop voi y doc san cua renderer (`WARN_RANGE_M`: "100m = ra canh map") va voi
   ring 25/50/100 da ve — blip >= 100m luon nam dung tren vong 100m, bat ke huong.
3. **Rui ro chap nhan (can noi ro, plan chua ghi):** clamp ban kinh **mat khoang cach hon 100m** —
   101m va 500m giong het nhau. Old vong Cartesian con giu duoc true-range cho don vi chech (dong
   doi). Toi xem la chap duoc: >100m la ngoai vach canh bao, con con so khoang cach do banner canh
   bao cap (raw `distance_m`, khong qua EMA, khong bi clamp) nen thong tin khong mat khoi HUD, chi
   mat khoi ban do. Neu user muon giu magnitude thi cach tot nhat la them mot hieu ung "vuot tam"
   (vi du mot muc nho vuot ra ngoai vong theo dung huong) — do la them tinh nang, YAGNI o buoc nay.
4. **Luu y ve "tien le" trong repo (toi da xu ly ky, ket qua nguoc so voi y tuong ban dau):**
   cham UAV **khong** dung clamp ban kinh. `minimap_units_from_feed` (`tactical_targets.py:133-134`)
   clamp `uav_m/WARN_RANGE_M` ve +/-1.0 roi `draw_minimap:118` nhan `* s` (200px) thay vi `* (s-24)`
   (176px) => cham UAV bi sai ty le **+13.6%**: UAV that 50m duoc ve o 56.8m, 100m duoc ve o
   113.6m (nam **ngoai** vong 100m). Day la loi **co tu truoc**, khong phai do diff nay (xem
   MINOR-10). Nghia la sau thay doi nay minimap co **3 quy uoc range khac nhau** tren cung mot map
   (blip: 0.88 px/m clamp vong 88px · UAV: 2.0 px/m clamp box 100px). Diff nay lam blip **dung**
   hon, khong lam UAV sai hon — nen khong phai ly do de tu choi clamp ban kinh.
5. **Khong tim thay loi khac** o cho chon nay; cach tot hon theo toi chi la (c) them mot hieu ung
   "vuot tam" (vi du ve them mot muc nho huong ra ngoai vong) neu user muon phan biet 101m vs 500m —
   do la them tinh nang, YAGNI o buoc nay.

## De xuat toi uu hoa (khong chan)

- MINOR-3 (1 dong) va MINOR-6 (1 dong) nen luon — re va het rui tu.
- MINOR-5 them comment that tai `:117` (1 dong) — bao ve quyet dinh user khoi YAGNI cut.
- MINOR-4: neu giu thi them check; neu xoa thi 3 dong nhe hon.
- Phase-04 plan (`plans/261015-.../phase-04-...md:101,110`) van tham chieu `draw_minimap (:55)` +
  signature cu + `render_hud (:129)` -> can cap nhat line number/truoc khi lam phase 04 (khong
  thuoc diff nay).

## Trang thai plan (khong tu sua — de lai cho lead/planner)

- Todo List phase-03: 20/22 `[x]`, 3 `[~]` (cut `enu_from_latlon`, cut `friendly_blips` + them
  `frame_blips`, legacy gate khong con "0 pixel", `wc -l`). Khop voi thuc te code, **truoc MINOR-5**
  (dong OQ3 comment tai `:117` duoc tick `[x]` nhung chua co comment).
- Success Criteria: 4/5 `[x]`, 1 `[ ]` (afterglow quan sat trong sim — vo ly, sim khong co trang
  thai mat box; da ghi de lai phase 06). Hop ly.
- `test_tracking.py` + `test_360p_precision.py` chua chay (can weight + clip K2) — plan da ghi.
  Day la viec cua tester agent, khong thuoc review nay.
- Muc "Bai hoc da tra loi" (4 y) doc ky: #2 (blink theo dong ho that -> gate byte-PNG vo nghia) va
  #3 (gater sat hoa theo so vong -> `--sim-seconds` ra ALL QUIET, khong phai regression) giai thich
  dung cho viec 15 PNG `_quiet` bi xoa + 13 PNG `_alert` duoc sinh lai. Khong phai tin hieu loi.

## Cau hoi chua giai quyet (unresolved)

1. **IMPORTANT-1:** sua clock sim (`now = sim_t0 + i*1.0`) hay chi ghi chu + plan? (anh huong 15
   PNG da commit — can lead/user chot, khong tu quyet).
2. **MINOR-2:** radar loc theo allowlist canh bao (`DANGEROUS_TARGETS`) hay chi loai `person`?
   Kèm: co dung yen de docs-manager sua CLAUDE.md (van ghi 8-class / "7 class alert" + vi du lenh
   dung weight 8c) cho khop PDR:53 (6 class) khong?
3. **MINOR-2:** `--model` default van `yolo26n.pt` (COCO-80) va help text `:85` con goi y
   `yolo26s-military-8c-k2.pt` — co doi sang 6c khong (ngoai pham vi diff)?
4. **MINOR-5:** cham UAV — PDR:4/52 ghi "bo", quyet dinh user (OQ3) ghi "giu". Mâu thuan tai lieu
   chua duoc giai; toi khong de xuat xoa. Ai mot dau dong chot lai (PDR hay OQ3) + them comment
   tai `:117`?
5. Co nen chay `test_tracking.py` + `test_360p_precision.py` (chua chay theo plan) truoc khi commit
   phase 03 khong, hay de phase 06?
6. **MINOR-10** (pre-existing): co sua ty le cham UAV (+13.6%) ngay trong diff nay khong, hay tach
   thanh finding rieng / gop phase 04-06? Toi khong tu sua (khac file, khac module, khong thuoc
   phase 03).

## Xung dot / y kien khac biet

Khong. Toi dong y voi toan bo 3 quyet dinh da chu dich (cut `enu_from_latlon`, cut `friendly_blips`,
clamp ban kinh) va voi quyet dinh GIU cham UAV (OQ3). Finding duy nhat o muc Important la ve
artifact PNG, khong phai ve thiet ke blip.