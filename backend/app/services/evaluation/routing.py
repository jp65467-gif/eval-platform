from __future__ import annotations

from app.schemas.evaluation import LLMJudgeResult, RoutingDecision


class RoutingService:
    def route(
        self,
        *,
        result: LLMJudgeResult,
        criterion_objectives: dict[str, bool],
        min_llm_confidence: float = 0.85,
        blind_control_rate: float = 0.1,
    ) -> RoutingDecision:
        reasons: list[str] = []
        route_to_human = False
        criterion_modes: dict[str, str] = {}

        if result.overall_confidence < min_llm_confidence:
            route_to_human = True
            reasons.append("low_confidence")

        for criterion in result.criteria:
            objective = criterion_objectives.get(criterion.criterion_name, False)
            if criterion.failed:
                route_to_human = True
                reasons.append(f"criterion_failed:{criterion.criterion_name}")
            if objective and criterion.confidence >= min_llm_confidence:
                criterion_modes[criterion.criterion_name] = "pre_fill"
            elif criterion.confidence < min_llm_confidence:
                criterion_modes[criterion.criterion_name] = "blind"
            else:
                criterion_modes[criterion.criterion_name] = "commit_first"

        if blind_control_rate > 0:
            reasons.append("blind_control_enabled")

        tier = "premium" if any(not criterion_objectives.get(c.criterion_name, False) for c in result.criteria) else "standard"
        return RoutingDecision(
            route_to_human=route_to_human,
            human_review_tier=tier,
            routing_reasons=sorted(set(reasons)),
            criterion_modes=criterion_modes,
        )
