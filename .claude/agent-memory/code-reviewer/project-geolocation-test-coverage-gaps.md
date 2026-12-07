---
name: project-geolocation-test-coverage-gaps
description: tactical_geolocation's suite is no longer sign-blind (golden vectors catch all 10 sign flips); the residual gaps are unpinned guard thresholds + two empirically-proven live defects (alt->0+ collapse, unsatisfiable heading dt)
metadata:
  type: project
---

`test_geolocation.py` for `tactical_geolocation.py` — state as verified 2026-12-04 by a
50-mutant harness (patch a copy, run the suite, keep `__file__`-probing that the mutant
is actually imported).

**Closed:** the suite used to be sign-blind (round-trip/orbit are self-consistent). It
now carries hand-derived golden vectors, and all 10 sign-convention mutations are
caught. Do not re-litigate orientation.

**Still unpinned (mutants survive, suite green):** `MIN_NADIR_DEG` anywhere in
(0, ~12]; no lower bound on `fov_deg`; no upper bound exercised; `ground_to_pixel`'s
`d_h > MAX_RANGE_M`; `EARTH_M_PER_DEG_LAT` only to ~±0.3%; `alt_m > 0` (i.e. no
`MIN_ALT_M`); the lat/lon finite check inside `_pose_ok`.

**Two live defects found by probing, not by mutation:**
1. `alt_m` in (0, ~2] still collapses every pixel to the UAV's own lat/lon — the I2
   symptom survives at the limit. Reachable from an AGL-reporting node during takeoff.
2. `MIN_HEADING_DT_S = 4.0` is unsatisfiable under phase-02's planned wiring
   (1 Hz node + 2-element buffer): buffered samples are always ~1 s apart, so
   `uav_heading_deg` returned None for 60 consecutive samples of 5 m/s flight.

**Why:** both are silent — `None`/`nan` is the module's declared failure mode, so CI
stays green and the HUD falls back with no log. They only surface as wrong or missing
alerts in the field.

**How to apply:** when reviewing anything in this module or its wiring, (a) probe
degenerate-but-legal numeric inputs (0+, 1e308, NaN) rather than trusting guards that
return None, and (b) check guard constants against the *caller's* sample rate and
buffer size, not just the physics. When mutating for a test-coverage claim, never write
through a symlink into the project — copy the module, or you corrupt the real file.
Related: [[project-heretic-uav-choice]], [[project-heretic-person-soldier-risk]].