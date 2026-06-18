from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from . import lakehouse
from .analysis import analyze
from .config import ExperimentConfig
from .datasets import ExperimentDataset, synthesize
from .decision import DecisionResult, decide
from .stats import AnalysisReport


@dataclass(frozen=True)
class ExperimentOutcome:
    report: AnalysisReport
    decision: DecisionResult

    def to_dict(self) -> dict:
        return {"report": self.report.to_dict(), "decision": self.decision.to_dict()}


def evaluate(dataset: ExperimentDataset, config: ExperimentConfig, guardrail_data: dict[str, ExperimentDataset] | None = None) -> ExperimentOutcome:
    report = analyze(dataset, config, guardrail_data)
    return ExperimentOutcome(report=report, decision=decide(report, config))


def evaluate_from_lakehouse(warehouse_path: str | Path, config: ExperimentConfig) -> ExperimentOutcome:
    primary, guardrails = lakehouse.load(warehouse_path, config)
    return evaluate(primary, config, guardrails)


def synthetic_demo(
    config: ExperimentConfig,
    seed: int = 7,
    n: int = 40000,
    base_rate: float = 0.12,
    true_lift: float = 0.08,
    covariate_strength: float = 0.6,
) -> ExperimentOutcome:
    dataset = synthesize(
        experiment_id=config.experiment_id,
        seed=seed,
        n=n,
        weighted_variants=config.weighted_variants(),
        base_rate=base_rate,
        true_lift=true_lift,
        covariate_strength=covariate_strength,
        kind=config.primary_metric.kind,
        treatment_variant=config.treatment_variant,
    )
    return evaluate(dataset, config)


def write_outcome(outcome: ExperimentOutcome, path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(outcome.to_dict(), indent=2, default=str), encoding="utf-8")
    return target
