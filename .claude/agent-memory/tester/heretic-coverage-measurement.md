---
name: heretic-coverage-measurement
description: How to measure line coverage in Heretic Version C — no pytest/coverage.py in venv, use stdlib trace.Trace API; a hand-rolled settrace tracer silently undercounts
metadata:
  type: project
---

The repo has **no test runner and no coverage tool** in `.venv` (tests are standalone scripts that
print `[PASS]`/`[FAIL]` and exit 0), and nothing may be installed without asking.

To measure line coverage anyway: use the **stdlib `trace.Trace(count=1, trace=0)` API** with
`ignoredirs=[sys.prefix, sys.exec_prefix]`, read `tracer.results().counts` (keys are
`(filename, lineno)`), and intersect against executable lines computed from `ast`
(`ast.stmt` linenos, docstring statements excluded).

**Trap I hit:** a hand-rolled `sys.settrace` tracer that returns the local tracer only for target
modules reported `tactical_hud_renderer.py` at 96/116 where `trace.Trace` reported 116/116 for the
same test. The hand-rolled numbers were wrong and I nearly published them. Also: `python -m trace
--count --file=...` writes a **binary pickle** named `*.cover`, not text — don't try to parse it,
and it leaves junk `*.cover` files in the repo root.

**Why:** claiming a coverage figure that is off by 20 lines would misreport which Phase 03 code is
tested, and the whole point of verification here is not trusting inherited numbers.

**How to apply:** when asked for coverage in this repo, reach for `trace.Trace` directly, and sanity
check that a merged/union run is never *lower* than any single-test run — a union lower than a part
means the measurement is broken, not that tests interfere.

Determinism check worth running per test file: 3 consecutive runs piped to `md5sum`, count distinct
hashes. `test_radar_blips.py` and `test_telemetry_chain.py` are both deterministic. The `--sim`
PNGs are **not** byte-deterministic (`blink_on = int(now*2)%2` uses wall clock), so regenerated
`sim_hud_*.png` will differ from HEAD even when nothing semantic changed.

Related: [[phase03-clamp-decision-pending]].