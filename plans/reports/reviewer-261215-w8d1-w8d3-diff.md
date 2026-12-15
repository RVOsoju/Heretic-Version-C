# Code review — W8d1 (69055620, committed) + W8d3 (working tree)

Scope: `heretic_phase4_hud.py`, `tactical_hud_renderer.py`, `test_degradation_modes.py` (commit 69055620) +
`tactical_targets.py`, `test_telemetry_chain.py` (uncommitted) + 3 plan/report md. Context read:
`tactical_geolocation.py`, `tactical_telemetry_feed.py`, `tactical_radar_blips.py`, `udp_position_sender.py`.

Note: task listed all 5 as uncommitted; W8d1 files are in commit 69055620 (14/12), W8d3 = working tree. Reviewed both.

## Verification matrix (claims tested, not trusted)

| AC / claim | How verified | Result |
|---|---|---|
| Dedupe = 1 point/packet; cap+trim intact | read `tactical_targets.py:174-182`; trim/cap lines untouched | PASS |
| Test discriminates the bug | `git stash push -- tactical_targets.py` (pre-fix) → run new tests → `git stash pop` | exactly 2 FAIL pre-fix (mv-resolve + nominal), stationary PASS; post-fix 24/24 PASS |
| Stationary → heading None | `test_telemetry_chain.py:182-186` | PASS (but weak discriminator, F3) |
| 1Hz sender no regression | dedupe fires only on consecutive-equal pos; moving sender appends as before; mv check = 270 frames / 1 packet | PASS by construction |
| `--sim` bytes unchanged | regenerate 16 PNG; byte-compare vs HEAD, vs `69055620^` renderer in temp worktree (same machine) | 16/16 byte-identical both ways; pixel diff 0 |
| Degradation test | ran `test_degradation_modes.py` | 10/10 PASS; LOCAL at 4.7s ≤ 6.5s; 28 pkts |
| Geolocation regression | ran `test_geolocation.py` | PASS |
| <200 lines + `check()`/`sys.exit(1)` | `wc -l`: telemetry 198, degradation 181; both conventions | PASS |
| No plan-artifact refs / CJK in comments | grep `[一-鿿]` + `W8|phase-0|F1x` over added lines | clean (AC5/AC8 = PDR §5 ids, pre-existing convention) |
| `build_uav_pose` callers | grep | only `heretic_phase4_hud.py:207` (sim, behind `args.geo`) + `:301` (main loop) + tests |

Scout edge cases probed:
- **A→B→A (round trip in window)**: hist = [A,t1],[B,t2],[A,t3]; `resolve_uav_heading` uses hist[0] vs hist[-1] → chord 0m → None. Same as pre-fix (oldest-vs-newest chord, documented design `tactical_targets.py:26-27`). Not a regression; informational.
- **Hover > HEADING_WINDOW_S then move**: front-trim expires each point at its own ts → hist empties → None; first moved pos hits `not hist` → appends fresh → resolves. Code-path verified by reading; not directly tested (see Q3).
- **Renderer mode_text=None vs set**: badge gated `tactical_hud_renderer.py:201`; sim/test callers pass nothing → byte-identical (matrix above). No frame-size/color regression.
- **Freeze re-render accumulation**: pixel experiment below (F1).

## Findings

### Critical
None.

### Important

**F1 — Freeze path re-renders HUD onto the already-HUD'd array: badge garble + stale boxes.**
`heretic_phase4_hud.py:282` (`frame = last_frame`, alias not copy) + `render_hud` draws in place
(`tactical_hud_renderer.py:181-210`). Only the minimap rect (`:90-91`) and alert bar (`:160`) repaint
their regions each call; the mode badge (`:201-203`) and target bboxes (`:185-195`) never erase.
Scenario: every FULL→POS-ONLY and POS-ONLY→LOCAL transition draws the new badge at (12,26) on top of
the burned-in previous one; the last frame's target boxes + labels also stay frozen on screen during
POS-ONLY/LOCAL. Measured: 329 px badge-region diff and 2852 px box-region diff vs a clean single
render; green `[FULL]` ghosts through yellow `[POS-ONLY]`. `test_degradation_modes.py` asserts log
lines only → blind to this.
Fix (surgical): `frame = last_frame.copy()` at `heretic_phase4_hud.py:282` — `last_frame` stays
pristine because `frame` is rebound before render; each freeze iteration then renders on a fresh
copy → idempotent, no garble. ~2.7MB copy at ~30fps, negligible. Trade-off: frozen frame loses the
last target boxes (arguably right — banner already says "không còn giám sát gì"). If boxes should
stay, that is a product call, not a copy fix.

