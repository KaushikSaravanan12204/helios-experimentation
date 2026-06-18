from __future__ import annotations

from .config import ExperimentConfig
from .datasets import ExperimentDataset
from .stats import (
    AnalysisReport,
    CupedResult,
    GuardrailResult,
    cuped_adjust,
    mixture_sprt,
    sample_ratio_mismatch,
    two_proportion_from_counts,
    welch_from_summary,
)


def _moments(values: list[float]) -> tuple[int, float, float]:
    n = len(values)
    mean = sum(values) / n if n else 0.0
    variance = sum((value - mean) ** 2 for value in values) / (n - 1) if n > 1 else 0.0
    return n, mean, variance


def _default_tau2(config: ExperimentConfig, control_mean: float) -> float:
    scale = config.minimum_detectable_effect * max(abs(control_mean), 1e-6)
    return scale * scale


def _primary_estimate(dataset: ExperimentDataset, config: ExperimentConfig):
    control = config.control_variant
    treatment = config.treatment_variant
    metric = config.primary_metric.name
    control_summary = dataset.summary(control)
    treatment_summary = dataset.summary(treatment)
    if config.primary_metric.kind == "proportion":
        return two_proportion_from_counts(
            metric,
            control_summary.n,
            int(round(control_summary.total)),
            treatment_summary.n,
            int(round(treatment_summary.total)),
            config.alpha,
        )
    return welch_from_summary(
        metric,
        control_summary.n,
        control_summary.mean,
        control_summary.variance,
        treatment_summary.n,
        treatment_summary.mean,
        treatment_summary.variance,
        config.alpha,
    )


def _cuped_estimate(dataset: ExperimentDataset, config: ExperimentConfig) -> CupedResult | None:
    control = config.control_variant
    treatment = config.treatment_variant
    control_cov = dataset.covariates(control)
    treatment_cov = dataset.covariates(treatment)
    if not control_cov or not treatment_cov:
        return None
    if len(set(control_cov + treatment_cov)) < 2:
        return None

    control_adjusted, treatment_adjusted, theta, reduction = cuped_adjust(
        dataset.values(control), control_cov, dataset.values(treatment), treatment_cov
    )
    cn, cmean, cvar = _moments(control_adjusted)
    tn, tmean, tvar = _moments(treatment_adjusted)
    adjusted = welch_from_summary(f"{config.primary_metric.name}_cuped", cn, cmean, cvar, tn, tmean, tvar, config.alpha)
    return CupedResult(theta=theta, variance_reduction=reduction, adjusted=adjusted)


def _guardrails(config: ExperimentConfig, guardrail_data: dict[str, ExperimentDataset]) -> tuple[GuardrailResult, ...]:
    results: list[GuardrailResult] = []
    for guardrail in config.guardrails:
        dataset = guardrail_data.get(guardrail.metric)
        if dataset is None:
            continue
        control_mean = dataset.summary(config.control_variant).mean
        treatment_mean = dataset.summary(config.treatment_variant).mean
        relative = (treatment_mean - control_mean) / control_mean if control_mean else 0.0
        results.append(
            GuardrailResult(
                metric=guardrail.metric,
                control_mean=control_mean,
                treatment_mean=treatment_mean,
                relative_change=relative,
                threshold=guardrail.max_relative_regression,
                regressed=relative < -guardrail.max_relative_regression,
            )
        )
    return tuple(results)


def analyze(
    dataset: ExperimentDataset,
    config: ExperimentConfig,
    guardrail_data: dict[str, ExperimentDataset] | None = None,
) -> AnalysisReport:
    srm = sample_ratio_mismatch(dataset.counts(), config.allocation())
    primary = _primary_estimate(dataset, config)
    cuped = _cuped_estimate(dataset, config)

    effect = primary.absolute_effect
    standard_error = primary.std_error
    if cuped is not None and cuped.variance_reduction > 0 and cuped.adjusted.std_error > 0:
        effect = cuped.adjusted.absolute_effect
        standard_error = cuped.adjusted.std_error

    tau2 = config.tau2 if config.tau2 is not None else _default_tau2(config, primary.control_mean)
    sequential = mixture_sprt(effect, standard_error, tau2, config.alpha)

    guardrails = _guardrails(config, guardrail_data or {})
    return AnalysisReport(
        experiment_id=config.experiment_id,
        primary=primary,
        sequential=sequential,
        srm=srm,
        cuped=cuped,
        guardrails=guardrails,
    )
