from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class MetricEstimate:
    metric: str
    kind: str
    control_n: int
    treatment_n: int
    control_mean: float
    treatment_mean: float
    absolute_effect: float
    relative_effect: float
    std_error: float
    z: float
    p_value: float
    ci_low: float
    ci_high: float
    alpha: float

    @property
    def significant(self) -> bool:
        return self.p_value < self.alpha

    def to_dict(self) -> dict:
        return {
            "metric": self.metric,
            "kind": self.kind,
            "control_n": self.control_n,
            "treatment_n": self.treatment_n,
            "control_mean": self.control_mean,
            "treatment_mean": self.treatment_mean,
            "absolute_effect": self.absolute_effect,
            "relative_effect": self.relative_effect,
            "std_error": self.std_error,
            "z": self.z,
            "p_value": self.p_value,
            "ci_low": self.ci_low,
            "ci_high": self.ci_high,
            "alpha": self.alpha,
            "significant": self.significant,
        }


@dataclass(frozen=True)
class SequentialResult:
    always_valid_p: float
    reject: bool
    effect: float
    ci_low: float
    ci_high: float
    tau2: float

    def to_dict(self) -> dict:
        return {
            "always_valid_p": self.always_valid_p,
            "reject": self.reject,
            "effect": self.effect,
            "ci_low": self.ci_low,
            "ci_high": self.ci_high,
            "tau2": self.tau2,
        }


@dataclass(frozen=True)
class CupedResult:
    theta: float
    variance_reduction: float
    adjusted: MetricEstimate

    def to_dict(self) -> dict:
        return {"theta": self.theta, "variance_reduction": self.variance_reduction, "adjusted": self.adjusted.to_dict()}


@dataclass(frozen=True)
class SrmResult:
    chi_square: float
    p_value: float
    healthy: bool
    counts: dict[str, int]
    expected: dict[str, float]

    def to_dict(self) -> dict:
        return {
            "chi_square": self.chi_square,
            "p_value": self.p_value,
            "healthy": self.healthy,
            "counts": self.counts,
            "expected": self.expected,
        }


@dataclass(frozen=True)
class GuardrailResult:
    metric: str
    control_mean: float
    treatment_mean: float
    relative_change: float
    threshold: float
    regressed: bool

    def to_dict(self) -> dict:
        return {
            "metric": self.metric,
            "control_mean": self.control_mean,
            "treatment_mean": self.treatment_mean,
            "relative_change": self.relative_change,
            "threshold": self.threshold,
            "regressed": self.regressed,
        }


@dataclass(frozen=True)
class AnalysisReport:
    experiment_id: str
    primary: MetricEstimate
    sequential: SequentialResult
    srm: SrmResult
    cuped: CupedResult | None = None
    guardrails: tuple[GuardrailResult, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict:
        return {
            "experiment_id": self.experiment_id,
            "primary": self.primary.to_dict(),
            "sequential": self.sequential.to_dict(),
            "srm": self.srm.to_dict(),
            "cuped": self.cuped.to_dict() if self.cuped else None,
            "guardrails": [guardrail.to_dict() for guardrail in self.guardrails],
        }