### Minor

**F2 — Banner wording lies in two degenerate link states.** `heretic_phase4_hud.py:334-337`.
(a) LOCAL says "TELETEMETRY DA CUOI, CHE DO NOMINAL": with a stale uav node `build_uav_pose` returns
`(None, "mat tin hieu")` → geo fully OFF → distances come from the object-height anchor, not the
"nominal alt" source (that name belongs to the alt-fallback ladder only). With `--geo` off entirely
the banner still claims NOMINAL. (b) POS-ONLY says "TELETEMETRY VAN CON" but `link_ok = feed is None or ...`
(`:288`) makes POS-ONLY reachable with no `--telemetry` at all. Fix: derive banner from the same two
booleans that set the mode (e.g. pass `feed is None` into the bar choice), or drop the clause.

**F3 — Stationary check is a weak discriminator.** `test_telemetry_chain.py:182-186` passes pre-fix
too (dt guard alone returns None) and would also pass via the TTL-expiry path if packet B aged out
(>5s gap before the loop). The mv check (`:179-181`) is the real regression pin (verified: 2 FAIL
pre-fix). Optional hardening: assert the note reason (`"chua giai duoc heading"`), or re-send pos B
inside the loop to keep it fresh.

### Nit

**F4 — Headless Ctrl+C prints a traceback.** `--headless` help advertises Ctrl+C as the stop method
(`heretic_phase4_hud.py:135-137`) but KeyboardInterrupt escapes the loop (`:275`) unhandled →
traceback + nonzero exit. Pre-existing pattern in non-headless too; wrap loop in
`try/except KeyboardInterrupt` if the exit code matters to callers.

**F5 — Degradation test stderr read only after terminate.** `test_degradation_modes.py:169`: a >64KB
stderr would block the HUD mid-run; SIGTERM kills it anyway → truncation, not deadlock. Acceptable.

**F6 — Cryptic comment.** `tactical_targets.py:177` "Dedupe theo vi tri -> dung y design cua cap."
— name the pair: "dung y thiet ke cua HEADING_WINDOW_S/HEADING_MAX_POINTS".

### Informational (no action proposed)

- Dedupe timestamps = first frame that *observed* the packet (`tactical_targets.py:179`, frame time),
  not packet recv time (`TelemetryFeed` stores recv ts). Error ≤ 1 frame period (16ms @60fps) vs the
  4s threshold — harmless now; would matter only if render rate climbed toward the threshold.
- Dedupe collapses only exact repeats; a hovering UAV with GPS jitter (~2.5m CEP) appends ~1
  point/packet, so `HEADING_MAX_POINTS=32` bounds history to 32/rate s → movement heading needs
  sender ≤8Hz. Default 1Hz and iOS app 2-5Hz are fine; noted because the cap is the next cliff.
- Badge stays FULL-green while telemetry is dead (video alive) — deliberate per comment `:285-287`
  ("telemetry chet thi canh bao NOMINAL cu loai ri"); geo degradation is logged via `[GEO] OFF`.

## Positive observations

- Test design is discriminating by construction (mv check fails pre-fix, verified empirically);
  dedicated `uav-probe` node avoids the alt=30 packet flipping the source to 'udp'.
- Sim clock is artificial (`SIM_FRAME_DT_S`) → byte-deterministic PNGs; W8d1 preserves it exactly.
- `MODE_COLORS.get(mode_text, gray)` fallback; `[MODE]` print has `flush=True`; comments explain why
  (frame-rate coupling, 0.53s compression), not what.
- Degradation test timing margins are sound (LOCAL 4.7s vs 6.5s bound; startup 150s for CPU model load).

## Unresolved questions

1. F1 product call: should the frozen frame keep the last target boxes (status quo, with garble) or
   go clean (`.copy()` fix)? Recommend clean copy.
2. F2: fix banner wording now (small) or accept + note in weekly report?
3. Hover→resume-after-empty-history path is untested; add a check to `test_telemetry_chain.py` or
   accept the read-verified behavior?