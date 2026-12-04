# Phase 06 — Integration verify + docs + evidence (khong sua code)

## Context Links

- Spec goc (W7–W8): `../261015-1637-phase5-3-month-roadmap/phase-04-fov-patrol-and-integration.md`
  (frontmatter `:1-8` `status: pending`, Success Criteria `:139-151`, `:151` = loi "git diff
  `tactical_telemetry_feed.py` rong")
- Roadmap: `../261015-1637-phase5-3-month-roadmap/plan.md` — W7 row `:42` · blind spot B1 `:95`
  · B2 `:96` · B3 `:97` · B4 `:98` · AC6 `:113` · Session 16 `:472-487` (file 487 dong)
- PDR AC6: `../../docs/project-overview-pdr.md:90` · §7 step 2/5/6: `:113-119`
- Doc can cap nhat: `../../docs/laptop-deployment-guide.md` (113 dong; bang test `:43-58`,
  dong `:48` ghi **"11/11 PASS"** — **da stale**, do that 04/12 = **19 PASS**)
- Journal pattern: `../../docs/journals/2026-11-19-w5w6-server-code-airplay-rescope.md`
- Report pattern: `../../plans/reports/weekly-261104-w4-report.md`
- Artifact git: 21 PNG duoc track (`sim_hud_*.png` 16 + 4 chart + `test_telemetry_chain_out.png`);
  `.gitignore:11` chi co `*.log` → **khong** co rule cho PNG sim moi.

## Overview

- **Priority:** P1 · **Status:** pending · **Effort:** 1.5h · **Blocked by:** Phase 01–05
- Mot phase **duy nhat khong dung code**: chay nguyen bo ma tran test, ghi so lieu that
  (AC6 sim / AC2 / hieu nang), cap nhat 4 cho doc + 1 journal + 1 report tuan, va chot
  artifact giu lai / artifact ignore.
- Ly do tach rieng: phase 02–05 deu sua `heretic_phase4_hud.py` (file dung chung) → phai
  chay tuan tu; mot phase chung "do + ghi" giup khong lech so lieu giua cac phase.

## Key insights

1. **`test_telemetry_chain_out.png` = bien regression mien phi.** File nay **da track** va
   hien tai **sach** (chay test 04/12 khong doi byte). Phase 03 gop 2 vong blip → neu
   legacy adapter that su tuong duong, `git diff --stat test_telemetry_chain_out.png`
   phai **rong**. Rong = chung to refactor renderer khong doi pixel (manh hon moi check
   trong test). Lech = co blip moi bi ve khac (vi tri/mau/kich thuoc) → phai sua phase 03.
2. **Doc dang ghi so cu** (`laptop-deployment-guide.md:48` = "11/11 PASS" trong khi test
   co **19 check**, do 04/12) → phase 06 sua so **va** them 2 script moi
   (`test_geolocation.py`, `test_radar_blips.py`) + cac flag moi (`--geo`, `--follow`,
   `--sim-seconds`, `--publish-est`, `uav_patrol_sim.py`). Khong doc lai tu memory.
3. **AC6 = "sim", khong phai bay that** (roadmap `:113`: "bay that o W8"; B1/B2 con mo →
   user do cuoi tuan 04–06/12). Phase 06 ghi so lieu **tu sim** + ghi ro "chua bay that"
   de giai cung hieu nham la da verify that. **Khong** tu y dat `status: completed`
   cho W7 tren roadmap neu chua chay duoc 60s E2E.
4. **Artifact**: 16 `sim_hud_*.png` (thang cu) duoc track lam bang chung → thang moi
   (`sim_w7_*.png`, ~12 anh/60s) **khong** track (them rule `.gitignore`) + chi commit
   **2–3 anh** lam bang chung (badge flip + follow + alert), con lai `rm` sau khi da
   xem. Khong de ~50 PNG rac vao repo.
5. **Khong sua PDR** (`project-overview-pdr.md`) — PDR la *yeu cau* (nguong), khong phai
   *trang thai*; trang thi thuooc roadmap + journal. (Tru khi user muon doi nguong AC6.)
6. **Session 17 cua roadmap** phai ghi ca **thua so mo** (B1/B2/B3: user bay do + verify
   virtual port cuoi tuan 04–06/12, deadline register = "Mini 2 ve tay + 1 tuan" = **11/12**)
   va **quyet dinh da chot** (variant B, follow closed-loop, pitch nominal −30°) — neu
   khong, session sau khong biet tai sao pitch = −30 thay vi 90°/45°.

## Requirements

**Functional (viec can lam)**
- Ma tran test chay **day du** (bang duoi day), ghi so lieu vao journal + report tuan.
- Cap nhat `docs/laptop-deployment-guide.md`:
  - §3 bang test (`:43-58`): sua `11/11` → **19/19** (so do 04/12, neu phase 02 them 3
    check thi ghi **22/22** sau khi chay that) + them 2 dong moi cho `test_geolocation.py`
    va `test_radar_blips.py` (Muc dich / KPI) + them dong `uav_patrol_sim.py --follow-est`.
  - Them 1 muc ngan (≤ 12 dong) **"Chay geolocation + radar (W7)"**: lenh 2 process
    (`heretic_phase4_hud.py --sim --sim-seconds 60 --telemetry --geo --follow --publish-est`
    + `uav_patrol_sim.py --follow-est --duration 60`) + flag `--cam-alt/--cam-fov/--cam-pitch`
    + ghi chu "nominal — cho B1" + cach doc badge/blip tren PNG.
  - §5 checklist truoc demo (`:95-103`): them "badge FOV + blip radar hien tren PNG demo".
- Cap nhat roadmap `plans/261015-1637-phase5-3-month-roadmap/plan.md`:
  - W7 row `:42` → them `✓ DONE <ngay>` + ket qua (geolocation <15% sim, blip EMA/afterglow,
    follow variant B, badge) + cot Verify = so lieu do duoc.
  - AC6 row `:113` → ghi **bang chung sim** + `"(bay that: W8/W9 — B1 chua do)"`.
  - B1 `:95` / B2 `:96` / B3 `:97` → cot "Khi nao het mu" giu nguyen, them ghi chu
    "user bay do cuoi tuan 04–06/12 (deadline 11/12); code W7 da xong voi gia tri nominal".
  - B4 `:98` → ghi "W8 dung GPS sim (`udp_position_sender.py`), node that chi cho W9".
  - Them **Session 17 — 2026-12-06** (cuoi file, sau `:487`): boi canh / ket qua / decision
    / impact / con mo — dung format Session 15–16.
- Cap nhat spec `../261015-1637-phase5-3-month-roadmap/phase-04-fov-patrol-and-integration.md`:
  frontmatter `status: pending` → `in-progress` (W7 xong, W8 con), **khong** xoa/rewrite
  Success Criteria `:139-151`; them 1 dong ghi ro mau thuan `:151` ("git diff
  `tactical_telemetry_feed.py` rong") da duoc **user/quyet dinh** thay bang cach sua
  **additive-only** (truong `alt` optional) → de loi sau khong hieu "ai da pha test".
- Tao `docs/journals/2026-12-06-w7-geolocation-radar-follow.md` (naming theo journal cu) +
  `plans/reports/weekly-<YYMMDD>-w7-report.md` (naming theo weekly cu).
- `.gitignore`: them `sim_w7_*.png` (khong track artifact sim moi); giu 16 `sim_hud_*.png`.

**Non-functional**
- Phase nay **khong** sua file code (`*.py`) — chi doc + test + docs. Neu test fail →
  sua o phase so huu tuong ung, roi quay lai phase 06.
- Moi so lieu trong doc/journal phai **do duoc**, khong suy dien; neu chua chay duoc thi
  ghi "chua do" (khong de so gia).
- Doc viet tieng Viet **co dau** (docs hien tai co dau) — khong ap dung rule khong dau
  (rule chi cho **code comment** va HUD text).

## Architecture (luong verify)

```
phase 01-05 xong
   │
   ├─(A) test don le: test_geolocation.py, test_radar_blips.py, test_telemetry_chain.py,
   │        test_tracking.py, test_link_loss.py, test_360p_precision.py (khong doi → chi confirm)
   ├─(B) regression pixel: git diff --stat test_telemetry_chain_out.png  → PHAI RONG
   ├─(C) sim cu (regression hanh vi): heretic_phase4_hud.py --sim  → 16/16 khung, PNG giong cu
   ├─(D) sim moi + follow E2E (2 process): --sim-seconds 60 + uav_patrol_sim.py --follow-est
   │        → AC6: dist target→linh sai <15% vs GT · UAV follow · badge flip · PNG + log
   ├─(E) hieu nang: [FPS] vong live (khong co UAV that → chay --sim + so sanh FPS truoc/sau)
   └─(F) ghi so lieu → journal + weekly report + roadmap (W7/AC6/B1-B4/Session 17) + docs
```

## Ma tran test (bang chi dao chay phase nay)

| # | Lenh | Ky vong | Neu fail |
|---|------|---------|----------|
| 1 | `.venv/bin/python test_geolocation.py` | `TOAN BO CHECK PASS`, exit 0, ≥ 20 check | phase 01 |
| 2 | `.venv/bin/python test_radar_blips.py` | PASS, ≥ 12 check, exit 0 | phase 03 |
| 3 | `.venv/bin/python test_telemetry_chain.py` | PASS, **≥ 22** check (19 cu + 3 moi) | phase 02/03 |
| 4 | `.venv/bin/python test_tracking.py` | AC1/AC2/AC3 PASS (khong doi code tracking) | phase 02 (anchor/telemetry) |
| 5 | `.venv/bin/python test_link_loss.py` | PASS (AC5, feed public interface khong doi) | phase 02 (feed) |
| 6 | `git diff --stat test_telemetry_chain_out.png` | **rong** | phase 03 (renderer) |
| 7 | `.venv/bin/python heretic_phase4_hud.py --sim` | 16 khung `sim_hud_*.png`, nhieu hon = giong cu | phase 02/03/04 |
| 8 | `--sim --geo --follow --telemetry` (1 process) | PNG co badge + dong follow, khong crash | phase 04 |
| 9 | E2E 2 process 60s (lenh muc "Chay geolocation" trong guide) | AC6: <15% dist · follow · badge flip | phase 05 |
| 10 | `.venv/bin/python -m py_compile <tat ca file moi>` | 0 loi | phase tuong ung |
| 11 | `wc -l` 6 file moi + HUD | ≤200 (HUD ≤230) | phase tuong ung |
| 12 | `grep -Pn "[À-ỹ]" tactical_geolocation.py tactical_radar_blips.py tactical_hud_badges.py uav_route.py tactical_sim_scene.py` | **0** ket qua | phase 01/03/04/05 |
| 13 | `grep -rn "W7\|W8\|phase 0\|AC6\|B1\|OQ" <cung 6 file>` | 0 (comment khong ref plan) | phase tuong ung |
| 14 | `git status --porcelain \| grep -c "sim_w7_"` | 0 sau khi `.gitignore` them rule + da rm artifact | phase 06 |

## Related Code Files

**Create**
- `docs/journals/2026-12-06-w7-geolocation-radar-follow.md` (~60 dong).
- `plans/reports/weekly-<YYMMDD>-w7-report.md` (~80 dong, theo mau `weekly-261104-w4-report.md`).
- 2–3 PNG bang chung (chon tay tu `sim_w7_*`, dat ten co nghia, vi du
  `docs/journals/assets/w7-fov-badge-flip.png`) — **chi** neu can hinh trong bao cao.

**Modify (chi doc + docs)**
- `docs/laptop-deployment-guide.md` (§3 `:43-58`, them muc W7, §5 `:95-103`).
- `plans/261015-1637-phase5-3-month-roadmap/plan.md` (`:42`, `:95-98`, `:113`, them Session 17 sau `:487`).
- `plans/261015-1637-phase5-3-month-roadmap/phase-04-fov-patrol-and-integration.md` (`:4` status + 1 dong ghi chu mau thuan `:151`).
- `.gitignore` (them `sim_w7_*.png`; can Read truoc khi Edit).

**Delete**
- Artifact sim `sim_w7_*.png` khong chon lam bang chung (sau khi da xem + ghi so lieu).
- **Khong** xoa 16 `sim_hud_*.png` (dang track, bang chung W1–W6).

## Implementation Steps

1. Chay ma tran #1–#7 (don le + regression) → ghi bang so lieu (PASS/FAIL + so check) vao
   file temp trong context, **khong** ghi vao doc truoc khi duoc so lieu that.
2. Chay #8, #9 (sim co + E2E 2 process) → tinh so lieu AC6: median + p90 |dist_est − dist_gt|
   / dist_gt (≥ 20 mau), bearing sai (°), so lan badge flip, khoang cach UAV→target tai
   t0/t1/t2 (chung to follow), va so tick "khong co target" (target ra vung phu).
3. Chay #10–#14 (static gates) → sua lai phase tuong ung neu fail (khong sua noi khong thuoc phase nay).
4. Cap nhat `docs/laptop-deployment-guide.md` (§3 so test + 2 dong moi + muc "Chay
   geolocation + radar" + §5 checklist).
5. Cap nhat roadmap: W7 row, AC6 row, B1–B4, them Session 17 (format Session 15/16).
6. Cap nhat spec phase-04: `status: in-progress` + ghi chu mau thuan `:151` (KHONG sua
   nguong/success criteria goc).
7. Viet journal + weekly report (so lieu that + quyet dinh + con mo: B1/B2/B3 deadline 11/12,
   variant A cho sau, 3 che do degradation = W8).
8. `.gitignore` + don artifact; commit (message conventional, khong ref phase/finding).

## Todo List

- [ ] Chay ma tran #1–#5 (5 test script) → ghi ket qua that (PASS/FAIL + so check)
- [ ] Chay #6 `git diff --stat test_telemetry_chain_out.png` → phai **rong** (renderer tuong duong pixel)
- [ ] Chay #7 `--sim` thang cu → 16 khung, anh giong cu (so sanh `git status` PNG cu)
- [ ] Chay #8 `--sim --geo --follow --telemetry` → PNG co badge + follow line
- [ ] Chay #9 E2E 2 process 60s → bang chung AC6 (dist <15%, follow, badge flip)
- [ ] Do + ghi: median/p90 sai so distance, bearing sai, so lan badge flip, dist UAV→target t0/t1/t2
- [ ] Chay #10 `py_compile` toan bo file moi; #11 `wc -l`; #12 grep dau tieng; #13 grep plan-ref
- [ ] Chay #14 sau khi them `.gitignore` rule `sim_w7_*.png` + rm artifact khong dung
- [ ] `docs/laptop-deployment-guide.md` §3: sua "11/11" → so that moi; them 2 dong test moi
- [ ] `docs/laptop-deployment-guide.md`: them muc "Chay geolocation + radar (W7)" (lenh 2 process + flag + chu nominal/B1)
- [ ] `docs/laptop-deployment-guide.md` §5 checklist demo: them badge FOV + blip radar
- [ ] Roadmap `plan.md:42` W7 row → `✓ DONE <ngay>` + ket qua + cot Verify = so lieu
- [ ] Roadmap `plan.md:113` AC6 row → bang chung sim + ghi chu "bay that W8/W9"
- [ ] Roadmap `plan.md:95-98` B1/B2/B3/B4 → ghi chu trang thai (user bay do cuoi tuan, deadline 11/12)
- [ ] Roadmap `plan.md` them **Session 17 — 2026-12-06** (boi canh / ket qua / decision / impact / con mo)
- [ ] Spec phase-04 `:4` status → `in-progress` + 1 dong ghi chu mau thuan `:151` (doi `git diff` rong → additive `alt`)
- [ ] Tao `docs/journals/2026-12-06-w7-geolocation-radar-follow.md`
- [ ] Tao `plans/reports/weekly-<YYMMDD>-w7-report.md`
- [ ] Chon 2–3 PNG bang chung (badge flip / follow / alert) → dat ten co nghia, khong de rac
- [ ] Khong sua `docs/project-overview-pdr.md` (PDR = yeu cau, khong phi trang thai)
- [ ] Commit: docs + journal + report + `.gitignore` (khong pha test, khong commit artifact rac)

## Success Criteria

- 14/14 dong ma tran o bang tren **PASS** (hoac duoc ghi loi + ten phase so huu can sua).
- AC6 (sim) co **so lieu cu the** trong journal: median <15%, p90 ghi so, bearing sai so,
  ≥1 lan badge flip, dist UAV→target giam khi follow va tro ve route khi mat target.
- `git diff --stat test_telemetry_chain_out.png` **rong** → refactor renderer khong doi pixel.
- Thang `--sim` cu van 16/16 khung; 16 `sim_hud_*.png` track khong bi xoa/sua.
- `docs/laptop-deployment-guide.md` khong con so test stale ("11/11"); moi lenh trong muc
  "Chay geolocation + radar" chay duoc nguyen van (copy-paste duoc).
- Roadmap W7 = `✓ DONE` **chi khi** ma tran day du; neu con 1 dong FAIL thi ghi
  `in-progress` + ten cong viec con lai (khong "green" gia).
- Journal + weekly report ton tai, naming dung pattern cu, so lieu khong suy dien.
- `git status --porcelain` sach sau commit (khong con `sim_w7_*.png` untracked, khong con
  file plan draft).
- Khong file code nao bi sua trong phase nay (`git diff --stat` chi hien `docs/`, `plans/`,
  `.gitignore`).

## Risk Assessment

| Risk | L | I | Mitigation |
|------|---|---|------------|
| Ghi so lieu "dep" khi chua chay → doi tac/giang vien tin so sai | M | H | Buoc 1–3 chay **truoc** khi viet doc; moi so trong doc phai co nguon (log/PNG/lenh) |
| Doc stale ("11/11") song song voi so moi → 2 so trong 1 file | M | M | grep `11/11` sau khi sua; doi **toan bo** so cung mot luc |
| Day W7 thanh "completed" khi chua bay that | M | H | Chi `✓ DONE` khi ma tran PASS; AC6 ghi ro "(sim; bay that W8/W9)" |
| Artifact sim rac (50+ PNG) vao repo | H | M | `.gitignore` `sim_w7_*.png` + chi commit 2–3 anh + rm phan con lai |
| Xoa 16 `sim_hud_*.png` (bang chung W1–W6) khi don dep | L | H | Xac nhan `git ls-files "*.png"` truoc + sau khi don; chi rm `sim_w7_*` |
| Sua PDR (yeu cau) thanh chang thai → sai vai tro doc | M | M | Ghi ro "khong sua PDR" o Success Criteria; trang thai = roadmap + journal |
| Spec W7–W8 bi danh dau completed khi W8 chua lam | M | M | `status: in-progress` (khong completed) + chi danh dau phan W7 |
| Session 17 thieu → session sau khong biet tai sao pitch −30°/variant B | M | M | Template Session 15/16 (boi canh/ket qua/decision/impact/con mo) + deadline 11/12 cho B1–B3 |
| E2E 2 process bi port xung dot (8888/8889) khi chay nhieu lan | M | L | `--port/--est-port` doi duoc + `SO_REUSEADDR`; chay lan luot, khong song song 2 lan |

## Security Considerations

- Journal/report **khong** chua toa do that cua linh/UAV khi bay that (W7 chi sim → toa do
  la nominal `SOLDIER_GPS`); neu sau nay ghi so lieu bay that (W9) → dung toa do lam tron
  + ghi "da lam tron" (PDR §7 + checklist demo).
- Khong commit log co IP/mang that (chi `127.0.0.1`/IP hotspot roi).
- Khong them secret/key vao doc (Roboflow token van chi qua env var — theo memory du an).

## Next Steps

- **W8** (07–13/12): 3 che do degradation (FULL/POS-ONLY/LOCAL) + banner MAT LIEN KET,
  soak 10 phut, GPS sim node (B4), bay that neu Mini 2 + B1 da do → doi mac dinh `--geo`
  thanh `ON` va thay nominal bang so do duoc.
- **User cuoi tuan 04–06/12** (Session 16 `:485-487`): B1 (do FOV/alt/pitch) · B2 (verify
  DJI Virtual Port → variant A) · B3 (GPS lock) · giay phep bay.
- Sau khi B1 co so: cap nhat `NOMINAL_ALT_M/FOV/PITCH` → `--cam-alt/--cam-fov/--cam-pitch`
  default (1 cho doi duy nhat, phase 01 da tach san) + chay lai `test_geolocation.py` noise budget.
