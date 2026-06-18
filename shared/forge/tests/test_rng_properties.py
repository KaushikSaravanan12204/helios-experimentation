from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from forge import rng as R


@given(seed=st.integers(min_value=0, max_value=10**9), key=st.text(min_size=0, max_size=12))
def test_substream_is_pure(seed, key):
    first = R.substream(seed, key).random()
    second = R.substream(seed, key).random()
    assert first == second


@given(seed=st.integers(min_value=0, max_value=10**6), mean=st.floats(min_value=0.0, max_value=20.0))
@settings(max_examples=50)
def test_poisson_non_negative(seed, mean):
    value = R.poisson(R.substream(seed, "p"), mean)
    assert value >= 0


@given(unit=st.text(min_size=1, max_size=16), buckets=st.integers(min_value=1, max_value=1024))
def test_bucket_within_range(unit, buckets):
    assert 0 <= R.bucket(unit, "salt", buckets) < buckets


@given(seed=st.integers(min_value=0, max_value=10**6))
@settings(max_examples=50)
def test_weighted_returns_member(seed):
    items = ["a", "b", "c"]
    chosen = R.weighted(R.substream(seed, "w"), items, [1.0, 2.0, 3.0])
    assert chosen in items
