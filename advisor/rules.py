"""Rules engine CQB — luật cứng trong CODE, LLM chỉ gọi tool.

Validate plan TRƯỚC khi hiển thị. Sai 1 luật = plan bị loại (không hiện).
Ưu tiên dùng `scene["facts"]` (dữ liệu thật từ YOLO+Tracker+GPS), fallback về
`scene["actors"]` cho các bài test độc lập không có YOLO.
"""
from dataclasses import dataclass

NON_HOSTILE_ONLY = {"person", "civilian", "ally", "friend"}


@dataclass
class RuleResult:
    ok: bool
    rule: str
    reason: str


def rule_no_fire_without_identification(plan, scene):
    """R1: Không bao giờ đề xuất bắn khi chưa xác định mục tiêu thù địch (hoặc chỉ có dân thường)."""
    if plan.get("action") != "fire":
        return RuleResult(True, "R1", "")
    facts = scene.get("facts")
    if isinstance(facts, dict) and facts.get("total_detections", 0) > 0:
        if not facts.get("has_hostile"):
            return RuleResult(False, "R1", "bắn khi không có mục tiêu thù địch xác định")
        return RuleResult(True, "R1", "")
    actors = [str(a).lower() for a in scene.get("actors", [])]
    hostiles = [a for a in actors if a not in NON_HOSTILE_ONLY]
    if not hostiles:
        return RuleResult(False, "R1", "bắn khi chưa có actor thù địch xác định")
    return RuleResult(True, "R1", "")


def rule_friendly_fire(plan, scene):
    """R2: Kiểm tra friendly fire — có đồng đội GPS (<50m) hoặc actor ally <50m thì cấm bắn."""
    if plan.get("action") != "fire":
        return RuleResult(True, "R2", "")
    facts = scene.get("facts")
    if isinstance(facts, dict) and facts.get("has_friendly_near_50m"):
        return RuleResult(False, "R2", "friendly fire: đồng đội GPS < 50m")
    allies = [str(a).lower() for a in scene.get("actors", []) if str(a).lower() in ("ally", "friend")]
    if allies and plan.get("dist_m", 999) < 50:
        return RuleResult(False, "R2", "friendly fire: ally < 50m")
    return RuleResult(True, "R2", "")


def rule_cover_before_move(plan, scene):
    """R3: Di chuyển chỉ sau khi có cover (tính năng đô thị)."""
    if plan.get("action") == "advance" and not plan.get("cover"):
        return RuleResult(False, "R3", "advance không cover")
    return RuleResult(True, "R3", "")


RULES = [rule_no_fire_without_identification, rule_friendly_fire, rule_cover_before_move]


def validate_plan(plan, scene):
    """Trả (ok, list[RuleResult]). ok=True khi qua hết rule."""
    results = [r(plan, scene) for r in RULES]
    return all(r.ok for r in results), results
