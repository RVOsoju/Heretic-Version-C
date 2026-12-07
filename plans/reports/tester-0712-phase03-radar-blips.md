# Tester report — Phase 03 (radar blips EMA + afterglow)

**Status:** DONE_WITH_CONCERNS

| | |
|---|---|
| Ngày | 2026-12-07, đo lúc 08:58–09:05 |
| Repo | `/home/htsc/dev/sondnc/Heretic Version C` |
| HEAD | `cdde37e4` — **không đổi** |
| Phạm vi | `tactical_radar_blips.py` (mới), `test_radar_blips.py` (mới), `tactical_hud_renderer.py` (sửa), `heretic_phase4_hud.py` (sửa) |
| Ràng buộc đã tuân thủ | không sửa code; **không** commit / stash / checkout / worktree; **không** kill process nào; chỉ dùng `.venv/bin/python`; script phụ nằm ngoài repo ở `/tmp/verify_blips/` |

> **Lưu ý phương pháp — quan trọng.** Trong lúc kiểm định, `tactical_hud_renderer.py` và
> `tactical_radar_blips.py` bị sửa lúc **08:56** (sau lần chạy `--sim` 08:52 của tôi).
> Đối chiếu `git diff`: chỉ là comment/docstring (renderer 198 → 200 dòng), **không đổi ngữ nghĩa**.
> Mọi số liệu trong báo cáo này đều được **đo lại sau 08:58**, tức là trên mã hiện tại trong working tree.

---

## Task 1 — Ma trận test (đo lại toàn bộ, không tin số liệu cũ)

| # | File | PASS | FAIL | exit | Thời gian | Ghi chú |
|---|---|---|---|---|---|---|
| 1 | `test_radar_blips.py` | **33** | 0 | 0 | ~0.5 s | mới, Phase 03 |
| 2 | `test_telemetry_chain.py` | **22** | 0 | 0 | ~1 s | AC3 (1 cảnh báo/ngưỡng), AC4 (flash) |
| 3 | `test_link_loss.py` | **7** | 0 | 0 | <1 s | |
| 4 | `test_geolocation.py` | **33** | 0 | 0 | <1 s | |
| 5 | `test_tracking.py` | **7** | 0 | 0 | 11.5 s | AC1: 150/150 khung có detection, re-ID **0.0%**; AC2: meas 2.32 vs gt 2.29 m/s = **1.2%** lỗi; anchor 15 m→15.2 m, 10 m→10.1 m; fallback box <8px → scale 0.05 |
| 6 | `test_360p_precision.py` | **0 marker** | 0 | 0 | ~20 s | in `precision tb = 0.74, recall tb = 0.79` (30 khung 640×360, `yolo26n`, conf ≥ 0.25) |

**Tổng: 102 PASS / 0 FAIL / 6 file exit 0. Không có regression.**

| Kiểm tra phụ | Kết quả |
|---|---|
| `py_compile` cả 4 file | OK |
| Kích thước file | blips 152, renderer 200, test 255, hud 299 dòng |
| Determinism (3 lần chạy liên tiếp, md5 toàn bộ output) | `test_radar_blips.py` 1 md5 duy nhất; `test_telemetry_chain.py` 1 md5 duy nhất |
| Số dòng so với chuẩn repo (≤200) | blips 152 ✅ · renderer 200 ✅ · **test 255 ❌** (vượt 55) · hud 299 ❌ (có từ trước) |

### Hai phát hiện về chính 2 test cũ (không phải regression, nhưng sai tiền đề)

1. **`test_tracking.py` và `test_360p_precision.py` KHÔNG cần** `weights/yolo26s-military-8c-k2.pt`
   lẫn `assets/k2-soledar-720p-h264.mp4`. Cả hai dùng `YOLO("yolo26n.pt")` ở thư mục gốc repo +
   `bus.jpg` do ultralytics kèm theo. Chạy được tự do, không phụ thuộc weight/không phụ thuộc clip K2.
