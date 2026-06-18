from __future__ import annotations

import random
from dataclasses import dataclass

from .assignment import assign


@dataclass(frozen=True)
class UnitRecord:
    unit_id: str
    variant: str
    value: float
    covariate: float


@dataclass(frozen=True)
class ArmSummary:
    n: int
    mean: float
    variance: float
    total: float


@dataclass
class ExperimentDataset:
    experiment_id: str
    kind: str
    records: list[UnitRecord]

    def variants(self) -> set[str]:
        return {record.variant for record in self.records}

    def counts(self) -> dict[str, int]:
        tallies: dict[str, int] = {}
        for record in self.records:
            tallies[record.variant] = tallies.get(record.variant, 0) + 1
        return tallies

    def values(self, variant: str) -> list[float]:
        return [record.value for record in self.records if record.variant == variant]

    def covariates(self, variant: str) -> list[float]:
        return [record.covariate for record in self.records if record.variant == variant]

    def summary(self, variant: str) -> ArmSummary:
        observed = self.values(variant)
        n = len(observed)
        mean = sum(observed) / n if n else 0.0
        variance = sum((value - mean) ** 2 for value in observed) / (n - 1) if n > 1 else 0.0
        return ArmSummary(n=n, mean=mean, variance=variance, total=sum(observed))


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def synthesize(
    experiment_id: str,
    seed: int,
    n: int,
    weighted_variants: list[tuple[str, int]],
    base_rate: float,
    true_lift: float,
    covariate_strength: float,
    kind: str = "proportion",
    treatment_variant: str = "treatment",
) -> ExperimentDataset:
    rng = random.Random(seed)
    salt = f"synthetic:{seed}"
    records: list[UnitRecord] = []
    for index in range(n):
        unit = f"u{index:07d}"
        variant = assign(unit, salt, weighted_variants)
        latent = rng.gauss(0.0, 1.0)
        covariate = latent
        treated = 1.0 if variant == treatment_variant else 0.0
        if kind == "proportion":
            probability = _clamp(base_rate * (1.0 + true_lift * treated) + covariate_strength * base_rate * latent, 0.001, 0.999)
            value = 1.0 if rng.random() < probability else 0.0
        else:
            value = base_rate * (1.0 + true_lift * treated) + covariate_strength * latent + rng.gauss(0.0, 1.0)
        records.append(UnitRecord(unit, variant, value, covariate))
    return ExperimentDataset(experiment_id=experiment_id, kind=kind, records=records)


def drop_variant_fraction(dataset: ExperimentDataset, variant: str, fraction: float, seed: int = 0) -> ExperimentDataset:
    rng = random.Random(seed)
    kept = [record for record in dataset.records if record.variant != variant or rng.random() >= fraction]
    return ExperimentDataset(dataset.experiment_id, dataset.kind, kept)
