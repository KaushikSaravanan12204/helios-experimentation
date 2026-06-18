from __future__ import annotations

from datetime import date

from forge import GenerationConfig, HeliosGenerator, serialize_rows


def _fingerprint(config: GenerationConfig) -> dict[str, str]:
    datasets = HeliosGenerator(config).generate()
    return {name: serialize_rows(rows) for name, rows in datasets.items()}


def test_identical_seed_produces_identical_bytes():
    config = GenerationConfig(seed=2024, scale="tiny")
    first = _fingerprint(config)
    second = _fingerprint(config)
    assert first == second


def test_different_seed_changes_output():
    base = _fingerprint(GenerationConfig(seed=1, scale="tiny"))
    other = _fingerprint(GenerationConfig(seed=2, scale="tiny"))
    assert base["clickstream_events"] != other["clickstream_events"]


def test_scale_monotonic_in_customers():
    tiny = HeliosGenerator(GenerationConfig(seed=7, scale="tiny")).generate()
    small = HeliosGenerator(GenerationConfig(seed=7, scale="small")).generate()
    assert len({row["customer_id"] for row in small["customers"]}) > len({row["customer_id"] for row in tiny["customers"]})


def test_run_date_does_not_alter_event_payload():
    left = HeliosGenerator(GenerationConfig(seed=9, scale="tiny", run_date=date(2025, 1, 1))).generate()
    right = HeliosGenerator(GenerationConfig(seed=9, scale="tiny", run_date=date(2025, 6, 1))).generate()
    assert serialize_rows(left["orders"]) == serialize_rows(right["orders"])
