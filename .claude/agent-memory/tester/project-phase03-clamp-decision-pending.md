---
name: phase03-clamp-decision-pending
description: Phase 03 radar blip >100m clamp — plan's justifying numbers do not reproduce; decision awaiting user; frame_blips has zero test coverage
metadata:
  type: project
---

Phase 03 (radar blips EMA + afterglow) verified 2026-12-07. Two things are unresolved and need a
user decision, not a code fix:

1. **The plan's ">100m clamp" justification does not reproduce.** For a unit at 140 m North
   (North-up), measured: old pixel-clamp loop implies range 108.91 m → error **31.09 m**; new
   radius-clamp loop implies 99.95 m → error **40.05 m**. The plan table claims "old ~40 m /
   new 0" — the two figures appear swapped. "8px = 9.1 m on map" and "old (1168,16) → new
   (1168,24)" **do** reproduce exactly.
2. **Undisclosed regression band 100 m < d < 141.4 m at diagonal bearings.** The map-square corner
   radius is 124.5 px = 141.4 m, so the old pixel-clamp loop never clamped there and was exact
   (≤1.1 m); the new radius clamp snaps to 100 m and introduces up to **49.5 m** error
   (10/70 sampled (d, bearing) combos; worst at 45°). Counterweight the plan does not claim:
   the OLD loop distorted **bearing up to 25°** for far units (1000 m@20° → 25.0°); the NEW loop
   keeps bearing ≤0.7° everywhere. ≤100 m is byte-identical old vs new (40/40 random frames).

**Why:** the clamp choice trades true-range accuracy against bearing accuracy and consistent
"100 m = map edge" semantics. The plan picked radius-clamp citing numbers that don't hold, so the
decision was made on bad evidence.

**How to apply:** do not silently revert or silently keep — surface both measured numbers and ask.
Also: `frame_blips` (tactical_radar_blips.py:150-153) is the sole per-frame driver both HUD call
sites use and has **zero** test coverage (only gap in a 93.7%-covered module); the plan itself flags
it as un-reviewed. Related: [[heretic-coverage-measurement]].

Pre-existing, not a Phase 03 regression: `DANGEROUS_TARGETS` (tactical_slm.py:37) lists 5 classes;
CLAUDE.md says the other 7 classes alert → `bus` and `boat` neither alert nor appear as radar blips.