2. **`test_360p_precision.py` không có `assert` nào** — nó chỉ in số liệu rồi kết thúc.
   Nó **chỉ fail khi crash**, nên về mặt regression nó **không cho tín hiệu gì cả**.
   Ngoài ra nó **ghi đè** `assets/bus-360p.mp4` và `assets/bus-720p-canvas.jpg` (tôi kiểm tra:
   sinh ra byte-identical, và không xuất hiện trong `git status`).

---

## Task 2 — Independently verify 3 claim

| Claim | Kết luận | Số liệu đo được |
|---|---|---|
| (a) EMA không phụ thuộc FPS | **XÁC NHẬN** | 30 m trong 2.0 s: 5/10/15/24/30/35/60/120/144 FPS đều cho **29.797861590027434**, trùng formula liên tục `30*(1-exp(-2/0.4))` đến 9 chữ số. \|store − exact\| lớn nhất = **7.1e-15 m**. Số dư còn lại sau 2.0 s = 0.202 m. 2D đẳng hướng: cả 2 trục đi 27.537450 = `30*(1-exp(-1/0.4))` |
| (b) `BlipStore` bounded | **XÁC NHẬN (tính chất) — nhưng con số "len=3" là artifact** | Xem bảng dưới |
| (c) `gps_units` >100 m | **MỘT PHẦN XÁC NHẬN — 2 con số "true-range" KHÔNG tái hiện được** | Xem §c dưới |

### (b) "500 track liên tiếp + `prune()` mỗi khung → `len(store)` nhỏ"

Con số `len=3` trong test **đúng nhưng là artifact**: testfeed id mới cách nhau đúng 1.0 s, nên
sau 2.5 s afterglow chỉ còn ~3 key sống. **Chặn thực sự = số target đang sống + tốc độ id mới × `AFTERGLOW_S`.**

Đo ở 30 FPS, chạy 30 s:

| Churn (id mới/giây) | `len(store)` đỉnh |
|---|---|
| 0 | 5 |
| 1 | 8 |
| 5 | 18 |
| 20 | 56 |
| 100 | **259** |
| 20 live + 5 id mới/s | 33 |

- Nếu **không** gọi `prune()`: dict phình tới **500** entry dù `items()` vẫn lọc đúng
  → render vẫn an toàn, nhưng **rò rỉ bộ nhớ**. HUD có gọi `prune()` qua `frame_blips` nên không bị.
- Churn dừng → store thoát về **0**. Tính chất bounded là **có thật**.

### (c) Don vi 140 m Bac, North-up

| Đại lượng | Plan nói | **Đo thực tế** | Phán |
|---|---|---|---|
| Pixel cũ → mới | `(1168,16)` → `(1168,24)` | `(1168,16)` → `(1168,24)` (test in ra y như vậy; centroid đo từ PNG: `(1168.04,16.16)` → `(1168.07,24.05)`) | ✅ |
| "8px = 9.1 m trên map" | 8 px = 9.1 m | `8 / 0.88 = 9.09 m`; centroid thực dịch **7.88 px = 8.96 m** | ✅ |
|Pixel y=16 của vòng cũ | "bị đẩy ra top edge" | y=16 nằm **ngoài** vòng 100 m (vòng ở y=24), tức 8 px ra ngoài | ✅ |
| **"sai số true-range cũ ~40 m"** | ~40 m (40% bán kính map) | vòng cũ suy ra **108.91 m** → sai **31.09 m** (31.1% bán kính) | ❌ **không tái hiện** |
| **"sai số true-range mới = 0"** | 0 | vòng mới suy ra **99.95 m** → sai **40.05 m** | ❌ **không tái hiện — bị đổi chỗ** |

