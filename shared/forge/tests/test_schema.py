from __future__ import annotations

import pytest

from forge import schema


def _exemplar(dataset: schema.Dataset) -> dict:
    sample = {}
    for field in dataset.fields:
        if field.kind is str:
            sample[field.name] = "x"
        elif field.kind is int:
            sample[field.name] = 1
        elif field.kind is float:
            sample[field.name] = 1.0
        else:
            sample[field.name] = True
    return sample


def test_clean_exemplar_passes():
    assert schema.validate_row(schema.ORDERS, _exemplar(schema.ORDERS)) == []


def test_missing_field_is_reported():
    row = _exemplar(schema.ORDERS)
    del row["order_id"]
    assert "missing:order_id" in schema.validate_row(schema.ORDERS, row)


def test_null_in_required_field_is_reported():
    row = _exemplar(schema.ORDERS)
    row["order_id"] = None
    assert "null:order_id" in schema.validate_row(schema.ORDERS, row)


def test_null_in_nullable_field_is_allowed():
    row = _exemplar(schema.SESSIONS)
    row["customer_id"] = None
    assert schema.validate_row(schema.SESSIONS, row) == []


def test_type_mismatch_is_reported():
    row = _exemplar(schema.ORDERS)
    row["gross_amount"] = "not-a-number"
    assert "type:gross_amount" in schema.validate_row(schema.ORDERS, row)


def test_int_is_accepted_where_float_expected():
    row = _exemplar(schema.ORDERS)
    row["gross_amount"] = 7
    assert "type:gross_amount" not in schema.validate_row(schema.ORDERS, row)


def test_dataset_field_lookup_and_missing():
    assert schema.ORDERS.field("order_id").name == "order_id"
    assert schema.ORDERS.columns[0] == "order_id"
    with pytest.raises(KeyError):
        schema.ORDERS.field("does_not_exist")
