from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Field:
    name: str
    kind: type
    nullable: bool = False


@dataclass(frozen=True)
class Dataset:
    name: str
    grain: str
    fields: tuple[Field, ...]

    @property
    def columns(self) -> tuple[str, ...]:
        return tuple(field.name for field in self.fields)

    def field(self, name: str) -> Field:
        for candidate in self.fields:
            if candidate.name == name:
                return candidate
        raise KeyError(name)


PRODUCTS = Dataset(
    "products",
    "product_id",
    (
        Field("product_id", str),
        Field("name", str),
        Field("category", str),
        Field("brand", str),
        Field("base_price", float),
        Field("active", bool),
    ),
)

CAMPAIGNS = Dataset(
    "campaigns",
    "campaign_id",
    (
        Field("campaign_id", str),
        Field("channel", str),
        Field("name", str),
        Field("daily_budget", float),
        Field("start_date", str),
        Field("end_date", str),
    ),
)

CUSTOMERS = Dataset(
    "customers",
    "customer_id + valid_from",
    (
        Field("customer_id", str),
        Field("valid_from", str),
        Field("version", int),
        Field("country", str),
        Field("region", str),
        Field("city", str),
        Field("acquisition_channel", str),
        Field("loyalty_tier", str),
        Field("segment", str),
        Field("email", str),
        Field("is_guest", bool),
    ),
)

SESSIONS = Dataset(
    "sessions",
    "session_id",
    (
        Field("session_id", str),
        Field("customer_id", str, nullable=True),
        Field("anonymous_id", str),
        Field("started_at", str),
        Field("ended_at", str),
        Field("device", str),
        Field("country", str),
        Field("channel", str),
        Field("landing_page", str),
        Field("event_count", int),
        Field("converted", bool),
    ),
)

CLICKSTREAM_EVENTS = Dataset(
    "clickstream_events",
    "event_id",
    (
        Field("event_id", str),
        Field("session_id", str),
        Field("customer_id", str, nullable=True),
        Field("anonymous_id", str),
        Field("event_at", str, nullable=True),
        Field("ingested_at", str),
        Field("event_type", str, nullable=True),
        Field("page", str),
        Field("product_id", str, nullable=True),
        Field("search_term", str, nullable=True),
        Field("value", float, nullable=True),
        Field("experiment_id", str, nullable=True),
        Field("variant", str, nullable=True),
    ),
)

ORDERS = Dataset(
    "orders",
    "order_id",
    (
        Field("order_id", str),
        Field("customer_id", str),
        Field("session_id", str, nullable=True),
        Field("ordered_at", str),
        Field("status", str),
        Field("channel", str),
        Field("country", str),
        Field("currency", str),
        Field("gross_amount", float),
        Field("discount_amount", float),
        Field("tax_amount", float),
        Field("net_amount", float),
        Field("payment_method", str),
        Field("item_count", int),
    ),
)

ORDER_ITEMS = Dataset(
    "order_items",
    "order_item_id",
    (
        Field("order_item_id", str),
        Field("order_id", str),
        Field("product_id", str),
        Field("category", str),
        Field("quantity", int),
        Field("unit_price", float),
        Field("line_amount", float),
    ),
)

MARKETING_TOUCHES = Dataset(
    "marketing_touches",
    "touch_id",
    (
        Field("touch_id", str),
        Field("customer_id", str, nullable=True),
        Field("anonymous_id", str),
        Field("touched_at", str),
        Field("channel", str),
        Field("campaign_id", str),
        Field("cost", float),
        Field("position", int),
        Field("converting_order_id", str, nullable=True),
    ),
)

EXPERIMENT_EXPOSURES = Dataset(
    "experiment_exposures",
    "exposure_id",
    (
        Field("exposure_id", str),
        Field("experiment_id", str),
        Field("unit_id", str),
        Field("variant", str),
        Field("exposed_at", str),
        Field("session_id", str),
        Field("converted", bool),
        Field("revenue", float),
    ),
)

ALL_DATASETS = (
    PRODUCTS,
    CAMPAIGNS,
    CUSTOMERS,
    SESSIONS,
    CLICKSTREAM_EVENTS,
    ORDERS,
    ORDER_ITEMS,
    MARKETING_TOUCHES,
    EXPERIMENT_EXPOSURES,
)

BY_NAME = {dataset.name: dataset for dataset in ALL_DATASETS}


def validate_row(dataset: Dataset, row: dict) -> list[str]:
    problems: list[str] = []
    for field in dataset.fields:
        if field.name not in row:
            problems.append(f"missing:{field.name}")
            continue
        value = row[field.name]
        if value is None:
            if not field.nullable:
                problems.append(f"null:{field.name}")
            continue
        if field.kind is float and isinstance(value, int):
            continue
        if not isinstance(value, field.kind):
            problems.append(f"type:{field.name}")
    return problems
