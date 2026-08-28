"""Deterministic A7 correction of the completed ISU A6 p100 risk set."""

from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
from typing import Mapping, Sequence

import numpy as np

from lifetwin.data.isu_a6_postclose_landmark_audit import (
    EXPECTED_ENDPOINT_ROWS_SHA256,
    VARIANTS,
    classify_landmark_risk,
)


CONFIRMED_CLASSES = frozenset(
    {"exact_p100_above_confirmed", "post_p100_above_confirmed"}
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def correct_isu_a7_endpoint(endpoint: Mapping[str, object]) -> dict[str, object]:
    risk_class = classify_landmark_risk(endpoint)
    retained = risk_class in CONFIRMED_CLASSES
    censor_type = endpoint["censor_type"] if retained else None
    left = endpoint["left_bound_coordinate"] if retained else None
    right = endpoint["right_bound_coordinate"] if retained else None
    width = endpoint["event_interval_width"] if retained else None
    if censor_type == "interval" and left is not None and right is not None:
        if int(left) < 100 < int(right):
            raise ValueError("A7 retained a crossing-landmark interval")
    return {
        "endpoint_id": f"A7_{endpoint['endpoint_id']}",
        "landmark_coordinate": 100,
        "reference_capacity_Ah": endpoint["reference_capacity_Ah"],
        "threshold_fraction": endpoint["threshold_fraction"],
        "threshold_capacity_Ah": endpoint["threshold_capacity_Ah"],
        "persistence_required": endpoint["persistence_required"],
        "risk_confirmation_class": risk_class,
        "at_risk": retained,
        "censor_type": censor_type,
        "left_bound_coordinate": left,
        "right_bound_coordinate": right,
        "event_interval_width": width,
        "first_crossing_recovery_observed": (
            endpoint["first_crossing_recovery_observed"] if retained else False
        ),
        "state": (
            str(endpoint["state"])
            if retained
            else f"A7_excluded_{risk_class}"
        ),
        "source_A6_endpoint_preserved_separately": True,
    }


def transform_isu_a7_record(record: Mapping[str, object]) -> dict[str, object]:
    original_variants = record["variants"]
    if not isinstance(original_variants, Mapping):
        raise ValueError("ISU A6 variants are missing")
    corrected = {
        name: correct_isu_a7_endpoint(original_variants[name])  # type: ignore[arg-type]
        for name in VARIANTS
    }
    return {
        "source_family_id": record["source_family_id"],
        "campaign_id": record["campaign_id"],
        "physical_cell_id": record["physical_cell_id"],
        "measurement_class": record["measurement_class"],
        "coordinate_class": record["coordinate_class"],
        "reference_capacity_Ah": record["reference_capacity_Ah"],
        "post_result_forward_landmark_risk_correction": True,
        "A6_original_variants": original_variants,
        "A7_variants": corrected,
    }


def load_and_transform_isu_a7(path: str | Path) -> list[dict[str, object]]:
    source = Path(path)
    if _sha256(source) != EXPECTED_ENDPOINT_ROWS_SHA256:
        raise ValueError("ISU A7 input hash drifted")
    records: list[dict[str, object]] = []
    with source.open(encoding="utf-8") as stream:
        for line in stream:
            value = json.loads(line)
            if not isinstance(value, dict):
                raise ValueError("ISU A7 input row is not an object")
            records.append(transform_isu_a7_record(value))
    if len(records) != 251:
        raise ValueError("ISU A7 must conserve all 251 records")
    if len({str(row["physical_cell_id"]) for row in records}) != 251:
        raise ValueError("ISU A7 physical identities are not unique")
    return records


def _summary(records: Sequence[dict[str, object]], variant: str) -> dict[str, object]:
    endpoints = [record["A7_variants"][variant] for record in records]  # type: ignore[index]
    classes = Counter(str(item["risk_confirmation_class"]) for item in endpoints)  # type: ignore[index]
    at_risk = [item for item in endpoints if item["at_risk"]]  # type: ignore[index]
    events = [item for item in at_risk if item["censor_type"] == "interval"]  # type: ignore[index]
    censored = [item for item in at_risk if item["censor_type"] == "right"]  # type: ignore[index]
    widths = np.asarray([item["event_interval_width"] for item in events], dtype=float)  # type: ignore[index]
    crossing = [
        item
        for item in events
        if int(item["left_bound_coordinate"]) < 100 < int(item["right_bound_coordinate"])  # type: ignore[index]
    ]
    if crossing:
        raise ValueError("A7 crossing-landmark invariant failed")
    return {
        "p100_at_risk_count": len(at_risk),
        "p100_interval_event_count": len(events),
        "p100_right_censor_count": len(censored),
        "risk_confirmation_flow_counts": dict(sorted(classes.items())),
        "risk_confirmation_flow_count_sum": sum(classes.values()),
        "retained_crossing_landmark_interval_count": len(crossing),
        "interval_width_median": float(np.median(widths)) if widths.size else None,
        "interval_width_q90": float(np.quantile(widths, 0.9)) if widths.size else None,
        "interval_width_max": float(np.max(widths)) if widths.size else None,
        "support_status": (
            "sufficient_25_25"
            if len(at_risk) >= 25 and len(events) >= 25
            else "insufficient_25_25"
        ),
    }


def aggregate_isu_a7(records: Sequence[dict[str, object]]) -> dict[str, object]:
    if len(records) != 251:
        raise ValueError("ISU A7 aggregate requires 251 records")
    variants = {name: _summary(records, name) for name in VARIANTS}
    for result in variants.values():
        if result["risk_confirmation_flow_count_sum"] != 251:
            raise ValueError("ISU A7 flow conservation failed")
    primary = variants["primary_80"]
    passed = primary["support_status"] == "sufficient_25_25"
    return {
        "run_id": "ISU_INTERVAL_RECERTIFICATION_A7_A1",
        "execution_status": "completed",
        "computation_status": "completed",
        "scientific_gate_status": (
            "passed_support_gate_post_result_forward_correction"
            if passed
            else "failed_support_gate_post_result_forward_correction"
        ),
        "support_status": primary["support_status"],
        "source_family_id": "UCONN_ISU_ILCC_AGING",
        "role": "development_only",
        "physical_cell_count": len(records),
        "estimand": "observation_defined_capacity_threshold_crossing_interval",
        "post_result_forward_landmark_risk_correction": True,
        "variants": variants,
        "source_family_count_increment": int(passed),
        "model_performance_evidence": False,
        "training_authorized": False,
    }

