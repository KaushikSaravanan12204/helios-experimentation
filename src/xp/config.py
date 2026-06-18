from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .assignment import assign


@dataclass(frozen=True)
class Variant:
    name: str
    weight_bps: int


@dataclass(frozen=True)
class MetricSpec:
    name: str
    kind: str
    value_column: str
    covariate_column: str | None = None


@dataclass(frozen=True)
class Guardrail:
    metric: str
    value_column: str
    max_relative_regression: float


@dataclass(frozen=True)
class ExperimentConfig:
    experiment_id: str
    salt: str
    variants: tuple[Variant, ...]
    primary_metric: MetricSpec
    control_variant: str = "control"
    treatment_variant: str = "treatment"
    alpha: float = 0.05
    power: float = 0.8
    minimum_detectable_effect: float = 0.05
    tau2: float | None = None
    min_sample_per_arm: int = 1000
    guardrails: tuple[Guardrail, ...] = field(default_factory=tuple)

    def validate(self) -> None:
        total = sum(variant.weight_bps for variant in self.variants)
        if total != 10000:
            raise ValueError(f"variant weights must sum to 10000 bps, got {total}")
        names = {variant.name for variant in self.variants}
        for required in (self.control_variant, self.treatment_variant):
            if required not in names:
                raise ValueError(f"variant '{required}' not declared")
        if self.primary_metric.kind not in ("proportion", "mean"):
            raise ValueError(f"unsupported metric kind '{self.primary_metric.kind}'")

    def weighted_variants(self) -> list[tuple[str, int]]:
        return [(variant.name, variant.weight_bps) for variant in self.variants]

    def allocation(self) -> dict[str, float]:
        return {variant.name: variant.weight_bps for variant in self.variants}

    def assign(self, unit_id: str) -> str:
        return assign(unit_id, self.salt, self.weighted_variants())

    @classmethod
    def from_dict(cls, payload: dict) -> "ExperimentConfig":
        config = cls(
            experiment_id=payload["experiment_id"],
            salt=payload["salt"],
            variants=tuple(Variant(item["name"], item["weight_bps"]) for item in payload["variants"]),
            primary_metric=MetricSpec(**payload["primary_metric"]),
            control_variant=payload.get("control_variant", "control"),
            treatment_variant=payload.get("treatment_variant", "treatment"),
            alpha=payload.get("alpha", 0.05),
            power=payload.get("power", 0.8),
            minimum_detectable_effect=payload.get("minimum_detectable_effect", 0.05),
            tau2=payload.get("tau2"),
            min_sample_per_arm=payload.get("min_sample_per_arm", 1000),
            guardrails=tuple(Guardrail(**item) for item in payload.get("guardrails", [])),
        )
        config.validate()
        return config

    @classmethod
    def load(cls, path: str | Path) -> "ExperimentConfig":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


class Registry:
    def __init__(self, directory: str | Path) -> None:
        self.directory = Path(directory)

    def experiments(self) -> dict[str, ExperimentConfig]:
        loaded: dict[str, ExperimentConfig] = {}
        for path in sorted(self.directory.glob("*.json")):
            config = ExperimentConfig.load(path)
            loaded[config.experiment_id] = config
        return loaded

    def get(self, experiment_id: str) -> ExperimentConfig:
        return self.experiments()[experiment_id]
