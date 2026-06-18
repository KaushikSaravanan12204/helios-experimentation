from __future__ import annotations

import hashlib

BUCKETS = 10000


def bucket_of(unit_id: str, salt: str) -> int:
    digest = hashlib.sha256(f"{salt}:{unit_id}".encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") % BUCKETS


def assign(unit_id: str, salt: str, variants: list[tuple[str, int]]) -> str:
    bucket = bucket_of(unit_id, salt)
    cumulative = 0
    for name, weight_bps in variants:
        cumulative += weight_bps
        if bucket < cumulative:
            return name
    return variants[-1][0]
