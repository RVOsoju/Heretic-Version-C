# Re-review: geolocation fixes (adversarial) — 2026-12-04

Scope: `tactical_geolocation.py` (187 lines), `test_geolocation.py` (201 lines).
Method: read both files, ran both suites, 50-mutation harness, 4 boundary probes
(~60 concrete input cases), real-UDP reachability test, hand re-derivation of the
golden vector.

## Real test output (project venv, not simulated)

```
.venv/bin/python test_geolocation.py     -> 31 checks PASS + 1 INFO, exit 0, 0.12 s
    noise pixel-only p90 < 5%   (1.3%)
    noise alt-only  p90 < 12%   (8.5%)
    [INFO] noise(alt 2, pitch 3, px 5, hdg 10): range med/p90 = 9.7%/33.7%
           | compass med/p90 = 5.6/16.8 deg | valid 67%
    orbit valid 360/360, max distance err 0.00%, max compass err 0.000 deg
    round-trip: n_none=0, pixel 4.37e-08 px, ground 0.00e+00 m
.venv/bin/python test_telemetry_chain.py -> 19 checks PASS, exit 0
```

## Verdict

**No Critical.** I1 (sign blindness) and I3 (fov=0 raise) are genuinely closed — I
tried 10 sign-convention mutations and all 10 are caught, and I re-derived the golden
vector by hand (alpha=atan(40/30)=53.130°, beta=-8.130°, f=640/tan30=1108.51,
v=360-158.31=**201.69**, u=640 — matches the asserted 201.6). I2 and I4 are only
*partially* closed: I2's bug survives at the `alt -> 0+` limit, and I4's new threshold
is unsatisfiable under the wiring the plan describes. I5's new gates are stable but
blind to coverage loss.

---

## Important

### IMP-1 — `alt_m` in (0, ~2] still collapses every pixel to the UAV's own position (I2 at the limit)

`_pose_ok` excludes `alt <= 0` but there is no lower bound above it, and no
near-end counterpart to `MAX_RANGE_M`.

Measured (UAV 40 m from soldier, nose at target, true target 100 m from soldier;
four pixels sampled: centre, (0,0), (1279,719), (640,700)):

| alt_m | centre | (0,0) | (1279,719) | (640,700) |
|---|---|---|---|---|
| 30.0 | 8.0 m/Bắc | 94.0 m/Đông | 39.0 m/Bắc | 32.1 m/Bắc |
| 1.0 | 58.3 m/Bắc | 56.0 m/Bắc | 59.2 m/Bắc | 59.1 m/Bắc |
| 0.5 | 59.1 m/Bắc | 58.0 m/Bắc | 59.6 m/Bắc | 59.5 m/Bắc |
| 0.1 | 59.8 m/Bắc | 59.6 m/Bắc | 59.9 m/Bắc | 59.9 m/Bắc |
| 0.01 | 60.0 m/Bắc | 60.0 m/Bắc | 60.0 m/Bắc | 60.0 m/Bắc |

Failure scenario: a node reporting barometric **AGL** altitude during takeoff (0.1-2 m
is a normal transient, not garbage), or `--cam-alt 0.5`, or a baro glitch -> every
detection in the frame reports the UAV's own bearing and distance. UAV inside the
100 m warn ring -> the gater fires for *every* track at a fabricated distance; UAV
outside it -> no alert ever. Same user-visible symptom as I2's `alt=0`, just reachable
without an exact zero.

Fix: add `MIN_ALT_M` to `_pose_ok` (2-5 m is defensible; the value is a judgement
call, not a derived constant). Mutation S14 (`5.0 < pose.alt_m`) keeps the suite
green, so this is test-compatible as-is.

### IMP-2 — `MIN_HEADING_DT_S = 4.0` is unsatisfiable under the planned wiring: GPS heading is dead code

The plan (phase-02 step 4) says `uav_heading_deg(2 diem GPS cach nhau >=20m/>=4s)`
with "giu **buffer 2 phan tu** trong HUD". `udp_position_sender.py --interval`
defaults to **1.0 s** and the feed docstring says "2-3 node @1Hz". Two consecutive
buffered samples are therefore always ~1 s apart, so `cur_t - prev_t < 4.0` is always
true.

Measured — 60 consecutive samples, 1 s apart, 5 m/s (300 m of flight):
`uav_heading_deg` returned **None at every sample**.

