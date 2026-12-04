---
name: project-heretic-w7-plan
description: W7 code block (geolocation + radar blips + FOV badge + follow) is PLANNED not implemented; plan dir, locked decisions, and the 8 open questions that still need user sign-off
metadata:
  type: project
---

W7 (30/11–06/12/2026) code block was planned on 2026-12-04 into
`plans/261204-1611-w7-geolocation-radar-follow/` (plan.md + 6 phase files, 18h). **No W7 code
exists yet** — `tactical_geolocation.py`, `tactical_radar_blips.py`, `tactical_hud_badges.py`,
`uav_route.py`, `uav_patrol_sim.py`, `tactical_sim_scene.py` are all still to be written.

Locked in the plan (do not re-litigate without new data):
- Geolocation defaults are **nominal, not measured**: alt 30 m, FOV 60°, gimbal pitch −30°
  (tilt 60° from nadir). Pitch is the dominant error term (±5° → ~19% range error) and only
  tilt 60° covers the 100 m warn range from a 60–80 m orbit; tilt 45° covers 15–59 m.
- Follow = **variant B only** (suggested route + HUD guidance for a manual pilot). Variant A
  (MAVLink GOTO) stays out of scope until blind-spot B2 (DJI Virtual Port) is verified.
- `--geo` defaults **OFF** so existing anchor-distance behaviour is untouched; rollback = drop flag.
- UDP 8888 payload gains an **optional** `alt` (plus reserved `hdg`/`pitch`); `TelemetryFeed`
  public interface must not change (project principle: transport swap = 1-line change).

Open questions in plan.md that still need user sign-off (8): the "empty `git diff
tactical_telemetry_feed.py`" criterion in the W7 spec vs the additive `alt` field; badge FOV
60° vs 90°; whether to keep the UAV dot on the minimap; ASCII-only badge text (HERSHEY font
cannot draw Vietnamese diacritics); pitch −30° default; closed-loop follow (UDP 8889) vs
circular ground-truth sim; whether `hdg` joins `OPTIONAL_FIELDS` now; missing root `README.md`.

**Why:** Mini 2 only arrived 2026-12-04 and the GPS hardware nodes were ordered the same day,
so W7 had to be built simulation-first; the user explicitly chose to code W7 without waiting
for the B1 field measurements. Roadmap Session 16 records this.

**How to apply:** before touching W7 code, read that plan dir instead of re-deriving geometry.
When the user reports B1 numbers (FOV/alt/pitch measured in the field), change the defaults in
exactly one place (`tactical_geolocation.py` constants) and re-run `test_geolocation.py`.
Field measurements B1/B2/B3 were due around 2026-12-11 ("Mini 2 in hand + 1 week") — check
whether they happened before assuming nominal values are still in force. See
[[project-heretic-target-laptop]] and [[project-heretic-uav-choice]].