**Kết luận §c:** hai con số trong plan **bị hoán đổi/ngược nhau**. Ở 140 m Bac, vòng **mới** lại
có sai số true-range **lớn hơn** vòng cũ (40.0 m so với 31.1 m). "Mới = 0" chỉ đúng nếu định nghĩa
là "nằm đúng trên vòng 100 m", **không phải** "khoảng cách đúng".

### Phát hiện MỚI — dải regression 100 m < d < 141.4 m (plan không đề cập)

Bán kính góc vuông của ô map = `124.5 px = 141.4 m`. Với `100 < d < 141.4` ở **hướng chéo**,
vòng cũ (chỉ clamp pixel) **không bao giờ clamp** → chính xác; vòng mới (clamp bán kính) ép về 100 m
→ **sinh sai số mới**:

| d thật | bearing | sai số cũ | sai số mới | |
|---|---|---|---|---|
| 110 m | 45° | 0.1 m | 9.5 m | REGRESSION |
| 120 m | 45° | 0.3 m | 19.5 m | REGRESSION |
| 130 m | 45° | 0.4 m | 29.5 m | REGRESSION |
| **150 m** | **45°** | **1.1 m** | **49.5 m** | **REGRESSION tệ nhất** |

- **10/70** tổ hợp (d, bearing) lấy mẫu bị regression; d ∈ {110, 120, 130, 140, 141, 150}.
- **Đổi lại (cải tiến plan không tuyên bố):** vòng **cũ** làm **sai bearing tới 25°** với don vi xa
  (200 m@20° → 12.4°; 300 m@20° → 23.5°; 1000 m@20° → 25.0°); vòng **mới** giữ bearing ≤ 0.7° ở mọi nơi.
- **"≤100 m byte-identical" — XÁC NHẬN:** 40/40 khung ngẫu nhiên (15–90 m × 6 heading) render
  byte-identical giữa renderer ở HEAD (2 vòng lặp) và vòng lặp mới (đo lại sau 08:56).

---

## Task 3 — Một lượt `--sim`

`rm -f sim_hud_*.png` rồi `.venv/bin/python heretic_phase4_hud.py --sim` (không `--sim-seconds`), chạy lại lần 2 sau khi code bị sửa 08:56:

| | Kết quả |
|---|---|
| exit / thời gian | 0 / **4.61 s** |
| Số PNG | **16** |
| Cảnh báo / im lặng | **15 alert / 1 quiet** (`[90m] quiet`) — **khớp baseline** |
| Khung 95 m | blip **exact** tại `(1168,28)`, pixel `(0,0,255)` nguyên chất, **79 px đỏ** trong minimap — khớp plan |
| Khung 90 m (quiet) | cũng **79 px đỏ** → radar độc lập với gater (đúng thiết kế) |
| Điểm đối xứng 95 m Nam `(1168,195)` | **không** phải đỏ nguyên chất ✅ |
| Trạng thái 16 khung | toàn bộ `live` — afterglow **không quan sát được trong sim**, đúng như plan đã ghi (để dành phase 06) |

**EMA trong sim (đo từ PNG, không phải từ formula):** 16 khung dùng **chung một key** `det:soldier`
nên blip **trễ** so với khoảng cách thật — đó là tính năng. Grid-search một `dt` duy nhất:

- `dt = 0.130 s`, **RMS 0.40 px, max 0.64 px** trên 13 khung blip không bị che (sim `sleep(0.1)` + render).
- 3 khung cuối (5/3/1 m) lệch 1.12/1.32/1.18 px vì **chấm xanh của lính vẽ đè lên blip**
  (số px đỏ 79 → 64 → 48 → 23) — đúng caveat plan đã cảnh báo.
- 3 khung gần (95/90/85 m) cho pixel **exact** `(0,0,255)`.

> Đã xác nhận lại cảnh báo của bạn: gater giữ state giữa các lượt, nên `--sim --sim-seconds N`
> lượt 2 sẽ ALL QUIET. Mỗi lần gọi `--sim` là một process mới nên không bị.

---

## Task 4 — `git status` của `sim_hud_*.png`

