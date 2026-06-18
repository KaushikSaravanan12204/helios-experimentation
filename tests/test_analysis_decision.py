from __future__ import annotations

from pathlib import Path

import pytest

from xp import synthesize
from xp.analysis import analyze
from xp.config import ExperimentConfig
from xp.datasets import ExperimentDataset, UnitRecord, drop_variant_fraction
from xp.decision import Decision, decide
from xp.pipeline import synthetic_demo

CONFIG_PATH = Path(__file__).resolve().parents[1] / "experiments" / "checkout_button_v3.json"


@pytest.fixture(scope="module")
def config() -> ExperimentConfig:
    return ExperimentConfig.load(CONFIG_PATH)


def _mean_dataset(experiment_id: str, control_value: float, treatment_value: float, n: int = 4000) -> ExperimentDataset:
    records = []
    for index in range(n):
        variant = "control" if index % 2 == 0 else "treatment"
        records.append(UnitRecord(f"u{index}", variant, control_value if variant == "control" else treatment_value, 0.0))
    return ExperimentDataset(experiment_id, "mean", records)


def test_strong_lift_promotes_treatment(config):
    outcome = synthetic_demo(config, seed=7, n=40000, base_rate=0.12, true_lift=0.1)
    assert outcome.decision.decision == Decision.PROMOTE_TREATMENT
    assert outcome.report.srm.healthy
    assert outcome.report.cuped is not None
    assert not outcome.decision.underpowered


def test_zero_lift_does_not_promote(config):
    outcome = synthetic_demo(config, seed=11, n=40000, base_rate=0.12, true_lift=0.0)
    assert outcome.decision.decision == Decision.CONTINUE
    assert not outcome.report.sequential.reject


def test_sample_ratio_mismatch_halts(config):
    dataset = synthesize(
        config.experiment_id, seed=3, n=40000, weighted_variants=config.weighted_variants(),
        base_rate=0.12, true_lift=0.08, covariate_strength=0.6,
    )
    corrupted = drop_variant_fraction(dataset, "treatment", 0.1, seed=1)
    report = analyze(corrupted, config)
    assert not report.srm.healthy
    assert decide(report, config).decision == Decision.HALT_SRM


def test_guardrail_regression_halts(config):
    primary = synthesize(
        config.experiment_id, seed=5, n=40000, weighted_variants=config.weighted_variants(),
        base_rate=0.12, true_lift=0.1, covariate_strength=0.6,
    )
    regressing = _mean_dataset(config.experiment_id, control_value=10.0, treatment_value=9.5)
    report = analyze(primary, config, {"revenue_per_unit": regressing})
    decision = decide(report, config)
    assert report.guardrails[0].regressed
    assert decision.decision == Decision.HALT_GUARDRAIL


def test_underpowered_small_sample_continues(config):
    outcome = synthetic_demo(config, seed=9, n=600, base_rate=0.12, true_lift=0.08)
    assert outcome.decision.underpowered
