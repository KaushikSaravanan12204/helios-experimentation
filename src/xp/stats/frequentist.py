from __future__ import annotations

import math

from .distributions import norm_ppf, two_sided_p
from .results import MetricEstimate


def _relative(control_mean: float, effect: float) -> float:
    return effect / control_mean if control_mean != 0 else float("nan")


def welch_from_summary(
    metric: str,
    control_n: int,
    control_mean: float,
    control_var: float,
    treatment_n: int,
    treatment_mean: float,
    treatment_var: float,
    alpha: float = 0.05,
) -> MetricEstimate:
    std_error = math.sqrt(control_var / control_n + treatment_var / treatment_n)
    effect = treatment_mean - control_mean
    z = effect / std_error if std_error > 0 else 0.0
    p_value = two_sided_p(z)
    critical = norm_ppf(1.0 - alpha / 2.0)
    return MetricEstimate(
        metric=metric,
        kind="mean",
        control_n=control_n,
        treatment_n=treatment_n,
        control_mean=control_mean,
        treatment_mean=treatment_mean,
        absolute_effect=effect,
        relative_effect=_relative(control_mean, effect),
        std_error=std_error,
        z=z,
        p_value=p_value,
        ci_low=effect - critical * std_error,
        ci_high=effect + critical * std_error,
        alpha=alpha,
    )


def two_proportion_from_counts(
    metric: str,
    control_n: int,
    control_conversions: int,
    treatment_n: int,
    treatment_conversions: int,
    alpha: float = 0.05,
) -> MetricEstimate:
    control_rate = control_conversions / control_n
    treatment_rate = treatment_conversions / treatment_n
    effect = treatment_rate - control_rate

    pooled = (control_conversions + treatment_conversions) / (control_n + treatment_n)
    test_se = math.sqrt(pooled * (1.0 - pooled) * (1.0 / control_n + 1.0 / treatment_n))
    interval_se = math.sqrt(
        control_rate * (1.0 - control_rate) / control_n + treatment_rate * (1.0 - treatment_rate) / treatment_n
    )
    z = effect / test_se if test_se > 0 else 0.0
    p_value = two_sided_p(z)
    critical = norm_ppf(1.0 - alpha / 2.0)
    return MetricEstimate(
        metric=metric,
        kind="proportion",
        control_n=control_n,
        treatment_n=treatment_n,
        control_mean=control_rate,
        treatment_mean=treatment_rate,
        absolute_effect=effect,
        relative_effect=_relative(control_rate, effect),
        std_error=interval_se,
        z=z,
        p_value=p_value,
        ci_low=effect - critical * interval_se,
        ci_high=effect + critical * interval_se,
        alpha=alpha,
    )


def required_sample_size_per_arm(baseline_rate: float, minimum_detectable_effect: float, alpha: float = 0.05, power: float = 0.8) -> int:
    treatment_rate = baseline_rate * (1.0 + minimum_detectable_effect)
    z_alpha = norm_ppf(1.0 - alpha / 2.0)
    z_beta = norm_ppf(power)
    pooled = (baseline_rate + treatment_rate) / 2.0
    numerator = (
        z_alpha * math.sqrt(2.0 * pooled * (1.0 - pooled))
        + z_beta * math.sqrt(baseline_rate * (1.0 - baseline_rate) + treatment_rate * (1.0 - treatment_rate))
    ) ** 2
    denominator = (treatment_rate - baseline_rate) ** 2
    return math.ceil(numerator / denominator)
