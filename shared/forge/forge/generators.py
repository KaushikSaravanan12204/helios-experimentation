from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from . import config as cfg
from . import rng as R
from . import timeline as T

EVENT_PAGES = {
    "page_view": "landing",
    "search": "search_results",
    "product_view": "product_detail",
    "add_to_cart": "cart",
    "remove_from_cart": "cart",
    "begin_checkout": "checkout",
    "purchase": "confirmation",
}

CHANNEL_CPC = {
    "paid_search": 1.85,
    "display": 0.62,
    "social": 1.10,
    "email": 0.08,
    "affiliate": 0.95,
    "organic": 0.0,
    "referral": 0.0,
    "direct": 0.0,
}

SEARCH_TERMS = (
    "wireless headphones",
    "running shoes",
    "coffee maker",
    "yoga mat",
    "gaming mouse",
    "winter jacket",
    "desk lamp",
    "protein powder",
)


@dataclass
class CustomerState:
    customer_id: str
    signup: datetime
    country: str
    region: str
    city: str
    channel: str
    loyalty_tier: str
    segment: str
    email: str
    is_guest: bool
    anonymous_id: str


class Counter:
    def __init__(self, prefix: str, width: int) -> None:
        self._prefix = prefix
        self._width = width
        self._value = 0

    def next(self) -> str:
        self._value += 1
        return f"{self._prefix}{self._value:0{self._width}d}"


