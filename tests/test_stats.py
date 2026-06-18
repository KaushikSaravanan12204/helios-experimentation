from __future__ import annotations

import math

import pytest

from xp.stats import (
    cuped_adjust,
    mixture_sprt,
    required_sample_size_per_arm,
    sample_ratio_mismatch,
    two_proportion_from_counts,
    wald_sprt_bernoulli,
    welch_from_summary,
)
from xp.stats import distributions as dist


def test_chi_square_critical_values():
    assert dist.chi2_sf(3.8415, 1) == pytest.approx(0.05, abs=1e-3)
    assert dist.chi2_sf(5.9915, 2) == pytest.approx(0.05, abs=1e-3)
    assert dist.chi2_sf(0.0, 3) == 1.0


def test_chi_square_far_tail_uses_continued_fraction():
    assert dist.chi2_sf(50.0, 2) == pytest.approx(1.4e-11, rel=0.5)
    assert dist.norm_cdf(0.0) == pytest.approx(0.5)


def test_two_sided_p_matches_normal():
    assert dist.two_sided_p(1.959964) == pytest.approx(0.05, abs=1e-4)


def test_two_proportion_known_z():
    result = two_proportion_from_counts("conv", 10000, 1200, 10000, 1320)
    assert result.absolute_effect == pytest.approx(0.012, abs=1e-9)
    assert result.z == pytest.approx(2.557, abs=1e-2)
    assert result.significant


def test_welch_detects_mean_shift():
    result = welch_from_summary("rev", 5000, 10.0, 25.0, 5000, 11.0, 25.0)
    assert result.absolute_effect == pytest.approx(1.0)
    assert result.significant


def test_required_sample_size_increases_for_smaller_effect():
    big = required_sample_size_per_arm(0.12, 0.10)
    small = required_sample_size_per_arm(0.12, 0.03)
    assert small > big > 0


def test_mixture_sprt_is_self_consistent():
    weak = mixture_sprt(0.001, 0.01, tau2=0.0004)
    assert not weak.reject
    assert weak.ci_low <= 0.0 <= weak.ci_high

    strong = mixture_sprt(0.05, 0.005, tau2=0.0004)
    assert strong.reject
    assert not (strong.ci_low <= 0.0 <= strong.ci_high)


def test_wald_sprt_accepts_alternative_on_strong_stream():
    stream = [1] * 80 + [0] * 20
    outcome = wald_sprt_bernoulli(stream, p_null=0.5, p_alt=0.8)
    assert outcome["decision"] == "accept_alternative"


def test_cuped_reduces_variance_when_correlated():
    control_y = [float(i % 2) for i in range(200)]
    control_x = [float(i % 2) + 0.01 * i for i in range(200)]
    treatment_y = [float((i + 1) % 2) for i in range(200)]
    treatment_x = [float((i + 1) % 2) + 0.01 * i for i in range(200)]
    _, _, theta, reduction = cuped_adjust(control_y, control_x, treatment_y, treatment_x)
    assert reduction > 0.0
    assert math.isfinite(theta)


def test_cuped_no_reduction_when_uncorrelated():
    control_y = [1.0, 0.0] * 100
    control_x = [0.5] * 200
    treatment_y = [0.0, 1.0] * 100
    treatment_x = [0.5] * 200
    _, _, _, reduction = cuped_adjust(control_y, control_x, treatment_y, treatment_x)
    assert reduction == pytest.approx(0.0, abs=1e-9)


def test_srm_healthy_and_unhealthy():
    healthy = sample_ratio_mismatch({"control": 10000, "treatment": 10120}, {"control": 0.5, "treatment": 0.5})
    assert healthy.healthy
    broken = sample_ratio_mismatch({"control": 10000, "treatment": 10600}, {"control": 0.5, "treatment": 0.5})
    assert not broken.healthy
