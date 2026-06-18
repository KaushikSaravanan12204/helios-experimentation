from __future__ import annotations

from pathlib import Path

import pytest

from xp.config import ExperimentConfig, Registry

EXPERIMENTS_DIR = Path(__file__).resolve().parents[1] / "experiments"


def test_registry_loads_all_experiments():
    registry = Registry(EXPERIMENTS_DIR)
    experiments = registry.experiments()
    assert "checkout_button_v3" in experiments
    assert "recommendation_rerank" in experiments


def test_registry_get_returns_single_config():
    config = Registry(EXPERIMENTS_DIR).get("checkout_button_v3")
    assert config.experiment_id == "checkout_button_v3"
    assert config.assign("C0001234") in {"control", "treatment"}


def test_weights_must_sum_to_full_allocation():
    payload = {
        "experiment_id": "broken",
        "salt": "broken",
        "variants": [{"name": "control", "weight_bps": 4000}, {"name": "treatment", "weight_bps": 5000}],
        "primary_metric": {"name": "m", "kind": "proportion", "value_column": "converted"},
    }
    with pytest.raises(ValueError):
        ExperimentConfig.from_dict(payload)


def test_unknown_metric_kind_rejected():
    payload = {
        "experiment_id": "broken",
        "salt": "broken",
        "variants": [{"name": "control", "weight_bps": 5000}, {"name": "treatment", "weight_bps": 5000}],
        "primary_metric": {"name": "m", "kind": "ratio", "value_column": "converted"},
    }
    with pytest.raises(ValueError):
        ExperimentConfig.from_dict(payload)
