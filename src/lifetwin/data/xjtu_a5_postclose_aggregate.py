"""Aggregate-only post-close audit of the restricted XJTU A5 truth vault."""

from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
from typing import Any, Sequence

import numpy as np


VARIANTS = ("primary_80", "persistence_80", "threshold_79", "threshold_81")
STRUCTURAL_STATES = frozenset(
    {
        "reference_observations_below_5",
        "exact_p100_test_capacity_missing",
        "no_test_capacity_followup_after_p100",
    }
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_restricted_xjtu_records(
    custody_directory: str | Path,
    *,
    expected_rule_bundle_sha256: str,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    directory = Path(custody_directory)
    manifest_path = directory / "custody_manifest.json"
    truth_path = directory / "restricted_interval_truth_vault.jsonl"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest["source_rule_bundle_sha256"] != expected_rule_bundle_sha256:
        raise ValueError("XJTU custody rule bundle drifted")
    expected = manifest["files"][truth_path.name]
    if expected["sha256"] != _sha256(truth_path) or expected["size_bytes"] != truth_path.stat().st_size:
        raise ValueError("XJTU restricted truth vault hash drifted")
    records: list[dict[str, Any]] = []
    with truth_path.open(encoding="utf-8") as stream:
        for line in stream:
            if line.strip():
                value = json.loads(line)
                if not isinstance(value, dict):
                    raise ValueError("XJTU restricted record is not an object")
                records.append(value)
    if len(records) != manifest["row_count"] or len(records) != 55:
        raise ValueError("XJTU restricted row count drifted")
    opaque = [str(record["opaque_cell_id"]) for record in records]
    if len(opaque) != len(set(opaque)):
        raise ValueError("XJTU opaque ids are not unique")
    return records, {
        "custody_manifest_sha256": _sha256(manifest_path),
        "restricted_truth_vault_sha256": expected["sha256"],
        "restricted_row_count": len(records),
    }


def _shift(values: Sequence[float]) -> dict[str, int | float | None]:
    array = np.asarray(values, dtype=float)
    return {
        "n": int(array.size),
        "median": float(np.median(array)) if array.size else None,
        "q90_abs": float(np.quantile(np.abs(array), 0.9)) if array.size else None,
        "max_abs": float(np.max(np.abs(array))) if array.size else None,
    }


def _cohort_summary(records: Sequence[dict[str, Any]]) -> dict[str, object]:
    result: dict[str, object] = {}
    primary_risk = {
        str(record["opaque_cell_id"])
        for record in records
        if record["primary_80"]["at_risk_p100"]
    }
    for variant in VARIANTS:
        endpoints = [record[variant] for record in records]
        state_counts = Counter(str(item["qualification_state"]) for item in endpoints)
        risk = {
            str(record["opaque_cell_id"])
            for record in records
            if record[variant]["at_risk_p100"]
        }
        structural = sum(state_counts[state] for state in STRUCTURAL_STATES)
        endpoint_dependent = state_counts["not_at_risk_at_p100"]
        eligible = len(records) - structural - endpoint_dependent
        result[variant] = {
            "qualification_state_counts": dict(sorted(state_counts.items())),
            "qualification_state_count_sum": sum(state_counts.values()),
            "structural_or_measurement_ineligible_count": structural,
            "endpoint_dependent_not_at_risk_count": endpoint_dependent,
            "eligible_event_or_censor_count": eligible,
            "risk_set_count": len(risk),
            "risk_set_overlap_with_primary80_count": len(risk & primary_risk),
            "risk_set_added_vs_primary80_count": len(risk - primary_risk),
            "risk_set_removed_vs_primary80_count": len(primary_risk - risk),
        }
    for variant in ("persistence_80", "threshold_79", "threshold_81"):
        left: list[float] = []
        right: list[float] = []
        classification_changes = 0
        fixed_primary_states: Counter[str] = Counter()
        for record in records:
            primary = record["primary_80"]
            comparator = record[variant]
            if not primary["at_risk_p100"]:
                continue
            fixed_primary_states[str(comparator["qualification_state"])] += 1
            if primary["censor_type"] != comparator["censor_type"]:
                classification_changes += 1
            if primary["censor_type"] == comparator["censor_type"] == "interval":
                left.append(
                    float(
                        comparator["left_bound_coordinate"]
                        - primary["left_bound_coordinate"]
                    )
                )
                right.append(
                    float(
                        comparator["right_bound_coordinate"]
                        - primary["right_bound_coordinate"]
                    )
                )
        result[variant]["fixed_primary80_risk_set"] = {
            "count": len(primary_risk),
            "comparator_state_counts": dict(sorted(fixed_primary_states.items())),
            "censor_type_change_count": classification_changes,
            "left_bound_shift": _shift(left),
            "right_bound_shift": _shift(right),
        }
    return result


def aggregate_xjtu_postclose(
    records: list[dict[str, Any]],
    *,
    custody_evidence: dict[str, Any],
) -> dict[str, object]:
    primary = _cohort_summary(records)
    sensitivity = _cohort_summary(
        [record for record in records if record["proxy_exposure_flag"] is None]
    )
    for variant in VARIANTS:
        if primary[variant]["qualification_state_count_sum"] != 55:
            raise ValueError("XJTU primary qualification-state conservation failed")
        if sensitivity[variant]["qualification_state_count_sum"] != 54:
            raise ValueError("XJTU sensitivity qualification-state conservation failed")
    return {
        "schema_version": "lifetwin.xjtu_a5_postclose_aggregate.v1",
        "analysis_timing": "post_A4_and_post_A5_support_result_descriptive_only",
        "execution_status": "completed",
        "computation_status": "completed",
        "scientific_gate_status": "failed_support_gate_preserved",
        "pre_known_support_bound": {
            "A4_54_cell_at_risk": 0,
            "A5_restored_cell_count": 1,
            "A5_primary_at_risk_upper_bound": 1,
            "known_before_A5_run_launch": True,
        },
        "primary_55": primary,
        "exclusion_sensitivity_54": sensitivity,
        "custody_evidence": custody_evidence,
        "individual_rows_or_ids_exported": False,
        "holdout_family_count_increment": 0,
        "same_run_retry_allowed": False,
        "training_authorized": False,
        "scoring_authorized": False,
    }
