from __future__ import annotations

import pytest

from forge import GenerationConfig, HeliosGenerator, schema


@pytest.fixture(scope="module")
def clean_datasets():
    config = GenerationConfig(seed=4242, scale="small", inject_faults=False)
    return HeliosGenerator(config).generate()


@pytest.fixture(scope="module")
def faulty_datasets():
    config = GenerationConfig(seed=4242, scale="small", inject_faults=True, fault_multiplier=1.0)
    return HeliosGenerator(config).generate()


def test_clean_run_satisfies_declared_schema(clean_datasets):
    for dataset in schema.ALL_DATASETS:
        rows = clean_datasets[dataset.name]
        for row in rows:
            problems = schema.validate_row(dataset, row)
            assert not problems, f"{dataset.name}: {problems} in {row}"


def test_order_items_reference_existing_orders(clean_datasets):
    order_ids = {row["order_id"] for row in clean_datasets["orders"]}
    for item in clean_datasets["order_items"]:
        assert item["order_id"] in order_ids


def test_order_items_reference_existing_products(clean_datasets):
    product_ids = {row["product_id"] for row in clean_datasets["products"]}
    for item in clean_datasets["order_items"]:
        assert item["product_id"] in product_ids


def test_clean_run_has_no_duplicate_event_ids(clean_datasets):
    ids = [row["event_id"] for row in clean_datasets["clickstream_events"]]
    assert len(ids) == len(set(ids))


def test_order_totals_are_internally_consistent(clean_datasets):
    by_order: dict[str, float] = {}
    for item in clean_datasets["order_items"]:
        by_order[item["order_id"]] = round(by_order.get(item["order_id"], 0.0) + item["line_amount"], 2)
    for order in clean_datasets["orders"]:
        assert by_order.get(order["order_id"], 0.0) == pytest.approx(order["gross_amount"], abs=0.05)
        assert order["net_amount"] == pytest.approx(order["gross_amount"] - order["discount_amount"] + order["tax_amount"], abs=0.02)


def test_fault_injection_creates_detectable_violations(faulty_datasets):
    events = faulty_datasets["clickstream_events"]
    ids = [row["event_id"] for row in events]
    duplicate_ids = len(ids) - len(set(ids))
    malformed = sum(1 for row in events if row["event_type"] is None or (row["value"] is not None and row["value"] < 0))
    assert duplicate_ids > 0
    assert malformed > 0


def test_experiment_exposures_reference_known_experiments(clean_datasets):
    allowed = set(GenerationConfig().experiments)
    for exposure in clean_datasets["experiment_exposures"]:
        assert exposure["experiment_id"] in allowed
        assert exposure["variant"] in ("control", "treatment")


def test_treatment_outperforms_control_on_conversion(clean_datasets):
    exposures = clean_datasets["experiment_exposures"]
    arms = {"control": [0, 0], "treatment": [0, 0]}
    for exposure in exposures:
        arm = arms[exposure["variant"]]
        arm[0] += 1
        arm[1] += 1 if exposure["converted"] else 0
    control_rate = arms["control"][1] / max(1, arms["control"][0])
    treatment_rate = arms["treatment"][1] / max(1, arms["treatment"][0])
    assert treatment_rate >= control_rate