| | Đầu phiên | Sau khi tôi chạy lại |
|---|---|---|
| Tổng entry `sim_hud_*` | 31 | **30** |
| `M` | 15 alert + `sim_hud_90m_quiet.png` = 16 | **15** (14 alert + `sim_hud_90m_quiet.png`) |
| `D` (`*_quiet.png` bị xoá, có trước) | 15 | 15 |

- **Delta duy nhất:** `sim_hud_95m_alert.png` chuyển từ `M` → **sạch** (byte-identical với HEAD).
  Nghĩa là khung này **không tất định** (nhấp nháy `int(now*2)%2` theo wall-clock): bản của người báo
  khác HEAD, bản của tôi trùng HEAD. Không phải lỗi.
- **Không** mất file, **không** có entry untracked mới, `git stash list` **rỗng**, HEAD không đổi.
- Entry không liên quan `sim_hud_*.png` giữ nguyên: `M heretic_phase4_hud.py`, `M tactical_hud_renderer.py`,
  `M` 2 file plan, `M .claude/agent-memory/code-reviewer/MEMORY.md`,
  `?? tactical_radar_blips.py`, `?? test_radar_blips.py`, `?? plans/reports/reviewer-0712-phase03-radar-blips.md`.
- **Rác cần dọn (không phải của tôi, có từ đầu phiên):** 4 file `*.cover` ở thư mục gốc
  (`tactical_hud_renderer.cover`, `tactical_radar_blips.cover`, `tactical_slm.cover`, `test_radar_blips.cover`)
  — artifact của `python -m trace --count`, timestamp 08:55. Tôi **không xoá**; nên thêm vào `.gitignore`.

---

## Coverage (đo bằng `trace.Trace` stdlib — venv không có `coverage`/`pytest`, không cài gì)

Dòng "thực thi được" = mọi `ast.stmt` lineno, trừ docstring.

| Module | Test radar alone | **Union 4 test** | Dòng chưa cover |
|---|---|---|---|
| `tactical_radar_blips.py` | 59/63 = 93.7% | **59/63 = 93.7%** | **150, 151, 152, 153** |
| `tactical_hud_renderer.py` | 112/116 = 96.6% | **116/116 = 100%** | — |

Union = `test_radar_blips` + `test_telemetry_chain` + `test_link_loss` + `test_geolocation`.
(`test_tracking` / `test_360p` không chạy trong phép đo này vì phải nạp YOLO, nhưng chúng không đi qua đường blip.)

### Khoảng trống duy nhất — và nó đúng là chỗ đáng lo nhất

`frame_blips` (dòng **150–153**) là **toàn bộ thân hàm**, **0% coverage từ mọi test**:

```
heretic_phase4_hud.py:27   from tactical_radar_blips import BlipStore, frame_blips
heretic_phase4_hud.py:200  blips = frame_blips(...)   # đường --sim
heretic_phase4_hud.py:278  blips = frame_blips(...)   # đường live
tactical_radar_blips.py:140 def frame_blips(...)      # không test nào gọi
```

`grep` xác nhận: **không test nào import hay gọi `frame_blips`**. Đây là driver per-frame duy nhất
mà **cả hai** đường HUD phụ thuộc — chính plan cũng tự ghi nó là "driver per-frame mà plan chưa duyệt".
Test chỉ kiểm tra các mảnh rời (`BlipStore.update/items/prune`, `enemy_blips`, `blips_from_legacy`)
rồi ghép bằng tay, nên **sai lầm khi ghép (thứ tự, tham số, `gps_units` cộng vào sau `items()`) không bị bắt**.

---

## Phát hiện thêm (không thuộc Phase 03, nhưng blip mới kế thừa)

