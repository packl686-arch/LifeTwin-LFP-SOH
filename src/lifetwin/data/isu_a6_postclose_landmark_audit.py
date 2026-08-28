"""Aggregate-only post-close audit of ISU A6 p100 risk-set ambiguity."""

from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
from typing import Iterable, Mapping


EXPECTED_ENDPOINT_ROWS_SHA256 = (
    "90ebd51f9d858c5ae627eecb505b4e9a1d061002c0fcd1d5b22e2aa9c88f6425"
)
VARIANTS = ("primary_80", "persistence_80", "threshold_79", "threshold_81")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def classify_landmark_risk(endpoint: Mapping[str, object]) -> str:
    state = str(endpoint["state"])
    if state == "prefix_incomplete":
        return "prefix_incomplete"
    if state == "no_valid_rpt_followup_after_landmark":
        return "no_post_landmark_followup"
    if not bool(endpoint["at_risk"]):
        return "not_at_risk_or_no_anchor"
    if bool(endpoint["exact_landmark_observed"]):
        return "exact_p100_above_confirmed"
    left = endpoint["left_bound_coordinate"]
    right = endpoint["right_bound_coordinate"]
    if left is None:
        return "unresolved_missing_left_bound"
    left_value = int(left)
    if left_value >= 100:
        return "post_p100_above_confirmed"
    if right is not None and int(right) > 100:
        return "crossing_landmark_ambiguous"
    return "unresolved_pre_p100_left_bound"


def aggregate_landmark_risk_audit(
    records: Iterable[Mapping[str, object]],
) -> dict[str, object]:
    rows = list(records)
    if len(rows) != 251:
        raise ValueError("ISU A6 post-close audit requires 251 records")
    variants: dict[str, object] = {}
    for name in VARIANTS:
        endpoints = [row["variants"][name] for row in rows]  # type: ignore[index]
        classes = Counter(classify_landmark_risk(item) for item in endpoints)  # type: ignore[arg-type]
        corrected = {
            "exact_p100_above_confirmed",
            "post_p100_above_confirmed",
        }
        corrected_endpoints = [
            item
            for item in endpoints
            if classify_landmark_risk(item) in corrected  # type: ignore[arg-type]
        ]
        corrected_events = [
            item
            for item in corrected_endpoints
            if item["censor_type"] == "interval"  # type: ignore[index]
        ]
        corrected_right = [
            item
            for item in corrected_endpoints
            if item["censor_type"] == "right"  # type: ignore[index]
        ]
        variants[name] = {
            "flow_counts": dict(sorted(classes.items())),
            "flow_count_sum": sum(classes.values()),
            "crossing_landmark_ambiguous_count": classes[
                "crossing_landmark_ambiguous"
            ],
            "risk_set_confirmed_count": len(corrected_endpoints),
            "confirmed_interval_event_count": len(corrected_events),
            "confirmed_right_censor_count": len(corrected_right),
            "confirmed_support_status_diagnostic": (
                "sufficient_25_25"
                if len(corrected_endpoints) >= 25 and len(corrected_events) >= 25
                else "insufficient_25_25"
            ),
        }
    return {
        "run_id": "ISU_A6_POSTCLOSE_LANDMARK_RISK_AUDIT_20260824",
        "computation_status": "completed",
        "scientific_gate_status": "diagnostic_not_countable",
        "input_A6_preserved": True,
        "record_count": len(rows),
        "variants": variants,
        "individual_identities_exported": False,
        "A6_source_family_count_increment": 0,
        "training_authorized": False,
    }


def audit_isu_a6_endpoint_file(path: str | Path) -> dict[str, object]:
    source = Path(path)
    if _sha256(source) != EXPECTED_ENDPOINT_ROWS_SHA256:
        raise ValueError("ISU A6 endpoint-row hash drifted")
    records: list[dict[str, object]] = []
    with source.open(encoding="utf-8") as stream:
        for line in stream:
            value = json.loads(line)
            if not isinstance(value, dict):
                raise ValueError("ISU A6 endpoint row is not an object")
            records.append(value)
    return aggregate_landmark_risk_audit(records)

