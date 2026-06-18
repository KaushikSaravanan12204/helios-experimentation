from __future__ import annotations

from .distributions import chi2_sf
from .results import SrmResult

DEFAULT_THRESHOLD = 0.001


def sample_ratio_mismatch(counts: dict[str, int], allocation: dict[str, float], threshold: float = DEFAULT_THRESHOLD) -> SrmResult:
    total = sum(counts.values())
    weight_total = sum(allocation[arm] for arm in counts)
    expected = {arm: total * allocation[arm] / weight_total for arm in counts}
    chi_square = sum((counts[arm] - expected[arm]) ** 2 / expected[arm] for arm in counts if expected[arm] > 0)
    dof = max(1, len(counts) - 1)
    p_value = chi2_sf(chi_square, dof)
    return SrmResult(
        chi_square=chi_square,
        p_value=p_value,
        healthy=p_value > threshold,
        counts=dict(counts),
        expected=expected,
    )
