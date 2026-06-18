from __future__ import annotations

import json

import pytest

from forge.cli import main


def test_generate_writes_manifest_and_prints_summary(tmp_path, capsys):
    out = tmp_path / "bronze"
    code = main(["generate", "--scale", "tiny", "--seed", "5", "--out", str(out)])
    assert code == 0

    printed = json.loads(capsys.readouterr().out)
    assert printed["total_rows"] > 0
    assert "clickstream_events" in printed["datasets"]
    assert (out / "_run_manifest.json").exists()


def test_generate_without_faults(tmp_path, capsys):
    out = tmp_path / "clean"
    code = main(["generate", "--scale", "tiny", "--out", str(out), "--no-faults"])
    assert code == 0
    manifest = json.loads((out / "_run_manifest.json").read_text(encoding="utf-8"))
    assert manifest["metadata"]["inject_faults"] is False


def test_generate_accepts_explicit_date_range(tmp_path, capsys):
    out = tmp_path / "dated"
    code = main([
        "generate", "--scale", "tiny", "--out", str(out),
        "--start", "2024-01-01", "--end", "2024-03-31", "--run-date", "2024-04-01",
    ])
    assert code == 0
    capsys.readouterr()
    manifest = json.loads((out / "_run_manifest.json").read_text(encoding="utf-8"))
    assert manifest["run_date"] == "2024-04-01"


def test_missing_subcommand_is_an_error():
    with pytest.raises(SystemExit):
        main([])
