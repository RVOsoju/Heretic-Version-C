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

### Khuyến nghị tác chiến chuẩn (Tiếng Việt)
- Khi thiếu vật che đỡ chắn đạn, có dân thường hoặc đồng đội trong 50m, hoặc gặp xe quân sự: chọn `hold`, giữ vị trí thấp sau vật che đỡ vững chắc và tiếp tục quan sát.
- Chỉ chọn `advance` khi có vật che đỡ chắn đạn dọc tuyến (bê tông, gạch dày, bờ đất) và UAV đã quét sạch hai bên sườn.
- Chỉ chọn `fire` khi đã nhận diện chắc chắn lính địch có vũ khí, không có dân thường hay đồng đội trong tầm bắn.

## Target Class Priorities (Heretic C 6-Class Schema)
- `soldier`: Primary hostile personnel alert class. Verify cover, distance, bearing, and movement direction; never advance across open ground without suppression or concealment.
- `military_vehicle`: High-threat armored or tactical vehicle. Individual/fireteam elements must NOT engage directly in open terrain; default to `hold`, break contact, seek hard cover, and use urban alleys or upper/subterranean terrain to mask from vehicle optics.
- `person`: Noncombatant / civilian class. NEVER classify as hostile or recommend `fire`; enforce ROE separation and hold fire if civilians are near a hostile target.
- `car`, `truck`, `motorcycle`: Civilian or light utility vehicles. Treat as potential mobile concealment (NOT reliable ballistic cover except engine block) and monitor for dismounting personnel.

### Khuyến nghị tác chiến chuẩn (Tiếng Việt)
- Phát hiện lính địch (`soldier`): kiểm tra vật che đỡ chắn đạn, không vượt bãi trống khi chưa có yểm trợ hoặc che khuất.
- Phát hiện xe quân sự/thiết giáp (`military_vehicle`): bộ binh đơn lẻ không đối đầu trực diện, chọn `hold` sau tường bê tông dày hoặc thoát ly (BD3) qua hẻm hẹp xe không vào được.
- Phát hiện dân thường (`person`): tuyệt đối cấm nổ súng, chọn `hold` và theo dõi tách biệt dân thường khỏi địch.
- Phát hiện xe tải/xe dân sự (`car`, `truck`): chỉ coi là vật che khuất di động (không chắn đạn trừ khoang máy), cảnh giác địch đổ quân từ xe.

## UAV Overwatch Coordination
- UAV aerial video reveals threats behind walls, around corners, and across rooftops before ground contact.
- Use UAV bearing and distance to avoid walking into ambushes or crossing intersections while hostile actors observe the street.
- Always distinguish **cover** (stops rounds: concrete, thick brick, earth) from **concealment** (hides silhouette only: foliage, drywall, car doors, wooden fences).

### Khuyến nghị tác chiến chuẩn (Tiếng Việt)
- Tận dụng góc nhìn UAV trên cao để phát hiện địch nấp sau tường, góc khuất hoặc mái nhà trước khi di chuyển.
- Luôn phân biệt rõ vật che đỡ chắn đạn (bê tông, tường gạch dày, bờ đất) với vật che khuất chỉ che mắt (tán cây, tường thạch cao, hàng rào gỗ, cửa xe).
