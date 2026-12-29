"""Rules engine CQB — luật cứng trong CODE, LLM chỉ gọi tool.

Validate plan TRƯỚC khi hiển thị. Sai 1 luật = plan bị loại (không hiện).
"""
from dataclasses import dataclass


@dataclass
class RuleResult:
    ok: bool
    rule: str
    reason: str


def rule_no_fire_without_identification(plan, scene):
    """'Không bao giờ đề xuất bắn khi chưa xác định mục tiêu'."""
    if plan.get("action") == "fire" and not scene.get("actors"):
        return RuleResult(False, "R1", "bắn khi chưa có actor xác định")
    return RuleResult(True, "R1", "")


def rule_friendly_fire(plan, scene):
    """'Phải kiểm tra friendly fire' — có ally trong 50m thì cấm bắn."""
    allies = [a for a in scene.get("actors", []) if a in ("ally", "friend")]
    if plan.get("action") == "fire" and allies and plan.get("dist_m", 999) < 50:
        return RuleResult(False, "R2", "friendly fire: ally < 50m")
    return RuleResult(True, "R2", "")


def rule_cover_before_move(plan, scene):
    """Di chuyển chỉ sau khi có cover (tính năng đô thị)."""
    if plan.get("action") == "advance" and not plan.get("cover"):
        return RuleResult(False, "R3", "advance không cover")
    return RuleResult(True, "R3", "")


RULES = [rule_no_fire_without_identification, rule_friendly_fire, rule_cover_before_move]


def validate_plan(plan, scene):
    """Trả (ok, list[RuleResult]). ok=True khi qua hết rule."""
    results = [r(plan, scene) for r in RULES]
    return all(r.ok for r in results), results
