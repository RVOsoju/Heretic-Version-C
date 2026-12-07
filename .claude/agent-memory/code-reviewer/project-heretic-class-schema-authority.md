---
name: project-heretic-class-schema-authority
description: CLAUDE.md still says 8-class/7-alert but the authoritative schema is 6 classes (PDR 2026-12-01); DANGEROUS_TARGETS=5 is correct, not a missing-class bug
metadata:
  type: project
---

Repo `Heretic Version C` has **two contradictory class schemas**. `CLAUDE.md` (auto-loaded, tells
agents "8-class schema ... The other 7 classes alert", and its command examples use
`weights/yolo26s-military-8c-k2.pt`) is **stale**. Authoritative = `docs/project-overview-pdr.md:53`
(re-scope 2026-12-01): **6 classes** `person, soldier, car, motorcycle, truck, military_vehicle`
— `bus` + `boat` dropped, `person` kept. `tactical_slm.py` `DANGEROUS_TARGETS` = the 5 non-person
classes = exactly right. Weights `*military-6c*.pt` exist; `*8c*.pt` + default `yolo26n.pt` (COCO)
are legacy.

**Why:** reviewing anything that filters on `DANGEROUS_TARGETS` (e.g. `tactical_radar_blips.enemy_blips`)
against CLAUDE.md produces a **false "bus/boat missing" regression finding**. Verified 07/12 by
cross-reading PDR:4,53 + `tactical_slm.py:37` + `ls weights/`.

**How to apply:** for schema questions trust PDR + code, not CLAUDE.md. Only flag a filter as a
regression when a *still-recommended* weight (6c) loses coverage — with 6c the filter drops only
`person`, which is intentional (civilian, never alerts). Residual real issue when running 8c/COCO
weights: `render_hud`'s bbox loop is unfiltered, so a `bus` still gets a red "DICH" box while the
radar stays empty. Tell the lead CLAUDE.md needs a docs-manager fix. Related:
[[project-geolocation-test-coverage-gaps]].