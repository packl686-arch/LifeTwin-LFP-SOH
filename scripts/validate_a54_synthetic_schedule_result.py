"""Read-only semantic validator for the A54 synthetic payload."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RESULT = (
    PROJECT_ROOT
    / "research/early_cycle_shift/q1_v2_outputs/"
    "a54_synthetic_inspection_schedule_sensitivity_a1"
)
RUN_ID = "A54_SYNTHETIC_INSPECTION_SCHEDULE_SENSITIVITY_A1"
PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A54_SYNTHETIC_INSPECTION_SCHEDULE_20260827"


class A54ResultValidationError(ValueError):
    pass


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _load_object(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise A54ResultValidationError(f"cannot read {path.name}") from exc
    if not isinstance(value, dict):
        raise A54ResultValidationError(f"{path.name} must contain an object")
    return value


def _finite(value: object, *, name: str) -> float:
    if isinstance(value, bool):
        raise A54ResultValidationError(f"{name} must be numeric")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise A54ResultValidationError(f"{name} must be numeric") from exc
    if not math.isfinite(result):
        raise A54ResultValidationError(f"{name} must be finite")
    return result


def validate(result_dir: Path = DEFAULT_RESULT) -> dict[str, object]:
    required = {
        "RUN_STARTED.json",
        "aggregate_schedule_sensitivity.json",
        "schedule_sensitivity_report.md",
        "PAYLOAD_MANIFEST.json",
        "COMPLETE.json",
    }
    actual = {path.name for path in result_dir.iterdir() if path.is_file()}
    if actual != required:
        raise A54ResultValidationError(
            f"A54 payload file set changed; missing={sorted(required-actual)}, "
            f"extra={sorted(actual-required)}"
        )
    started = _load_object(result_dir / "RUN_STARTED.json")
    aggregate = _load_object(result_dir / "aggregate_schedule_sensitivity.json")
    manifest = _load_object(result_dir / "PAYLOAD_MANIFEST.json")
    complete = _load_object(result_dir / "COMPLETE.json")
    for payload in (started, aggregate, manifest, complete):
        if payload.get("run_id") != RUN_ID or payload.get("protocol_id") != PROTOCOL_ID:
            raise A54ResultValidationError("run/protocol identity mismatch")
    manifest_path = result_dir / "PAYLOAD_MANIFEST.json"
    if complete.get("payload_manifest_sha256") != _sha256(manifest_path):
        raise A54ResultValidationError("COMPLETE does not bind PAYLOAD_MANIFEST")
    payloads = manifest.get("payloads")
    if not isinstance(payloads, dict) or set(payloads) != required - {
        "PAYLOAD_MANIFEST.json",
        "COMPLETE.json",
    }:
        raise A54ResultValidationError("manifest payload set changed")
    for name, metadata in payloads.items():
        if not isinstance(metadata, dict) or set(metadata) != {"bytes", "sha256"}:
            raise A54ResultValidationError(f"manifest metadata changed for {name}")
        path = result_dir / name
        if metadata["bytes"] != path.stat().st_size or metadata["sha256"] != _sha256(path):
            raise A54ResultValidationError(f"payload hash/size mismatch for {name}")

    cohort = aggregate.get("latent_cohort_count")
    if cohort != 1000:
        raise A54ResultValidationError("latent cohort count changed")
    dense_events = aggregate.get("dense_event_count")
    dense_censors = aggregate.get("dense_right_censor_count")
    common_events = aggregate.get("common_event_count")
    common_censors = aggregate.get("common_right_censor_count")
    if dense_events + dense_censors != cohort or common_events + common_censors != cohort:
        raise A54ResultValidationError("event/censor conservation failed")
    if (dense_events, dense_censors) != (common_events, common_censors):
        raise A54ResultValidationError("dense/common event-censor counts differ")
    dense_nll = _finite(
        aggregate.get("dense_mean_true_model_interval_nll"), name="dense_nll"
    )
    common_nll = _finite(
        aggregate.get("common_mean_true_model_interval_nll"), name="common_nll"
    )
    coarsened_nll = _finite(
        aggregate.get("coarsened_dense_mean_true_model_interval_nll"),
        name="coarsened_nll",
    )
    contrast = _finite(
        aggregate.get("raw_common_minus_dense_nll"), name="raw_nll_contrast"
    )
    equality_delta = _finite(
        aggregate.get("coarsened_dense_nll_minus_direct_common_nll"),
        name="coarsening_delta",
    )
    if contrast != common_nll - dense_nll or contrast >= 0.0:
        raise A54ResultValidationError("raw inspection-width NLL contrast is invalid")
    if aggregate.get("coarsened_dense_matches_direct_common") is not True:
        raise A54ResultValidationError("coarsening identity is false")
    if abs(coarsened_nll - common_nll) > 1e-15 or abs(equality_delta) > 1e-15:
        raise A54ResultValidationError("coarsened/common NLL identity failed")
    for payload in (started, aggregate, complete):
        if payload.get("project_data_read") is not False:
            raise A54ResultValidationError("project-data boundary changed")
        if payload.get("tongji_accessed") is not False:
            raise A54ResultValidationError("Tongji boundary changed")
    for key in (
        "source_gate_increment",
        "current_comparable_increment",
        "model_ready_increment",
        "interval_holdout_increment",
        "scientific_evidence_increment",
    ):
        if aggregate.get(key) != 0:
            raise A54ResultValidationError(f"{key} must remain zero")
    if complete.get("scientific_evidence_increment") != 0:
        raise A54ResultValidationError("COMPLETE scientific increment changed")
    return {
        "validation_status": "passed",
        "run_id": RUN_ID,
        "protocol_id": PROTOCOL_ID,
        "payload_manifest_sha256": _sha256(manifest_path),
        "dense_mean_true_model_interval_nll": dense_nll,
        "common_mean_true_model_interval_nll": common_nll,
        "raw_common_minus_dense_nll": contrast,
        "coarsening_identity": "passed",
        "project_data_read": False,
        "tongji_accessed": False,
        "scientific_evidence_increment": 0,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("result_dir", nargs="?", type=Path, default=DEFAULT_RESULT)
    arguments = parser.parse_args()
    print(json.dumps(validate(arguments.result_dir), indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
