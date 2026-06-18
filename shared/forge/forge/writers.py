from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path

_JSON_ARGS = {"sort_keys": True, "separators": (",", ":"), "ensure_ascii": False}


def serialize_rows(rows: list[dict]) -> str:
    return "".join(json.dumps(row, **_JSON_ARGS) + "\n" for row in rows)


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def write_dataset(out: Path, dataset: str, rows: list[dict], run_date: date) -> dict:
    partition = out / dataset / f"ingest_date={run_date.isoformat()}"
    partition.mkdir(parents=True, exist_ok=True)
    payload = serialize_rows(rows)
    data_path = partition / "part-00000.jsonl"
    data_path.write_bytes(payload.encode("utf-8"))
    manifest = {
        "dataset": dataset,
        "ingest_date": run_date.isoformat(),
        "row_count": len(rows),
        "byte_count": len(payload.encode("utf-8")),
        "content_sha256": _sha256(payload),
        "relative_path": str(data_path.relative_to(out)).replace("\\", "/"),
    }
    (partition / "_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    return manifest


def write_all(out: Path, datasets: dict[str, list[dict]], run_date: date, run_metadata: dict) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    manifests = {name: write_dataset(out, name, rows, run_date) for name, rows in sorted(datasets.items())}
    run_manifest = {
        "run_date": run_date.isoformat(),
        "metadata": run_metadata,
        "datasets": manifests,
        "total_rows": sum(entry["row_count"] for entry in manifests.values()),
    }
    (out / "_run_manifest.json").write_text(json.dumps(run_manifest, indent=2, sort_keys=True), encoding="utf-8")
    return run_manifest
