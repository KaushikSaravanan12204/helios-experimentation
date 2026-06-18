from __future__ import annotations

import json
from pathlib import Path

from registry.cli import main

SCHEMA_DIR = Path(__file__).resolve().parents[1] / "schemas"


def test_compatible_pair_returns_zero(capsys):
    code = main([
        "--old", str(SCHEMA_DIR / "clickstream_event.v1.schema.json"),
        "--new", str(SCHEMA_DIR / "clickstream_event.v2.schema.json"),
        "--mode", "backward",
    ])
    assert code == 0
    assert "compatible" in capsys.readouterr().out


def test_breaking_pair_returns_nonzero(tmp_path, capsys):
    old = tmp_path / "old.json"
    new = tmp_path / "new.json"
    old.write_text(json.dumps({"type": "object", "required": ["a"], "properties": {"a": {"type": "string"}}}), encoding="utf-8")
    new.write_text(json.dumps({"type": "object", "required": ["a", "b"], "properties": {"a": {"type": "string"}, "b": {"type": "string"}}}), encoding="utf-8")

    code = main(["--old", str(old), "--new", str(new), "--mode", "backward"])
    assert code == 1
    assert "missing_required_field" in capsys.readouterr().out
