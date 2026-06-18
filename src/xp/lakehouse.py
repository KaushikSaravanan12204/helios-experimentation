from __future__ import annotations

from pathlib import Path

import duckdb

from .config import ExperimentConfig
from .datasets import ExperimentDataset, UnitRecord

_UNIT_QUERY = """
with exposures as (
    select
        unit_id,
        variant,
        exposed_at,
        case when converted then 1.0 else 0.0 end as converted,
        revenue
    from gold.experiment_exposures
    where experiment_id = ?
),
ranked as (
    select *, row_number() over (partition by unit_id order by exposed_at) as rn
    from exposures
),
per_unit as (
    select
        unit_id,
        max(variant) filter (where rn = 1) as variant,
        min(exposed_at) as first_exposed,
        max(converted) as converted,
        sum(revenue) as revenue
    from ranked
    group by unit_id
)
select
    per_unit.unit_id,
    per_unit.variant,
    per_unit.converted,
    per_unit.revenue,
    coalesce(sum(orders.net_amount), 0.0) as pre_spend
from per_unit
left join gold.fct_orders orders
    on orders.customer_id = per_unit.unit_id
    and orders.ordered_at < per_unit.first_exposed
group by 1, 2, 3, 4
"""


def _fetch(warehouse_path: str | Path, experiment_id: str) -> list[tuple]:
    connection = duckdb.connect(str(warehouse_path), read_only=True)
    try:
        return connection.execute(_UNIT_QUERY, [experiment_id]).fetchall()
    finally:
        connection.close()


def _dataset(experiment_id: str, kind: str, rows: list[tuple], value_index: int) -> ExperimentDataset:
    records = [
        UnitRecord(unit_id=row[0], variant=row[1], value=float(row[value_index]), covariate=float(row[4]))
        for row in rows
    ]
    return ExperimentDataset(experiment_id=experiment_id, kind=kind, records=records)


_COLUMN_INDEX = {"converted": 2, "revenue": 3}


def load(warehouse_path: str | Path, config: ExperimentConfig) -> tuple[ExperimentDataset, dict[str, ExperimentDataset]]:
    rows = _fetch(warehouse_path, config.experiment_id)
    primary_index = _COLUMN_INDEX[config.primary_metric.value_column]
    primary = _dataset(config.experiment_id, config.primary_metric.kind, rows, primary_index)

    guardrails: dict[str, ExperimentDataset] = {}
    for guardrail in config.guardrails:
        index = _COLUMN_INDEX.get(guardrail.value_column)
        if index is None:
            continue
        guardrails[guardrail.metric] = _dataset(config.experiment_id, "mean", rows, index)
    return primary, guardrails
