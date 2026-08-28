"""Read-only semantic and hash validator for the completed A55R2 payload."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RESULT = (
    PROJECT_ROOT
    / "research/early_cycle_shift/q1_v2_outputs/"
    "a55r2_source_specific_endpoint_coarsening_a1"
)
DEFAULT_PROTOCOL = (
    PROJECT_ROOT
    / "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A55R2_SOURCE_SPECIFIC_ENDPOINT_COARSENING_20260827.json"
)
EXPECTED_FILES = {
    "RUN_STARTED.json",
    "aggregate_source_specific_coarsening.json",
    "source_specific_coarsening_report.md",
    "PAYLOAD_MANIFEST.json",
    "COMPLETE.json",
}
EXPECTED_RAW = {
    "MATR_A123_FASTCHARGE": (135, 134, 83, 51),
    "UCONN_ISU_ILCC_AGING": (251, 189, 174, 15),
    "MICHIGAN_BATTERY_LAB_NMC": (40, 40, 40, 0),
}


class A55R2ValidationError(RuntimeError):
    pass


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise A55R2ValidationError(f"unreadable JSON: {path.name}") from exc
    if not isinstance(value, dict):
        raise A55R2ValidationError(f"JSON object required: {path.name}")
    return value


def _assert_no_nonfinite(value: object, *, path: str = "root") -> None:
    if isinstance(value, float) and not math.isfinite(value):
        raise A55R2ValidationError(f"nonfinite value at {path}")
    if isinstance(value, dict):
        for key, item in value.items():
            _assert_no_nonfinite(item, path=f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _assert_no_nonfinite(item, path=f"{path}[{index}]")


def validate(
    result_dir: Path = DEFAULT_RESULT,
    protocol_path: Path = DEFAULT_PROTOCOL,
) -> dict[str, object]:
    names = {path.name for path in result_dir.iterdir() if path.is_file()}
    if names != EXPECTED_FILES:
        raise A55R2ValidationError("A55R2 result file set changed")
    protocol_sha = _sha256(protocol_path)
    manifest_path = result_dir / "PAYLOAD_MANIFEST.json"
    manifest = _json(manifest_path)
    complete = _json(result_dir / "COMPLETE.json")
    started = _json(result_dir / "RUN_STARTED.json")
    aggregate = _json(result_dir / "aggregate_source_specific_coarsening.json")
    if manifest.get("protocol_sha256") != protocol_sha:
        raise A55R2ValidationError("manifest protocol hash mismatch")
    if started.get("protocol_sha256") != protocol_sha:
        raise A55R2ValidationError("RUN_STARTED protocol hash mismatch")
    if complete.get("payload_manifest_sha256") != _sha256(manifest_path):
        raise A55R2ValidationError("COMPLETE manifest hash mismatch")
    payloads = manifest.get("payloads")
    if not isinstance(payloads, dict) or set(payloads) != {
        "RUN_STARTED.json",
        "aggregate_source_specific_coarsening.json",
        "source_specific_coarsening_report.md",
    }:
        raise A55R2ValidationError("manifest payload set changed")
    for name, binding in payloads.items():
        path = result_dir / name
        if not isinstance(binding, dict):
            raise A55R2ValidationError("invalid payload binding")
        if path.stat().st_size != binding.get("bytes") or _sha256(path) != binding.get("sha256"):
            raise A55R2ValidationError(f"payload bytes changed: {name}")
    run_id = "A55R2_SOURCE_SPECIFIC_ENDPOINT_COARSENING_A1"
    protocol_id = "LIFETWIN_Q1_V2_1_A55R2_SOURCE_SPECIFIC_ENDPOINT_COARSENING_20260827"
    for payload in (started, manifest, complete, aggregate):
        if payload.get("run_id") != run_id or payload.get("protocol_id") != protocol_id:
            raise A55R2ValidationError("run/protocol identity mismatch")
    if aggregate.get("source_count") != 3:
        raise A55R2ValidationError("source count changed")
    rows = aggregate.get("sources")
    if not isinstance(rows, list) or len(rows) != 3:
        raise A55R2ValidationError("source result rows changed")
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            raise A55R2ValidationError("source row must be an object")
        source = row.get("source_family_id")
        if source not in EXPECTED_RAW or source in seen:
            raise A55R2ValidationError("source family identity changed")
        seen.add(source)
        total, at_risk, events, censors = EXPECTED_RAW[source]
        if (
            row.get("primary_endpoint_rows") != total
            or row.get("raw_at_risk") != at_risk
            or row.get("raw_interval_events") != events
            or row.get("raw_right_censored") != censors
        ):
            raise A55R2ValidationError(f"raw flow changed: {source}")
        if at_risk != events + censors:
            raise A55R2ValidationError("validator raw flow contract is inconsistent")
        if at_risk != (
            row.get("coarsened_evaluable_rows", -1)
            + row.get("coarsening_nonevaluable_no_post_entry_visit", -1)
        ):
            raise A55R2ValidationError(f"coarsening flow failed: {source}")
        if row.get("coarsened_evaluable_rows") != (
            row.get("coarsened_interval_events", -1)
            + row.get("coarsened_right_censored", -1)
        ):
            raise A55R2ValidationError(f"coarsened event/censor flow failed: {source}")
        if row.get("individual_rows_exported") is not False:
            raise A55R2ValidationError("individual row boundary changed")
    expected_nonevaluable = {
        "MATR_A123_FASTCHARGE": 0,
        "UCONN_ISU_ILCC_AGING": 1,
        "MICHIGAN_BATTERY_LAB_NMC": 0,
    }
    for row in rows:
        if row["coarsening_nonevaluable_no_post_entry_visit"] != expected_nonevaluable[
            row["source_family_id"]
        ]:
            raise A55R2ValidationError("coarsening nonevaluable count changed")
    for key, expected in {
        "common_physical_schedule_sensitivity_executed": False,
        "raw_capacity_access": False,
        "prefix_feature_access": False,
        "tongji_access": False,
        "model_training": False,
        "prediction_or_scoring": False,
        "source_gate_increment": 0,
        "current_comparable_increment": 0,
        "model_ready_increment": 0,
        "interval_holdout_increment": 0,
        "scientific_evidence_increment": 0,
    }.items():
        if aggregate.get(key) != expected:
            raise A55R2ValidationError(f"scientific boundary changed: {key}")
    _assert_no_nonfinite(aggregate)
    return {
        "validation_status": "passed",
        "run_id": run_id,
        "protocol_sha256": protocol_sha,
        "payload_manifest_sha256": _sha256(manifest_path),
        "aggregate_sha256": _sha256(
            result_dir / "aggregate_source_specific_coarsening.json"
        ),
        "source_count": 3,
        "scientific_evidence_increment": 0,
    }


def main() -> int:
    print(json.dumps(validate(), indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
