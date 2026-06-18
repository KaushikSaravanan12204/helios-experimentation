from __future__ import annotations

import json
from pathlib import Path

import duckdb
import pytest

from xp.cli import main

CONFIG = str(Path(__file__).resolve().parents[1] / "experiments" / "checkout_button_v3.json")


def test_assign_prints_variant(capsys):
    assert main(["assign", "--config", CONFIG, "--unit", "C0001234"]) == 0
    assert capsys.readouterr().out.strip() in {"control", "treatment"}


def test_sample_size_prints_integer(capsys):
    assert main(["sample-size", "--base", "0.12", "--mde", "0.03"]) == 0
    assert int(capsys.readouterr().out.strip()) > 0


def test_demo_emits_decision_and_primary(capsys):
    assert main(["demo", "--config", CONFIG, "--seed", "7", "--n", "8000", "--lift", "0.12"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert "decision" in payload
    assert payload["primary"]["metric"] == "checkout_conversion"


def test_analyze_reads_from_warehouse(tmp_path, capsys):
    path = tmp_path / "wh.duckdb"
    connection = duckdb.connect(str(path))
    connection.execute("create schema gold")
    connection.execute(
        """
        create table gold.experiment_exposures as select * from (values
            ('checkout_button_v3', 'C1', 'control',   timestamp '2024-11-01 10:00:00', 'S1', true, 12.0),
            ('checkout_button_v3', 'C2', 'treatment', timestamp '2024-11-01 12:00:00', 'S2', true, 18.0),
            ('checkout_button_v3', 'C3', 'control',   timestamp '2024-11-02 12:00:00', 'S3', false, 0.0),
            ('checkout_button_v3', 'C4', 'treatment', timestamp '2024-11-03 12:00:00', 'S4', false, 0.0)
        ) as v(experiment_id, unit_id, variant, exposed_at, session_id, converted, revenue)
        """
    )
    connection.execute("create table gold.fct_orders as select * from (values ('O1','C1', timestamp '2024-10-01 00:00:00', 9.0)) as v(order_id, customer_id, ordered_at, net_amount)")
    connection.close()

    assert main(["analyze", "--config", CONFIG, "--warehouse", str(path)]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["decision"]["experiment_id"] == "checkout_button_v3"


def test_no_subcommand_errors():
    with pytest.raises(SystemExit):
        main([])
