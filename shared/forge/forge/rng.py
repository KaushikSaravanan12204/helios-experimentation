from __future__ import annotations

import hashlib
import random
from typing import Sequence, TypeVar

T = TypeVar("T")

_FIELD_SEP = "\x1f"


def _digest_int(*parts: object) -> int:
    payload = _FIELD_SEP.join(str(part) for part in parts).encode("utf-8")
    return int.from_bytes(hashlib.sha256(payload).digest()[:8], "big")


def substream(master_seed: int, *keys: object) -> random.Random:
    return random.Random(_digest_int("forge", master_seed, *keys))


def weighted(rng: random.Random, items: Sequence[T], weights: Sequence[float]) -> T:
    return rng.choices(list(items), weights=list(weights), k=1)[0]


def bucket(unit: str, salt: str, buckets: int) -> int:
    return _digest_int(salt, unit) % buckets


def poisson(rng: random.Random, mean: float) -> int:
    if mean <= 0:
        return 0
    threshold = pow(2.718281828459045, -mean)
    count, product = 0, 1.0
    while True:
        product *= rng.random()
        if product <= threshold:
            return count
        count += 1


def lognormal_int(rng: random.Random, mu: float, sigma: float, floor: int = 1) -> int:
    value = pow(2.718281828459045, rng.gauss(mu, sigma))
    return max(floor, int(round(value)))


def jitter_cents(rng: random.Random, base: float, spread: float) -> float:
    factor = 1.0 + rng.uniform(-spread, spread)
    return round(base * factor, 2)