The old 2.0 s threshold had the same defect at 1 Hz; the fix doubled the gap without
reconciling it with the buffer design. Silent: `None` is indistinguishable from
"not enough motion", phase-02's only log is a one-shot `[GEO] ON ... heading=<source>`
at loop entry, so an operator flying a slow orbit sees geolocation silently off with
no warning. Separately, at 2 m/s the drone needs 10 s and at 1 m/s 20 s of *contiguous*
travel before a heading ever appears.

Fix options: (a) keep the oldest sample within a >=5 s TTL instead of the last 2;
(b) drop the dt gate — the 20 m baseline already bounds the jitter (at 5 m/s, 20 m
*implies* 4 s), so the dt term is redundant for the NEO-6M sigma=2.5 m case it was
added for. (b) is the smaller change.

### IMP-3 — the new noise gates are blind to coverage loss, and the fix deleted the check that caught it

`noise_run` returns `valid_rate` as its 5th value; both hard gates discard it
(`_, px_p90, _, _, _ = noise_run(...)`). The pre-fix suite had
`check("noise(calibrated) valid_rate > 0.5", ...)` — that check is gone and was not
replaced.

Measured (alt-only config, s_alt=2.0), tightening `MAX_NADIR_DEG`:

| MAX_NADIR | p90 | valid_rate | 12% gate |
|---|---|---|---|
| 89 (current) | 8.80% | 68.8% | pass |
| 80 | 8.80% | 68.8% | pass |
| 75 | 6.74% | 48.8% | pass |
| 70 | 5.60% | 31.2% | pass |
| 65 | 5.13% | 21.4% | **pass** |

The gate does not merely tolerate coverage loss, it is *improved* by it, because the
samples it drops are the hard ones. Failure scenario: someone "tunes"
`MAX_NADIR_DEG` down to ~70° to dodge the pitch-sensitive far band — a reaction the
plan itself invites ("rieng pitch da ~14%" at alpha > 70°) — the suite stays green and
geolocation coverage silently drops from 69% to 31% of rays, with affected detections
falling back to the object-height anchor and no log.

Fix: gate `rate > 0.5` (or a minimum sample count) on both hard-gated runs.

### IMP-4 — `_pose_ok`'s lat/lon finite check is load-bearing and reachable, but no test pins it

Mutation **M22** (drop `pose.lat, pose.lon` from the `vals` tuple) leaves the suite
fully green. The threat is real, proven end-to-end over a real socket:
`TelemetryFeed._listen` does `float(pkt["lat"])`, `json.loads` accepts bare
`NaN`/`Infinity` tokens by default, and `fresh()` returns them **unfiltered** — unlike
`extra()`, which does filter non-finite. Sent 4 UDP packets; `fresh()` returned:

```
fresh('u0') -> (nan, 105.7333)      fresh('u2') -> (inf, 105.7333)
fresh('u1') -> (nan, 105.7333)      fresh('u3') -> (1e+308, 105.7333)
```

With lat/lon removed from the check, the same calls that today return None become:

```
pixel_to_ground(NaN lat)      -> (nan, nan)
telemetry_from_pixel(...)     -> (nan, 'Bắc', nan)
gater:  nan >= 100 is False   -> should_alert = True
template_alert -> "CẢNH BÁO: Kẻ địch cách nanm hướng Bắc!"
```

That is verbatim the I2 symptom. The fix's stated claim is "all 6 pose fields are
finite"; the suite pins 2 of 6 (alt, heading). A future trim of `_pose_ok` to "what the
tests need" reopens the worst path silently.

Fix: extend the existing guard checks with NaN lat and NaN lon (and pitch/fov while
there — M21/M23 also survive, though both are contained by other guards).

---

## Minor

- **MIN-1 — no lower bound on `fov_deg`.** `_pose_ok` admits any fov in (0,180). A
  units mistake on the new `--cam-fov` flag (radians: 1.0472 for 60°) is accepted and
  silently degenerates — measured, the whole 1280x720 frame maps to a 0.6 m-wide cone:
  centre 52.0 m, corner 52.6 m (vs 94.0 m at fov=60). fov=1e-9 -> every pixel 52.0 m.
  The `< 180` upper bound is also unpinned (M21 survives). Suggest `2.0 < fov < 178.0`
  (S13 confirms the suite stays green).
- **MIN-2 — `MIN_NADIR_DEG` unpinned in (0, ~12].** Mutations to 0.0, 5.0 and 11.0 all
  keep the suite green (only -89 is caught). Raising it silently refuses near-nadir
  targets (at alt 30, alpha=11° => anything within 5.8 m of the nadir) with no test
  noticing. The existing "guard alpha<=1" case uses alpha=-12.95°, which any MIN in
  (-12, 12) also rejects.
