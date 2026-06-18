from __future__ import annotations

from pathlib import Path

from xp import synthesize
from xp.analysis import analyze
from xp.config import ExperimentConfig
from xp.datasets import ExperimentDataset, UnitRecord
from xp.decision import Decision, decide
from xp.pipeline import synthetic_demo, write_outcome
from xp.stats import distributions as dist
from xp.stats import mixture_sprt, wald_sprt_bernoulli

CONFIG = ExperimentConfig.load(Path(__file__).resolve().parents[1] / "experiments" / "checkout_button_v3.json")

MEAN_CONFIG = ExperimentConfig.from_dict(
    {
        "experiment_id": "revenue_per_visit",
        "salt": "revenue_per_visit",
        "variants": [{"name": "control", "weight_bps": 5000}, {"name": "treatment", "weight_bps": 5000}],
        "primary_metric": {"name": "revenue", "kind": "mean", "value_column": "revenue"},
    }
)


def test_distribution_edge_cases():
    assert dist.chi2_sf(0.0, 1) == 1.0
    assert dist.norm_sf(0.0) == 0.5
    assert abs(dist.norm_ppf(0.975) - 1.959964) < 1e-4
    assert dist.regularized_gamma_p(1.0, 0.0) == 0.0
    assert dist.two_sided_p(0.0) == 1.0


def test_mixture_sprt_degenerate_variance_does_not_reject():
    result = mixture_sprt(0.0, 0.0, tau2=0.1)
    assert not result.reject


def test_mixture_sprt_handles_extreme_effect_without_overflow():
    result = mixture_sprt(1.0, 0.02, tau2=0.25)
    assert result.reject
    assert result.always_valid_p == 0.0


def test_wald_sprt_accepts_null_and_continues():
    assert wald_sprt_bernoulli([0] * 80, p_null=0.5, p_alt=0.8)["decision"] == "accept_null"
    assert wald_sprt_bernoulli([1, 0, 1, 0], p_null=0.5, p_alt=0.55)["decision"] == "continue"


def test_mean_metric_analysis_runs():
    dataset = synthesize(
        MEAN_CONFIG.experiment_id, seed=1, n=8000, weighted_variants=MEAN_CONFIG.weighted_variants(),
        base_rate=10.0, true_lift=0.1, covariate_strength=0.5, kind="mean",
    )
    report = analyze(dataset, MEAN_CONFIG)
    assert report.primary.kind == "mean"
    assert report.cuped is not None


def test_no_covariate_variation_skips_cuped():
    records = [UnitRecord(f"u{i}", "control" if i % 2 == 0 else "treatment", float(i % 2), 0.0) for i in range(2000)]
    dataset = ExperimentDataset(CONFIG.experiment_id, "proportion", records)
    report = analyze(dataset, CONFIG)
    assert report.cuped is None


def test_report_to_dict_includes_guardrails():
    primary = synthesize(
        CONFIG.experiment_id, seed=2, n=20000, weighted_variants=CONFIG.weighted_variants(),
        base_rate=0.12, true_lift=0.1, covariate_strength=0.6,
    )
    guardrail = ExperimentDataset(
        CONFIG.experiment_id, "mean",
        [UnitRecord(f"u{i}", "control" if i % 2 == 0 else "treatment", 10.0 if i % 2 == 0 else 9.0, 0.0) for i in range(4000)],
    )
    report = analyze(primary, CONFIG, {"revenue_per_unit": guardrail})
    payload = report.to_dict()
    assert payload["guardrails"]
    assert payload["guardrails"][0]["metric"] == "revenue_per_unit"


def test_decision_keeps_control_on_strong_negative_effect():
    outcome = synthetic_demo(CONFIG, seed=4, n=80000, base_rate=0.12, true_lift=-0.18)
    assert outcome.decision.decision == Decision.KEEP_CONTROL


def test_write_outcome_persists_json(tmp_path):
    outcome = synthetic_demo(CONFIG, seed=5, n=6000, base_rate=0.12, true_lift=0.1)
    path = write_outcome(outcome, tmp_path / "outcome.json")
    assert path.exists()
    assert "decision" in path.read_text(encoding="utf-8")
