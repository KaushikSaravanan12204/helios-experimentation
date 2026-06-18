from __future__ import annotations

import duckdb
import pytest

from xp.config import ExperimentConfig
from xp.lakehouse import load

CONFIG = ExperimentConfig.from_dict(
    {
        "experiment_id": "exp",
        "salt": "exp",
        "variants": [{"name": "control", "weight_bps": 5000}, {"name": "treatment", "weight_bps": 5000}],
        "primary_metric": {"name": "conv", "kind": "proportion", "value_column": "converted"},
        "guardrails": [{"metric": "revenue_per_unit", "value_column": "revenue", "max_relative_regression": 0.02}],
    }
)


@pytest.fixture()
def warehouse(tmp_path):
    path = tmp_path / "wh.duckdb"
    connection = duckdb.connect(str(path))
    connection.execute("create schema gold")
    connection.execute(
        """
        create table gold.experiment_exposures as select * from (values
            ('exp', 'C1', 'control',   timestamp '2024-11-01 10:00:00', 'S1', false, 0.0),
            ('exp', 'C1', 'control',   timestamp '2024-11-02 10:00:00', 'S2', true, 30.0),
            ('exp', 'C2', 'treatment', timestamp '2024-11-01 12:00:00', 'S3', true, 25.0),
            ('exp', 'C3', 'treatment', timestamp '2024-11-03 12:00:00', 'S4', false, 0.0)
        ) as v(experiment_id, unit_id, variant, exposed_at, session_id, converted, revenue)
        """
    )
    connection.execute(
        """
        create table gold.fct_orders as select * from (values
            ('O1', 'C1', timestamp '2024-10-01 00:00:00', 40.0),
            ('O2', 'C2', timestamp '2024-10-15 00:00:00', 60.0)
        ) as v(order_id, customer_id, ordered_at, net_amount)
        """
    )
    connection.close()
    return path


def test_reader_dedupes_per_unit_and_attaches_covariate(warehouse):
    primary, guardrails = load(warehouse, CONFIG)
    by_unit = {record.unit_id: record for record in primary.records}

    assert len(primary.records) == 3
    assert by_unit["C1"].value == 1.0
    assert by_unit["C1"].covariate == 40.0
    assert by_unit["C2"].covariate == 60.0
    assert by_unit["C3"].covariate == 0.0
    assert "revenue_per_unit" in guardrails


def test_guardrail_dataset_carries_revenue(warehouse):
    _, guardrails = load(warehouse, CONFIG)
    revenue = {record.unit_id: record.value for record in guardrails["revenue_per_unit"].records}
    assert revenue["C1"] == 30.0
    assert revenue["C2"] == 25.0
