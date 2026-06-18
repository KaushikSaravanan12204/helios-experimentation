from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .config import ExperimentConfig
from .stats import AnalysisReport


class Decision(str, Enum):
    PROMOTE_TREATMENT = "promote_treatment"
    KEEP_CONTROL = "keep_control"
    CONTINUE = "continue"
    HALT_SRM = "halt_sample_ratio_mismatch"
    HALT_GUARDRAIL = "halt_guardrail_regression"


@dataclass(frozen=True)
class DecisionResult:
    experiment_id: str
    decision: Decision
    reason: str
    effect: float
    always_valid_p: float
    underpowered: bool

    def to_dict(self) -> dict:
        return {
            "experiment_id": self.experiment_id,
            "decision": self.decision.value,
            "reason": self.reason,
            "effect": self.effect,
            "always_valid_p": self.always_valid_p,
            "underpowered": self.underpowered,
        }


def decide(report: AnalysisReport, config: ExperimentConfig) -> DecisionResult:
    sequential = report.sequential
    effect = sequential.effect
    underpowered = min(report.primary.control_n, report.primary.treatment_n) < config.min_sample_per_arm

    if not report.srm.healthy:
        return DecisionResult(
            config.experiment_id, Decision.HALT_SRM,
            f"sample ratio mismatch p={report.srm.p_value:.2e}", effect, sequential.always_valid_p, underpowered,
        )

    breached = [guardrail for guardrail in report.guardrails if guardrail.regressed]
    if breached:
        names = ", ".join(guardrail.metric for guardrail in breached)
        return DecisionResult(
            config.experiment_id, Decision.HALT_GUARDRAIL,
            f"guardrail regression on {names}", effect, sequential.always_valid_p, underpowered,
        )

    if sequential.reject and effect > 0:
        return DecisionResult(
            config.experiment_id, Decision.PROMOTE_TREATMENT,
            f"treatment wins with always-valid p={sequential.always_valid_p:.4f}", effect, sequential.always_valid_p, underpowered,
        )
    if sequential.reject and effect < 0:
        return DecisionResult(
            config.experiment_id, Decision.KEEP_CONTROL,
            f"treatment regresses with always-valid p={sequential.always_valid_p:.4f}", effect, sequential.always_valid_p, underpowered,
        )

    return DecisionResult(
        config.experiment_id, Decision.CONTINUE,
        "insufficient evidence to stop", effect, sequential.always_valid_p, underpowered,
    )
