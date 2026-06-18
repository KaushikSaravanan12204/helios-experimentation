from __future__ import annotations

from dataclasses import dataclass
from datetime import date

ACQUISITION_CHANNELS = (
    ("paid_search", 0.24),
    ("organic", 0.21),
    ("social", 0.17),
    ("display", 0.11),
    ("email", 0.09),
    ("affiliate", 0.08),
    ("referral", 0.06),
    ("direct", 0.04),
)

DEVICES = (("mobile", 0.58), ("desktop", 0.33), ("tablet", 0.09))

COUNTRIES = (
    ("US", "North America", 0.42),
    ("GB", "Europe", 0.12),
    ("DE", "Europe", 0.10),
    ("CA", "North America", 0.08),
    ("FR", "Europe", 0.07),
    ("AU", "Oceania", 0.06),
    ("IN", "Asia", 0.09),
    ("BR", "South America", 0.06),
)

LOYALTY_TIERS = ("none", "silver", "gold", "platinum")
SEGMENTS = ("new", "casual", "loyal", "vip", "at_risk")

PRODUCT_CATEGORIES = (
    "electronics",
    "home",
    "apparel",
    "beauty",
    "grocery",
    "sports",
    "toys",
    "books",
)


@dataclass(frozen=True)
class ScaleProfile:
    name: str
    customers: int
    products: int
    sessions_mu: float
    sessions_sigma: float
    touches_lambda: float


SCALES = {
    "tiny": ScaleProfile("tiny", 80, 40, 0.6, 0.5, 1.4),
    "small": ScaleProfile("small", 2500, 220, 1.1, 0.6, 2.0),
    "medium": ScaleProfile("medium", 25000, 900, 1.3, 0.7, 2.3),
    "large": ScaleProfile("large", 150000, 2400, 1.4, 0.8, 2.5),
}


@dataclass(frozen=True)
class FaultProfile:
    duplicate_rate: float = 0.012
    malformed_rate: float = 0.006
    late_event_rate: float = 0.05
    late_event_max_hours: int = 30
    multiplier: float = 1.0

    def scaled(self) -> "FaultProfile":
        return FaultProfile(
            duplicate_rate=min(0.5, self.duplicate_rate * self.multiplier),
            malformed_rate=min(0.5, self.malformed_rate * self.multiplier),
            late_event_rate=min(0.9, self.late_event_rate * self.multiplier),
            late_event_max_hours=self.late_event_max_hours,
            multiplier=self.multiplier,
        )


@dataclass(frozen=True)
class GenerationConfig:
    seed: int = 1729
    scale: str = "small"
    start_date: date = date(2024, 10, 1)
    end_date: date = date(2024, 12, 31)
    run_date: date = date(2025, 1, 1)
    inject_faults: bool = True
    fault_multiplier: float = 1.0
    experiments: tuple[str, ...] = ("checkout_button_v3", "recommendation_rerank")

    @property
    def profile(self) -> ScaleProfile:
        if self.scale not in SCALES:
            raise ValueError(f"unknown scale '{self.scale}', expected one of {sorted(SCALES)}")
        return SCALES[self.scale]

    @property
    def faults(self) -> FaultProfile:
        base = FaultProfile(multiplier=self.fault_multiplier)
        return base.scaled() if self.inject_faults else FaultProfile(0.0, 0.0, base.late_event_rate, base.late_event_max_hours, 1.0)
