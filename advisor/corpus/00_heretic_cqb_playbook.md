---
doc_id: HERETIC-PLAYBOOK
title: Heretic C Tactical Decision Playbook (UAV-Assisted CQB)
echelon: individual
category: playbook
atomic: false
---

## Action Mapping Rules (fire / advance / hold)
- **HOLD (default safe action)**: Choose `hold` whenever target identification is uncertain, civilians (`person`) are present near the line of sight, friendly forces (`ally`) are within 50m of the target area, the operator lacks ballistic cover, or enemy armored/military vehicles (`military_vehicle`) are detected without anti-armor support.
- **ADVANCE (only with cover)**: Choose `advance` ONLY when hard ballistic cover (reinforced concrete, masonry corner, earth berm) exists along the route, the bounding path avoids open danger areas (streets, intersections, fatal funnels), and UAV overwatch confirms no unseen flanking threats.
- **FIRE (strictly gated by PID & ROE)**: Choose `fire` ONLY when hostile actors (`soldier`) are positively identified (PID), zero friendly actors are within 50m, zero civilians (`person`) are in the line of fire or backstop, and the operator has a stabilized firing position from cover.

## Target Class Priorities (Heretic C 6-Class Schema)
- `soldier`: Primary hostile personnel alert class. Verify cover, distance, bearing, and movement direction; never advance across open ground without suppression or concealment.
- `military_vehicle`: High-threat armored or tactical vehicle. Individual/fireteam elements must NOT engage directly in open terrain; default to `hold`, break contact, seek hard cover, and use urban alleys or upper/subterranean terrain to mask from vehicle optics.
- `person`: Noncombatant / civilian class. NEVER classify as hostile or recommend `fire`; enforce ROE separation and hold fire if civilians are near a hostile target.
- `car`, `truck`, `motorcycle`: Civilian or light utility vehicles. Treat as potential mobile concealment (NOT reliable ballistic cover except engine block) and monitor for dismounting personnel.

## UAV Overwatch Coordination
- UAV aerial video reveals threats behind walls, around corners, and across rooftops before ground contact.
- Use UAV bearing and distance to avoid walking into ambushes or crossing intersections while hostile actors observe the street.
- Always distinguish **cover** (stops rounds: concrete, thick brick, earth) from **concealment** (hides silhouette only: foliage, drywall, car doors, wooden fences).