- **MIN-3 — `ground_to_pixel`'s `d_h > MAX_RANGE_M` guard is unpinned (M08 survives).**
  It is load-bearing: at pitch -10 (tilt 80) a 400 m target projects to v≈250, i.e.
  in-frame, and is rejected *only* by that guard. Delete it and
  `point_in_camera_view` returns True for a 400 m target.
- **MIN-4 — `uav_heading_deg` has no finite guard**, unlike `_pose_ok`. Measured: NaN
  positions -> returns `nan`; lat=1e308 (dx overflows to inf) -> returns a confident
  `0.0` (due North). Contained today only because the same bad position also lands in
  `CameraPose.lat/lon` and `_pose_ok` rejects it, so the failure mode is "geolocation
  off", not a wrong alert. But a caller that checks only `is not None` accepts `nan` as
  a heading. Two-line fix for symmetry with `_pose_ok`.
- **MIN-5 — the "guards never raise" contract does not hold for the pixel arguments.**
  Measured: `pixel_to_ground(pose, None, 360, W, H)` -> TypeError;
  `pixel_to_ground(pose, 640, "360", ...)` -> TypeError;
  `telemetry_from_pixel(pose, None, ...)` -> TypeError;
  `point_in_camera_view(pose, None, ...)` -> TypeError. Reachable via the obvious
  wiring slip `telemetry_from_pixel(pose, ground_to_pixel(...), ...)` when the
  projection returns None — a pattern test_geolocation.py:183 itself uses unguarded.
  Everything else is safe: frame 0x0 / -1x720 / 1280x0 / 1280x-5 -> None in both
  directions, no ZeroDivisionError; alt 1e308 and 1e6 -> None both ways; pitch
  ±179/±180/±360 -> None both ways; int and numpy.float32 pixels work.
- **MIN-6 — round-trip is not exact near nadir**, contra the module docstring.
  `MIN_NADIR_DEG` exists only in `pixel_to_ground`. At pitch -85 (tilt 5) a target
  0.4 m from the nadir: `ground_to_pixel` returns an in-frame pixel (640, 457) but
  `pixel_to_ground` of that pixel returns None -> the FOV badge lights up for a target
  the geolocator refuses. Narrow (near-nadir gimbal + target within ~0.53 m of nadir),
  untested.
- **MIN-7 — the new `telemetry_from_pixel` docstring mixes two formulas.** It claims
  over-range "theo he so alt/(alt - h_vat): +2.9% (nguoi) den +9.1% (xe 2.5m) o alt
  30m". The box centre sits at h/2 (the docstring's own "~0.85m" for a 1.7 m person
  confirms this), so the correct factor is `2A/(2A-h)` = `A/(A-h/2)`. Measured at
  A=30, D=60 m: h=1.7 -> **+2.92%** (matches), h=2.5 -> **+4.35%**, not +9.1%; +9.09%
  is `A/(A-h)`, a different formula. Also "lon hon nua o alt 10-15m" understates: at
  A=15 the correct factors are +6.0%/+9.1%, ~3x the A=30 values. The conclusion
  ("phai truyen y2, khong truyen cy") is right; the vehicle magnitude is ~2x
  overstated. Phase-02 step 7 implements against this text.
- **MIN-8 — golden-vector unpack at test_geolocation.py:58 is unguarded.**
  `gu, gv = ground_to_pixel(...)`. Four mutants that make it return None (M27, S08,
  S10) kill the suite with `TypeError: cannot unpack non-iterable NoneType object` at
  line 58, so the ~25 checks after it never run — one bad mutation masks all the
  others and the output is a traceback rather than `[FAIL]` lines. Wrap in a None check.
- **MIN-9 — 4 merged checks carry no `detail=`** (alt<0/alt=0, NaN alt/NaN hdg,
  u<0/v>=H, offset_latlon Bac/Dong), so a failure doesn't say which sub-condition
  broke. Merging itself cannot *hide* a failure (AND semantics + exit 1), and the
  badge/telemetry merges do print their components.
- **MIN-10 — `test_geolocation.py` is 201 lines**, 1 over the project's 200-line
  guideline. `tactical_geolocation.py` is 187. OK.
- **MIN-11 — alt-only gate consumes 71% of budget** at the suite's seed (8.47% vs 12%)
  and flips red at sigma_alt=3.0 (12.63%). It is **not** seed-fragile and **not**
  run-to-run fragile: 10 seeds give 8.47-9.17% (0 fail), and seed 1234 reproduces to
  4 decimals across runs. So the answer to "does it flip" is: only if someone changes
  the simulated altitude uncertainty. Worth a comment saying the gate is
  parameter-sensitive, so a red run means "re-check sigma", not "regression".