class HeliosGenerator:
    def __init__(self, configuration: cfg.GenerationConfig) -> None:
        self.cfg = configuration
        self.profile = configuration.profile
        self.faults = configuration.faults
        self._order_seq = Counter("O", 9)
        self._item_seq = Counter("L", 10)
        self._event_seq = Counter("E", 11)
        self._session_seq = Counter("S", 10)
        self._touch_seq = Counter("M", 10)
        self._exposure_seq = Counter("X", 10)
        self._experiment_windows = self._build_experiment_windows()

    def generate(self) -> dict[str, list[dict]]:
        products = self._products()
        campaigns = self._campaigns()
        product_index = {row["product_id"]: row for row in products}
        campaign_by_channel: dict[str, list[dict]] = {}
        for row in campaigns:
            campaign_by_channel.setdefault(row["channel"], []).append(row)

        customer_rows: list[dict] = []
        states: list[CustomerState] = []
        for index in range(self.profile.customers):
            versions, state = self._customer(index)
            customer_rows.extend(versions)
            states.append(state)

        sessions: list[dict] = []
        events: list[dict] = []
        orders: list[dict] = []
        items: list[dict] = []
        touches: list[dict] = []
        exposures: list[dict] = []

        for state in states:
            self._journey(state, product_index, campaign_by_channel, sessions, events, orders, items, touches, exposures)

        self._anonymous_traffic(product_index, sessions, events, exposures)

        if self.cfg.inject_faults:
            events = self._inject_faults(events, product_index)

        events.sort(key=lambda row: (row["ingested_at"], row["event_id"]))

        return {
            "products": products,
            "campaigns": campaigns,
            "customers": customer_rows,
            "sessions": sessions,
            "clickstream_events": events,
            "orders": orders,
            "order_items": items,
            "marketing_touches": touches,
            "experiment_exposures": exposures,
        }

    def _products(self) -> list[dict]:
        rng = R.substream(self.cfg.seed, "products")
        rows = []
        brands = [f"brand_{chr(97 + i)}" for i in range(12)]
        for index in range(self.profile.products):
            category = cfg.PRODUCT_CATEGORIES[index % len(cfg.PRODUCT_CATEGORIES)]
            base = {
                "electronics": 180.0,
                "home": 60.0,
                "apparel": 45.0,
                "beauty": 25.0,
                "grocery": 12.0,
                "sports": 70.0,
                "toys": 30.0,
                "books": 18.0,
            }[category]
            rows.append(
                {
                    "product_id": f"P{index + 1:05d}",
                    "name": f"{category}_item_{index + 1:05d}",
                    "category": category,
                    "brand": R.weighted(rng, brands, [1.0] * len(brands)),
                    "base_price": R.jitter_cents(rng, base, 0.55),
                    "active": rng.random() > 0.05,
                }
            )
        return rows

    def _campaigns(self) -> list[dict]:
        rng = R.substream(self.cfg.seed, "campaigns")
        rows = []
        paid_channels = [name for name, _ in cfg.ACQUISITION_CHANNELS if CHANNEL_CPC.get(name, 0.0) > 0]
        index = 0
        for channel in paid_channels:
            for variant in range(3):
                index += 1
                rows.append(
                    {
                        "campaign_id": f"CMP{index:04d}",
                        "channel": channel,
                        "name": f"{channel}_campaign_{variant + 1}",
                        "daily_budget": R.jitter_cents(rng, 500.0, 0.6),
                        "start_date": self.cfg.start_date.isoformat(),
                        "end_date": self.cfg.end_date.isoformat(),
                    }
                )
        return rows

    def _customer(self, index: int) -> tuple[list[dict], CustomerState]:
        rng = R.substream(self.cfg.seed, "customer", index)
        customer_id = f"C{index + 1:07d}"
        anonymous_id = f"A{R.bucket(customer_id, 'anon', 10**12):012d}"
        signup = T.sample_instant(rng, self.cfg.start_date, self.cfg.end_date)
        country, region = self._country(rng)
        channel = R.weighted(rng, [name for name, _ in cfg.ACQUISITION_CHANNELS], [w for _, w in cfg.ACQUISITION_CHANNELS])
        segment = R.weighted(rng, cfg.SEGMENTS, [0.30, 0.34, 0.20, 0.06, 0.10])
        tier = "none"
        email = f"user{index + 1}@{R.weighted(rng, ['mail.com', 'webmail.io', 'inbox.net', 'corp.co'], [0.5, 0.25, 0.15, 0.1])}"
        is_guest = rng.random() < 0.08

        versions = [
            {
                "customer_id": customer_id,
                "valid_from": T.iso(signup),
                "version": 1,
                "country": country,
                "region": region,
                "city": f"{country}_city_{R.bucket(customer_id, 'city', 40):02d}",
                "acquisition_channel": channel,
                "loyalty_tier": tier,
                "segment": segment,
                "email": email,
                "is_guest": is_guest,
            }
        ]

        upgrade_count = R.poisson(rng, 0.6)
        moment = signup
        for step in range(upgrade_count):
            moment = T.instant_after(rng, moment, self.cfg.end_date, max_days=45)
            tier = self._promote(tier)
            segment = self._evolve_segment(rng, segment)
            versions.append(
                {
                    "customer_id": customer_id,
                    "valid_from": T.iso(moment),
                    "version": step + 2,
                    "country": country,
                    "region": region,
                    "city": versions[0]["city"],
                    "acquisition_channel": channel,
                    "loyalty_tier": tier,
                    "segment": segment,
                    "email": email,
                    "is_guest": is_guest,
                }
            )

        state = CustomerState(
            customer_id=customer_id,
            signup=signup,
            country=country,
            region=region,
            city=versions[0]["city"],
            channel=channel,
            loyalty_tier=tier,
            segment=segment,
            email=email,
            is_guest=is_guest,
            anonymous_id=anonymous_id,
        )
        return versions, state

    def _country(self, rng) -> tuple[str, str]:
        choice = R.weighted(rng, [(code, region) for code, region, _ in cfg.COUNTRIES], [w for _, _, w in cfg.COUNTRIES])
        return choice[0], choice[1]

    def _promote(self, tier: str) -> str:
        order = cfg.LOYALTY_TIERS
        position = min(order.index(tier) + 1, len(order) - 1)
        return order[position]

    def _evolve_segment(self, rng, segment: str) -> str:
        transitions = {
            "new": ["casual", "loyal", "at_risk"],
            "casual": ["loyal", "at_risk", "casual"],
            "loyal": ["vip", "loyal", "at_risk"],
            "vip": ["vip", "loyal"],
            "at_risk": ["casual", "at_risk"],
        }
        options = transitions[segment]
        return R.weighted(rng, options, [1.0] * len(options))

    def _journey(self, state, product_index, campaign_by_channel, sessions, events, orders, items, touches, exposures) -> None:
        rng = R.substream(self.cfg.seed, "journey", state.customer_id)
        session_count = max(1, R.lognormal_int(rng, self.profile.sessions_mu, self.profile.sessions_sigma))
        first_order_id: str | None = None
        first_order_time: datetime | None = None

        cursor = state.signup
        for _ in range(session_count):
            cursor = T.instant_after(rng, cursor, self.cfg.end_date, max_days=21)
            order_id = self._session(state, cursor, product_index, rng, sessions, events, orders, items, exposures)
            if order_id is not None and first_order_id is None:
                first_order_id = order_id
                first_order_time = cursor

        self._touches(state, rng, campaign_by_channel, first_order_id, first_order_time, touches)

    def _session(self, state, started, product_index, rng, sessions, events, orders, items, exposures) -> str | None:
        session_id = self._session_seq.next()
        device = R.weighted(rng, [d for d, _ in cfg.DEVICES], [w for _, w in cfg.DEVICES])
        ended = T.add_seconds(started, rng.randint(40, 1500))
        experiment, variant = self._assignment(state.customer_id, started)

        sequence: list[dict] = []
        timestamp = started
        sequence.append(self._event(session_id, state, timestamp, "page_view", experiment=experiment, variant=variant))

        browse = rng.random() < (0.78 if state.segment in ("loyal", "vip") else 0.62)
        purchased_order: str | None = None
        cart_value = 0.0
        if browse:
            for _ in range(rng.randint(1, 4)):
                timestamp = self._advance(timestamp, ended, rng)
                if rng.random() < 0.35:
                    sequence.append(self._event(session_id, state, timestamp, "search", experiment=experiment, variant=variant, search_term=R.weighted(rng, SEARCH_TERMS, [1.0] * len(SEARCH_TERMS))))
                    timestamp = self._advance(timestamp, ended, rng)
                product = self._pick_product(rng, product_index)
                sequence.append(self._event(session_id, state, timestamp, "product_view", product_id=product["product_id"], experiment=experiment, variant=variant))

            add_prob = 0.45 + (0.12 if state.loyalty_tier in ("gold", "platinum") else 0.0)
            if rng.random() < add_prob:
                product = self._pick_product(rng, product_index)
                quantity = rng.randint(1, 3)
                line = round(product["base_price"] * quantity, 2)
                cart_value = round(cart_value + line, 2)
                timestamp = self._advance(timestamp, ended, rng)
                sequence.append(self._event(session_id, state, timestamp, "add_to_cart", product_id=product["product_id"], value=cart_value, experiment=experiment, variant=variant))

                checkout_prob = 0.55 + self._variant_lift(variant)
                if rng.random() < checkout_prob:
                    timestamp = self._advance(timestamp, ended, rng)
                    sequence.append(self._event(session_id, state, timestamp, "begin_checkout", value=cart_value, experiment=experiment, variant=variant))
                    purchase_prob = 0.62 + self._variant_lift(variant)
                    if rng.random() < purchase_prob:
                        timestamp = self._advance(timestamp, ended, rng)
                        order_id, net = self._order(state, session_id, timestamp, product_index, rng, orders, items)
                        sequence.append(self._event(session_id, state, timestamp, "purchase", value=net, experiment=experiment, variant=variant))
                        purchased_order = order_id
                        cart_value = net

        events.extend(sequence)
        sessions.append(
            {
                "session_id": session_id,
                "customer_id": None if state.is_guest else state.customer_id,
                "anonymous_id": state.anonymous_id,
                "started_at": T.iso(started),
                "ended_at": T.iso(max(ended, timestamp)),
                "device": device,
                "country": state.country,
                "channel": state.channel,
                "landing_page": EVENT_PAGES["page_view"],
                "event_count": len(sequence),
                "converted": purchased_order is not None,
            }
        )

        if experiment is not None:
            exposures.append(
                {
                    "exposure_id": self._exposure_seq.next(),
                    "experiment_id": experiment,
                    "unit_id": state.customer_id,
                    "variant": variant,
                    "exposed_at": T.iso(started),
                    "session_id": session_id,
                    "converted": purchased_order is not None,
                    "revenue": round(cart_value, 2) if purchased_order is not None else 0.0,
                }
            )
        return purchased_order

    def _event(self, session_id, state, instant, event_type, *, product_id=None, value=None, experiment=None, variant=None, search_term=None) -> dict:
        lateness = 0
        if R.substream(self.cfg.seed, "late", session_id, self._event_seq._value).random() < self.faults.late_event_rate:
            lateness = R.substream(self.cfg.seed, "lateh", session_id, self._event_seq._value).randint(3600, self.faults.late_event_max_hours * 3600)
        ingested = T.add_seconds(instant, lateness + R.bucket(session_id, "ing", 30))
        return {
            "event_id": self._event_seq.next(),
            "session_id": session_id,
            "customer_id": None if state.is_guest else state.customer_id,
            "anonymous_id": state.anonymous_id,
            "event_at": T.iso(instant),
            "ingested_at": T.iso(ingested),
            "event_type": event_type,
            "page": EVENT_PAGES[event_type],
            "product_id": product_id,
            "search_term": search_term if event_type == "search" else None,
            "value": value,
            "experiment_id": experiment,
            "variant": variant,
        }

    def _advance(self, timestamp, ended, rng) -> datetime:
        nxt = T.add_seconds(timestamp, rng.randint(3, 90))
        return min(nxt, ended)

    def _pick_product(self, rng, product_index) -> dict:
        keys = list(product_index.keys())
        return product_index[keys[rng.randrange(len(keys))]]

    def _order(self, state, session_id, instant, product_index, rng, orders, items) -> tuple[str, float]:
        order_id = self._order_seq.next()
        line_count = rng.randint(1, 4)
        gross = 0.0
        for _ in range(line_count):
            product = self._pick_product(rng, product_index)
            quantity = rng.randint(1, 3)
            unit_price = round(product["base_price"], 2)
            line_amount = round(unit_price * quantity, 2)
            gross = round(gross + line_amount, 2)
            items.append(
                {
                    "order_item_id": self._item_seq.next(),
                    "order_id": order_id,
                    "product_id": product["product_id"],
                    "category": product["category"],
                    "quantity": quantity,
                    "unit_price": unit_price,
                    "line_amount": line_amount,
                }
            )
        discount = round(gross * (0.1 if state.loyalty_tier in ("gold", "platinum") else 0.0), 2)
        tax = round((gross - discount) * 0.08, 2)
        net = round(gross - discount + tax, 2)
        orders.append(
            {
                "order_id": order_id,
                "customer_id": state.customer_id,
                "session_id": session_id,
                "ordered_at": T.iso(instant),
                "status": R.weighted(rng, ["paid", "shipped", "delivered", "cancelled", "refunded"], [0.18, 0.22, 0.5, 0.06, 0.04]),
                "channel": state.channel,
                "country": state.country,
                "currency": "USD",
                "gross_amount": gross,
                "discount_amount": discount,
                "tax_amount": tax,
                "net_amount": net,
                "payment_method": R.weighted(rng, ["card", "paypal", "wallet", "bnpl"], [0.6, 0.2, 0.12, 0.08]),
                "item_count": line_count,
            }
        )
        return order_id, net

    def _touches(self, state, rng, campaign_by_channel, order_id, order_time, touches) -> None:
        path_length = R.poisson(rng, self.profile.touches_lambda) + 1
        start = state.signup - timedelta(days=rng.randint(0, 10))
        window_end = order_time if order_time is not None else self.cfg.end_date
        if isinstance(window_end, date) and not isinstance(window_end, datetime):
            window_end = datetime(window_end.year, window_end.month, window_end.day, tzinfo=timezone.utc)
        moment = start
        for position in range(path_length):
            moment = T.instant_after(rng, moment, self.cfg.end_date, max_days=7)
            channel = R.weighted(rng, [name for name, _ in cfg.ACQUISITION_CHANNELS], [w for _, w in cfg.ACQUISITION_CHANNELS])
            campaigns = campaign_by_channel.get(channel, [])
            campaign_id = campaigns[R.bucket(state.customer_id, channel, len(campaigns))]["campaign_id"] if campaigns else "CMP_ORGANIC"
            converting = order_id if (order_id is not None and moment <= window_end) else None
            touches.append(
                {
                    "touch_id": self._touch_seq.next(),
                    "customer_id": None if state.is_guest else state.customer_id,
                    "anonymous_id": state.anonymous_id,
                    "touched_at": T.iso(moment),
                    "channel": channel,
                    "campaign_id": campaign_id,
                    "cost": round(CHANNEL_CPC.get(channel, 0.0), 2),
                    "position": position + 1,
                    "converting_order_id": converting,
                }
            )

    def _anonymous_traffic(self, product_index, sessions, events, exposures) -> None:
        rng = R.substream(self.cfg.seed, "anonymous")
        count = max(1, int(self.profile.customers * 0.4))
        for index in range(count):
            anon = f"A{R.bucket(str(index), 'anonpool', 10**12):012d}"
            started = T.sample_instant(rng, self.cfg.start_date, self.cfg.end_date)
            session_id = self._session_seq.next()
            ended = T.add_seconds(started, rng.randint(20, 600))
            ghost = CustomerState(anon, started, "US", "North America", "US_city_00", "organic", "none", "new", "", True, anon)
            sequence = [self._event(session_id, ghost, started, "page_view")]
            if rng.random() < 0.4:
                product = self._pick_product(rng, product_index)
                sequence.append(self._event(session_id, ghost, T.add_seconds(started, rng.randint(5, 120)), "product_view", product_id=product["product_id"]))
            events.extend(sequence)
            sessions.append(
                {
                    "session_id": session_id,
                    "customer_id": None,
                    "anonymous_id": anon,
                    "started_at": T.iso(started),
                    "ended_at": T.iso(ended),
                    "device": R.weighted(rng, [d for d, _ in cfg.DEVICES], [w for _, w in cfg.DEVICES]),
                    "country": "US",
                    "channel": "organic",
                    "landing_page": "landing",
                    "event_count": len(sequence),
                    "converted": False,
                }
            )

    def _build_experiment_windows(self) -> dict[str, tuple[datetime, datetime]]:
        span = (self.cfg.end_date - self.cfg.start_date).days
        windows = {}
        for index, name in enumerate(self.cfg.experiments):
            begin = self.cfg.start_date + timedelta(days=int(span * (0.3 + 0.2 * index)))
            finish = begin + timedelta(days=max(14, int(span * 0.35)))
            windows[name] = (
                datetime(begin.year, begin.month, begin.day, tzinfo=timezone.utc),
                datetime(finish.year, finish.month, finish.day, tzinfo=timezone.utc),
            )
        return windows

    def _assignment(self, unit_id, instant) -> tuple[str | None, str | None]:
        for experiment, (begin, finish) in self._experiment_windows.items():
            if begin <= instant <= finish:
                variant = "treatment" if R.bucket(unit_id, experiment, 2) == 1 else "control"
                return experiment, variant
        return None, None

    def _variant_lift(self, variant) -> float:
        return 0.06 if variant == "treatment" else 0.0

    def _inject_faults(self, events, product_index) -> list[dict]:
        rng = R.substream(self.cfg.seed, "faults")
        output: list[dict] = []
        for event in events:
            output.append(event)
            if rng.random() < self.faults.duplicate_rate:
                output.append(dict(event))
            if rng.random() < self.faults.malformed_rate:
                broken = dict(event)
                broken["event_id"] = self._event_seq.next()
                mode = rng.randint(0, 2)
                if mode == 0:
                    broken["event_type"] = None
                elif mode == 1:
                    broken["value"] = -abs((broken.get("value") or 1.0)) - 1.0
                else:
                    broken["product_id"] = "P00000000"
                output.append(broken)
        return output
