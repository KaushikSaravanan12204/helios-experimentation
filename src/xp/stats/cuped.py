from __future__ import annotations


def _mean(values: list[float]) -> float:
    return sum(values) / len(values)


def _variance(values: list[float], mean: float | None = None) -> float:
    if len(values) < 2:
        return 0.0
    center = _mean(values) if mean is None else mean
    return sum((value - center) ** 2 for value in values) / (len(values) - 1)


def theta(outcomes: list[float], covariates: list[float]) -> tuple[float, float]:
    n = len(outcomes)
    mean_x = _mean(covariates)
    mean_y = _mean(outcomes)
    covariance = sum((x - mean_x) * (y - mean_y) for x, y in zip(covariates, outcomes)) / (n - 1)
    variance_x = _variance(covariates, mean_x)
    estimated = covariance / variance_x if variance_x > 0 else 0.0
    return estimated, mean_x


def adjust(
    control_outcomes: list[float],
    control_covariates: list[float],
    treatment_outcomes: list[float],
    treatment_covariates: list[float],
) -> tuple[list[float], list[float], float, float]:
    pooled_outcomes = control_outcomes + treatment_outcomes
    pooled_covariates = control_covariates + treatment_covariates
    estimated_theta, mean_x = theta(pooled_outcomes, pooled_covariates)

    def transform(outcomes: list[float], covariates: list[float]) -> list[float]:
        return [y - estimated_theta * (x - mean_x) for y, x in zip(outcomes, covariates)]

    control_adjusted = transform(control_outcomes, control_covariates)
    treatment_adjusted = transform(treatment_outcomes, treatment_covariates)

    pooled_variance = _variance(pooled_outcomes)
    adjusted_variance = _variance(transform(pooled_outcomes, pooled_covariates))
    reduction = 1.0 - adjusted_variance / pooled_variance if pooled_variance > 0 else 0.0
    return control_adjusted, treatment_adjusted, estimated_theta, reduction