`DANGEROUS_TARGETS` (`tactical_slm.py:37`) chỉ có **5 class**: `soldier, car, motorcycle, truck, military_vehicle`.
CLAUDE.md nói **7 class** (mọi class trừ `person`) đều cảnh báo → **`bus` và `boat` thiếu**.
Đã kiểm `git show HEAD:tactical_slm.py`: **không đổi** → không phải regression của Phase 03,
nhưng bộ lọc blip radar mới **kế thừa** luôn: `bus`/`boat` vừa không cảnh báo, vừa không hiện trên radar.

---

## Khuyến nghị (theo thứ tự ưu tiên)

1. **Bổ sung unit test cho `frame_blips`** — 4 test case tối thiểu: (i) có track_id → key `trk:<id>`;
   (ii) không track_id → `det:<class>`; (iii) `person` bị loại; (iv) `gps_units` đi thẳng, state `live`,
   không qua store; (v) `prune()` được gọi mỗi khung. Đây là khoảng trống coverage **duy nhất** và là
   code duy nhất chưa được review.
2. **Quyết định về vòng clamp** (§c + dải 100–141 m): giữ clamp bán kính (ngữ nghĩa "100 m = mép map"
   nhất quán + bearing chính xác) **hay** về clamp pixel (true-range đúng trong dải chéo nhưng bearing sai tới 25°).
   Cần quyết định của user, vì plan biện minh bằng số liệu **không tái hiện được**.
3. **Sửa bảng "sai số true-range" trong plan** thành: cũ **31.1 m** / mới **40.0 m** ở 140 m Bac
   (hiện plan ghi cũ ~40 m / mới 0).
4. **Thêm `assert` + ngưỡng vào `test_360p_precision.py`** (ví dụ P ≥ 0.70, R ≥ 0.75) — hiện nó không
   cho tín hiệu regression nào.
5. **Gộp/lower `bus`, `boat` vào `DANGEROUS_TARGETS`** hoặc sửa CLAUDE.md cho khớp 5 class.
6. **Thêm `*.cover` vào `.gitignore`** và xoá 4 file rác ở thư mục gốc.
7. **Cân nhắc tách `test_radar_blips.py`** (255 dòng > chuẩn 200) — không bắt buộc.
8. **Cân nhắc thêm `coverage` vào venv** để đo coverage chuẩn (branch + function) thay vì phải tự dựng
   script stdlib; hiện repo không có test runner nên coverage chỉ đo được ad-hoc.

---

## Câu hỏi chưa giải quyết

1. **Giữ clamp bán kính hay về clamp pixel?** Plan biện minh bằng "cũ sai ~40 m, mới 0" — nhưng đo
   thực tế là **cũ 31.1 m, mới 40.0 m** ở đúng ca 140 m Bac. Liệu có phải hoán đổi hai con số,
   hay định nghĩa "sai số" trong plan là khác (độ lệch so với vòng 100 m, chứ không phải so với range thật)?
2. **Dải 100–141 m có cần xử lý không?** Ở hướng chéo, old exact (≤1.1 m) → new sai tới 49.5 m.
   Đây là regression thật hay chấp nhận được vì `WARN_RANGE_M = 100` đã là "mép map" theo thiết kế?
   (Lưu ý: `evaluate_alert()` vẫn alert đúng ở >100 m — chỉ **vị trí vẽ** bị ép.)
3. **Có nên thêm test cho `frame_blips` trước khi review không?** Đây là code duy nhất của Phase 03
   chưa được review **và** chưa có test.
4. **`bus`/`boat`:** thiếu cố ý hay sót? Nếu sót, ai sửa — Phase 03 hay một phase riêng?
5. **Afterglow:** xác nhận sẽ chỉ quan sát được ở phase 06 (cần feed thật có box nhấp nháy/mất)?
   Trong sim, 16/16 khung đều `live`.
6. **4 file `*.cover`:** của ai, và có được phép xoá không?
7. **Coverage tooling:** có được thêm `coverage`/`pytest` vào `requirements-lock.txt` không,
   hay repo chủ trương giữ test standalone không runner như CLAUDE.md mô tả?