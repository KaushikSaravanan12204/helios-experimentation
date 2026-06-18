from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class FieldShape:
    types: frozenset[str]
    required: bool


@dataclass(frozen=True)
class Incompatibility:
    field: str
    kind: str
    detail: str


def load_schema(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def field_shapes(schema: dict) -> dict[str, FieldShape]:
    required = set(schema.get("required", []))
    shapes: dict[str, FieldShape] = {}
    for name, spec in schema.get("properties", {}).items():
        declared = spec.get("type", [])
        types = frozenset([declared] if isinstance(declared, str) else declared)
        shapes[name] = FieldShape(types=types, required=name in required)
    return shapes


def reader_can_consume(producer: dict, consumer: dict) -> list[Incompatibility]:
    producer_fields = field_shapes(producer)
    consumer_fields = field_shapes(consumer)
    problems: list[Incompatibility] = []
    for name, consumer_shape in consumer_fields.items():
        producer_shape = producer_fields.get(name)
        if consumer_shape.required and producer_shape is None:
            problems.append(Incompatibility(name, "missing_required_field", "consumer requires a field the producer never emits"))
            continue
        if consumer_shape.required and producer_shape is not None and not producer_shape.required:
            problems.append(Incompatibility(name, "required_tightened", "field is optional for the producer but required by the consumer"))
        if producer_shape is not None:
            lost = producer_shape.types - consumer_shape.types
            if lost:
                problems.append(Incompatibility(name, "type_narrowed", f"consumer rejects producer types {sorted(lost)}"))
    return problems


def check_backward(old: dict, new: dict) -> list[Incompatibility]:
    return reader_can_consume(producer=old, consumer=new)


def check_forward(old: dict, new: dict) -> list[Incompatibility]:
    return reader_can_consume(producer=new, consumer=old)


def check_full(old: dict, new: dict) -> list[Incompatibility]:
    seen: set[tuple[str, str, str]] = set()
    combined: list[Incompatibility] = []
    for problem in check_backward(old, new) + check_forward(old, new):
        key = (problem.field, problem.kind, problem.detail)
        if key not in seen:
            seen.add(key)
            combined.append(problem)
    return combined


MODES = {"backward": check_backward, "forward": check_forward, "full": check_full}


def is_compatible(old: dict, new: dict, mode: str = "backward") -> bool:
    return len(MODES[mode](old, new)) == 0
