from __future__ import annotations

from pathlib import Path

from registry import check_backward, check_forward, check_full, is_compatible, load_schema

SCHEMA_DIR = Path(__file__).resolve().parents[1] / "schemas"


def _click(version: str) -> dict:
    return load_schema(SCHEMA_DIR / f"clickstream_event.{version}.schema.json")


def test_adding_optional_field_is_backward_compatible():
    assert is_compatible(_click("v1"), _click("v2"), mode="backward")
    assert check_backward(_click("v1"), _click("v2")) == []


def test_adding_required_field_breaks_backward():
    old = {"type": "object", "required": ["a"], "properties": {"a": {"type": "string"}}}
    new = {"type": "object", "required": ["a", "b"], "properties": {"a": {"type": "string"}, "b": {"type": "string"}}}
    problems = check_backward(old, new)
    assert any(p.kind == "missing_required_field" and p.field == "b" for p in problems)
    assert not is_compatible(old, new, mode="backward")


def test_narrowing_type_breaks_backward():
    old = {"type": "object", "properties": {"value": {"type": ["number", "null"]}}}
    new = {"type": "object", "properties": {"value": {"type": "number"}}}
    problems = check_backward(old, new)
    assert any(p.kind == "type_narrowed" and p.field == "value" for p in problems)


def test_removing_required_field_breaks_forward():
    old = {"type": "object", "required": ["a", "b"], "properties": {"a": {"type": "string"}, "b": {"type": "string"}}}
    new = {"type": "object", "required": ["a"], "properties": {"a": {"type": "string"}}}
    forward = check_forward(old, new)
    assert any(p.field == "b" for p in forward)


def test_full_compatibility_is_union_of_directions():
    old = {"type": "object", "required": ["a"], "properties": {"a": {"type": "string"}}}
    new = {"type": "object", "required": ["a", "c"], "properties": {"a": {"type": "string"}, "c": {"type": "integer"}}}
    full = check_full(old, new)
    assert len(full) >= 1