## Constraint compliance

- Plan refs: `grep -nE "W7|phase[- ]?[0-9]|AC[0-9]|B1|finding|I[1-5]|F1[0-9]"` on both
  files -> **clean**.
- Diacritics: the only occurrences are inside string literals (`"Đông"/"Tây"/"Bắc"` in
  `bearing_label`, and the test's expected-label dict). **No** diacritics in any comment
  or docstring. Compliant.
- Line counts: 187 / 201. `py_compile` clean on both.

## Positive observations (verified, not assumed)

- **All 10 sign-convention mutations are caught**: negate `dlat`, negate `dlon`, swap
  sin/cos in `offset_latlon`, negate `dy` / `dx` in `range_bearing`, `heading - psi` in
  the azimuth, flipped `psi` in `ground_to_pixel`, flipped compass `dy`, `abs(pitch)`
  in each direction. Golden vectors + the 8-corner bearing basis genuinely close I1.
- **`% 360` wrap-around is exercised and correct**: the orbit sweeps heading through
  the full circle (UAV at i=180° is south of the target -> heading 0) and reports
  0.000° max compass error.
- **`_pose_ok` regresses no legitimate caller.** The only newly-rejected inputs are
  non-finite/None fields and `alt<=0` / `fov ∉ (0,180)`, all of which previously
  produced garbage or a raise. There are **no production callers yet** (grep: the
  module is imported only by its own test), so gating `ground_to_pixel` cannot break
  live code; in `--sim` the alt is pinned to `SIM_UAV_ALT_M`=30 by a test.
- Two mutants that survive are *equivalent*, not gaps: M07 (dropping `% 360` on the
  azimuth — cos/sin are periodic) and M23 (dropping the pitch finite check — NaN pitch
  is still caught by the `MIN_NADIR < alpha < MAX_NADIR` comparison). M19 (EARTH
  111320->111325, 0.0045%) is below the golden vector's 1 px tolerance; M20
  (111320->110574, -0.67%) **is** caught (v=205.3 vs 201.6), so the constant is pinned
  to ~±0.3%.
- Mutation score: **50 mutants, 37 caught (33 clean FAIL + 4 crash), 13 survived.**

## Process disclosure

My first mutation harness wrote through a symlink and **corrupted
`tactical_geolocation.py`**. I restored it byte-for-byte and verified: md5
`6b2f93adf95987d9d4d322b66ce98101` matches the pre-harness backup, `git diff --stat`
shows `tactical_geolocation.py | 42 +++-` (identical to the session-start stat), a
grep for every corruption marker is clean, and the suite re-passes 31/31. The second
harness copies the test file and never writes through a link; md5s of both reviewed
files are unchanged after it.

**Concurrent edits by another agent** (not mine, not touched by me): during this
review `tactical_telemetry_feed.py` (mtime 18:26:07, and again later) and
`test_telemetry_chain.py` (18:26:47, and again later) were modified — the diff is
coherent phase-02 step-1 work (`OPTIONAL_FIELDS`, `_extra`, `extra()`), not a
mutation. 10 tracked `sim_hud_*.png` artifacts changed at 18:25:41 (a `--sim` run).
The session-start git status listed 8 modified files; there are now 20. `md5sum -c`
reports `test_telemetry_chain.py: FAILED` against my snapshot for that reason.

## Unresolved questions

1. **IMP-2 fix choice**: widen the GPS buffer (a) or drop the dt gate and rely on the
   20 m baseline alone (b)? (b) is smaller but changes the semantics the plan text
   states. Lead/user decision — I did not change the plan.
2. **IMP-1 `MIN_ALT_M` value**: 2 m, 3 m or 5 m? It is a judgement call, not derived
   from anything measurable in the repo. Note the degeneracy also depends on standoff
   (at alt 1 m a target 5 m from the nadir is still resolvable), so a pure alt floor is
   a blunt instrument.
3. **MIN-7**: should the docstring numbers be corrected to `2A/(2A-h)` (+2.9% / +4.3%
   at A=30), or is the intent to quote the worst case for a 5 m vehicle? Phase-02
   step 7 implements against this text.
4. Is `MAX_RANGE_M = 300 m` meant as a horizontal-ground cap (what the code does) or a
   slant range? At alpha=89° the slant range is 57x alt, so the two differ by up to
   ~57x at the guard boundary. The comment now says "TU UAV toi muc tieu", which reads
   as horizontal — confirming would close it.