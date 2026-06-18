from __future__ import annotations

from xp.assignment import assign, bucket_of

PARITY_SALT = "parity"
PARITY_VARIANTS = [("control", 3000), ("treatment_a", 3500), ("treatment_b", 3500)]

PARITY_BUCKETS = {
    "u0": 1617,
    "u1": 551,
    "u2": 7957,
    "u3": 1630,
    "u4": 6058,
    "u5": 4994,
    "u6": 2726,
    "u7": 6028,
    "u8": 100,
    "u9": 956,
}

PARITY_VARIANT = {
    "u0": "control",
    "u2": "treatment_b",
    "u4": "treatment_a",
    "u8": "control",
}


def test_buckets_match_cross_language_vectors():
    for unit, expected in PARITY_BUCKETS.items():
        assert bucket_of(unit, PARITY_SALT) == expected


def test_variants_match_cross_language_vectors():
    for unit, expected in PARITY_VARIANT.items():
        assert assign(unit, PARITY_SALT, PARITY_VARIANTS) == expected


def test_assignment_falls_back_to_last_variant_when_weights_underfill():
    assert assign("anything", "salt", [("solo", 1)]) == "solo"


def test_assignment_is_sticky():
    for index in range(500):
        unit = f"user-{index}"
        first = assign(unit, "exp-1", PARITY_VARIANTS)
        second = assign(unit, "exp-1", PARITY_VARIANTS)
        assert first == second


def test_salt_changes_assignment_distribution():
    units = [f"user-{i}" for i in range(2000)]
    a = [assign(u, "salt-a", [("control", 5000), ("treatment", 5000)]) for u in units]
    b = [assign(u, "salt-b", [("control", 5000), ("treatment", 5000)]) for u in units]
    assert a != b


def test_allocation_is_approximately_respected():
    units = [f"user-{i}" for i in range(20000)]
    counts = {"control": 0, "treatment_a": 0, "treatment_b": 0}
    for unit in units:
        counts[assign(unit, PARITY_SALT, PARITY_VARIANTS)] += 1
    assert abs(counts["control"] / len(units) - 0.30) < 0.02
    assert abs(counts["treatment_a"] / len(units) - 0.35) < 0.02
    assert abs(counts["treatment_b"] / len(units) - 0.35) < 0.02
