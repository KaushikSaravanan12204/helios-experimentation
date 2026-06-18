from __future__ import annotations

import math
from statistics import NormalDist

_STANDARD_NORMAL = NormalDist(0.0, 1.0)


def norm_cdf(z: float) -> float:
    return _STANDARD_NORMAL.cdf(z)


def norm_sf(z: float) -> float:
    return 1.0 - _STANDARD_NORMAL.cdf(z)


def norm_ppf(p: float) -> float:
    return _STANDARD_NORMAL.inv_cdf(p)


def two_sided_p(z: float) -> float:
    return min(1.0, 2.0 * norm_sf(abs(z)))


def _lower_series(a: float, x: float) -> float:
    term = 1.0 / a
    total = term
    coefficient = a
    for _ in range(2000):
        coefficient += 1.0
        term *= x / coefficient
        total += term
        if abs(term) < abs(total) * 1e-15:
            break
    return total * math.exp(-x + a * math.log(x) - math.lgamma(a))


def _upper_fraction(a: float, x: float) -> float:
    tiny = 1e-300
    b = x + 1.0 - a
    c = 1.0 / tiny
    d = 1.0 / b
    h = d
    for i in range(1, 2000):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < tiny:
            d = tiny
        c = b + an / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-15:
            break
    return h * math.exp(-x + a * math.log(x) - math.lgamma(a))


def regularized_gamma_p(a: float, x: float) -> float:
    if x <= 0.0:
        return 0.0
    if x < a + 1.0:
        return _lower_series(a, x)
    return 1.0 - _upper_fraction(a, x)


def chi2_sf(x: float, dof: int) -> float:
    if x <= 0.0:
        return 1.0
    return 1.0 - regularized_gamma_p(dof / 2.0, x / 2.0)
