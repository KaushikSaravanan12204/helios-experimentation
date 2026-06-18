from __future__ import annotations

import math

from .results import SequentialResult


def mixture_sprt(delta_hat: float, standard_error: float, tau2: float, alpha: float = 0.05) -> SequentialResult:
    variance = standard_error * standard_error
    if variance <= 0.0 or tau2 <= 0.0:
        return SequentialResult(1.0, False, delta_hat, delta_hat, delta_hat, tau2)

    shrink = tau2 / (variance + tau2)
    log_likelihood_ratio = 0.5 * math.log(variance / (variance + tau2)) + delta_hat * delta_hat * shrink / (2.0 * variance)
    always_valid_p = min(1.0, math.exp(-log_likelihood_ratio))

    radius_squared = 2.0 * variance * (variance + tau2) / tau2 * (math.log(1.0 / alpha) + 0.5 * math.log((variance + tau2) / variance))
    half_width = math.sqrt(radius_squared) if radius_squared > 0 else 0.0

    return SequentialResult(
        always_valid_p=always_valid_p,
        reject=always_valid_p <= alpha,
        effect=delta_hat,
        ci_low=delta_hat - half_width,
        ci_high=delta_hat + half_width,
        tau2=tau2,
    )


def wald_sprt_bernoulli(observations: list[int], p_null: float, p_alt: float, alpha: float = 0.05, beta: float = 0.2) -> dict:
    upper = math.log((1.0 - beta) / alpha)
    lower = math.log(beta / (1.0 - alpha))
    log_ratio = 0.0
    decision = "continue"
    stop_index: int | None = None
    for index, outcome in enumerate(observations, start=1):
        log_ratio += outcome * math.log(p_alt / p_null) + (1 - outcome) * math.log((1.0 - p_alt) / (1.0 - p_null))
        if log_ratio >= upper:
            decision, stop_index = "accept_alternative", index
            break
        if log_ratio <= lower:
            decision, stop_index = "accept_null", index
            break
    return {"decision": decision, "stop_index": stop_index, "log_likelihood_ratio": log_ratio, "upper": upper, "lower": lower}
