"""Frozen NASA Ames ageing qualification for the LifeTwin Q1 V2 protocol.

The module deliberately separates three operations:

1. validate and hash the pre-outcome source-specific rule;
2. derive a common 2.7 V capacity observation from raw discharge traces; and
3. report source qualification without treating NASA campaigns as independent
   source families.
"""

from __future__ import annotations

from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

import numpy as np
from scipy.io import loadmat

from lifetwin.data.nasa_extracted_metadata import audit_nasa_extracted_metadata
from lifetwin.experiments.q1_protocol_v2 import (
    ProtocolValidationError,
    validate_amendment_a1,
    validate_protocol_bundle,
)


RULE_FILES = (
    "NASA_AMES_AGING_QUALIFICATION_RULE_V2_0_20260823.json",
    "NASA_AMES_AGING_QUALIFICATION_RULE_V2_0_20260823.md",
    "NASA_AMES_AGING_RULE_KNOWN_INFORMATION_20260823.md",
)
RULE_RECEIPT = "NASA_AMES_AGING_QUALIFICATION_RULE_V2_0_RECEIPT.json"


class NasaAmesQualificationError(ValueError):
    """Raised when the frozen source rule or source snapshot is violated."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise NasaAmesQualificationError(message)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _json_sha256(value: object) -> str:
    payload = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def validate_nasa_ames_aging_rule(protocol_dir: str | Path) -> dict[str, Any]:
    """Validate the forward source rule against the frozen V2 and A1 bundles."""

    directory = Path(protocol_dir).resolve()
    base_live = validate_protocol_bundle(directory)
    a1_live = validate_amendment_a1(directory)
    missing = [name for name in RULE_FILES if not (directory / name).is_file()]
    _require(not missing, f"missing NASA ageing rule files: {missing}")
    rule = json.loads((directory / RULE_FILES[0]).read_text(encoding="utf-8"))

    _require(
        rule["rule_id"]
        == "LIFETWIN_Q1_V2_NASA_AMES_AGING_QUALIFICATION_20260823",
        "NASA rule id changed",
    )
    _require(
        rule["base_protocol_bundle_sha256"] == base_live["bundle_sha256"],
        "NASA rule base protocol hash changed",
    )
    _require(
        rule["amendment_a1_bundle_sha256"]
        == a1_live["amendment_bundle_sha256"],
        "NASA rule A1 hash changed",
    )
    _require(rule["source_family_id"] == "NASA_AMES_18650", "source family")
    _require(rule["role"] == "prior_exposed_development_only", "NASA role")
    _require(not rule["can_be_holdout"], "NASA cannot be a holdout")

    known = rule["known_information_at_rule_freeze"]
    _require(
        not known["ordinary_aging_mat_numeric_arrays_loaded"],
        "ordinary ageing arrays must be unopened at rule freeze",
    )
    _require(
        known["four_cell_third_party_csv_outcomes_seen_previously"],
        "prior four-cell exposure must be retained",
    )
    _require(
        known["random_walk_mat_arrays_deserialized_after_a1_for_step_comment_audit"],
        "Random-Walk access must be disclosed",
    )

    snapshot = rule["snapshot"]
    _require(snapshot["expected_mat_file_count"] == 38, "MAT file count")
    _require(snapshot["expected_unique_physical_cell_count"] == 34, "cell count")
    _require(
        snapshot["expected_duplicate_physical_ids"]
        == ["B0025", "B0026", "B0027", "B0028"],
        "duplicate identities",
    )

    coordinate = rule["cycle_coordinate"]
    _require(coordinate["operation_type"] == "discharge", "cycle operation")
    _require(not coordinate["outcome_dependent_renumbering"], "renumbering")
    _require(
        coordinate["missing_or_rejected_operation_still_consumes_cycle_index"],
        "failed trace indexing",
    )

    capacity = rule["capacity_observation"]
    _require(capacity["cutoff_voltage_v"] == 2.7, "capacity cutoff")
    _require(not capacity["interpolate_crossing"], "crossing interpolation")
    _require(not capacity["source_capacity_field_used_as_primary"], "source label")
    _require(not capacity["fallback_if_trace_ineligible"], "capacity fallback")

    endpoint = rule["endpoint"]
    _require(endpoint["primary_landmark"] == 100, "primary landmark")
    _require(endpoint["secondary_landmark"] == 50, "secondary landmark")
    _require(endpoint["threshold_fraction"] == 0.8, "L80 threshold")
    _require(not endpoint["interpolation"], "endpoint interpolation")
    _require(not endpoint["extrapolation"], "endpoint extrapolation")
    _require(not endpoint["imported_life_label"], "imported label")

    campaign_cells = [
        cell_id
        for campaign in rule["campaigns"]
        for cell_id in campaign["cell_ids"]
    ]
    _require(len(campaign_cells) == 34, "campaign cell count")
    _require(len(set(campaign_cells)) == 34, "campaign cells must be unique")
    expected_ids = {
        "B0005",
        "B0006",
        "B0007",
        "B0018",
        *{f"B{index:04d}" for index in range(25, 35)},
        "B0036",
        *{f"B{index:04d}" for index in range(38, 57)},
    }
    _require(set(campaign_cells) == expected_ids, "campaign identity coverage")

    random_walk = rule["random_walk_disposition"]
    _require(not random_walk["included_in_this_rule"], "Random-Walk exclusion")
    _require("cycle_zero" in random_walk["reason"], "cycle-zero disclosure")

    hashes = {name: _sha256(directory / name) for name in RULE_FILES}
    material = (
        base_live["bundle_sha256"]
        + "\n"
        + a1_live["amendment_bundle_sha256"]
        + "\n"
        + "".join(f"{name}\0{hashes[name]}\n" for name in sorted(hashes))
    )
    return {
        "rule_id": rule["rule_id"],
        "rule_bundle_sha256": hashlib.sha256(material.encode("utf-8")).hexdigest(),
        "base_protocol_bundle_sha256": base_live["bundle_sha256"],
        "amendment_a1_bundle_sha256": a1_live["amendment_bundle_sha256"],
        "files": hashes,
        "assertions": {
            "ordinary_ageing_numeric_unopened_at_rule_freeze": True,
            "prior_four_cell_exposure_disclosed": True,
            "random_walk_schema_access_disclosed": True,
            "nasa_development_only": True,
            "common_2p7v_raw_trace_endpoint": True,
            "no_crossing_interpolation": True,
            "no_source_capacity_fallback": True,
            "raw_cycle_index_preserved": True,
            "p100_primary": True,
            "random_walk_excluded_from_this_rule": True,
        },
        "decision": "nasa_ageing_rule_frozen_numeric_qualification_may_start_development_only",
    }


def write_nasa_ames_aging_rule_receipt(
    protocol_dir: str | Path,
    output_path: str | Path,
) -> dict[str, Any]:
    receipt = validate_nasa_ames_aging_rule(protocol_dir)
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return receipt


def standardized_capacity_to_cutoff(
    time_s: Sequence[float] | np.ndarray,
    current_a: Sequence[float] | np.ndarray,
    voltage_v: Sequence[float] | np.ndarray,
    *,
    cutoff_voltage_v: float = 2.7,
    maximum_capacity_ah: float = 3.5,
) -> dict[str, Any]:
    """Integrate absolute current through the first observed cutoff crossing.

    The function never interpolates the crossing and never repairs or sorts a
    time vector. It returns a reason instead of silently substituting another
    capacity field.
    """

    try:
        time = np.asarray(time_s, dtype=float).reshape(-1)
        current = np.asarray(current_a, dtype=float).reshape(-1)
        voltage = np.asarray(voltage_v, dtype=float).reshape(-1)
    except (TypeError, ValueError):
        return {"eligible": False, "reason": "array_conversion_failed"}
    if not (len(time) == len(current) == len(voltage)):
        return {"eligible": False, "reason": "array_length_mismatch"}
    if len(time) < 2:
        return {"eligible": False, "reason": "fewer_than_two_samples"}
    if not (
        np.isfinite(time).all()
        and np.isfinite(current).all()
        and np.isfinite(voltage).all()
    ):
        return {"eligible": False, "reason": "nonfinite_value"}
    if np.any(np.diff(time) < 0.0):
        return {"eligible": False, "reason": "time_decreases"}
    if not voltage[0] > cutoff_voltage_v:
        return {"eligible": False, "reason": "starts_at_or_below_cutoff"}
    crossing_indices = np.flatnonzero(voltage <= cutoff_voltage_v)
    if crossing_indices.size == 0:
        return {"eligible": False, "reason": "cutoff_not_observed"}
    crossing_index = int(crossing_indices[0])
    if crossing_index < 1:
        return {"eligible": False, "reason": "crossing_has_fewer_than_two_samples"}
    observed_time = time[: crossing_index + 1]
    observed_current = current[: crossing_index + 1]
    elapsed = float(observed_time[-1] - observed_time[0])
    if elapsed <= 0.0:
        return {"eligible": False, "reason": "nonpositive_elapsed_time"}
    capacity_ah = float(np.trapezoid(np.abs(observed_current), observed_time) / 3600.0)
    if not np.isfinite(capacity_ah) or capacity_ah <= 0.0:
        return {"eligible": False, "reason": "nonpositive_capacity"}
    if capacity_ah > maximum_capacity_ah:
        return {"eligible": False, "reason": "capacity_above_frozen_maximum"}
    return {
        "eligible": True,
        "reason": "qualified",
        "capacity_ah": capacity_ah,
        "crossing_index": crossing_index,
        "sample_count_through_crossing": crossing_index + 1,
        "elapsed_time_through_crossing_s": elapsed,
    }


def derive_landmark_outcome(
    capacities_by_cycle: Mapping[int, float],
    *,
    landmark: int,
    threshold_fraction: float = 0.8,
) -> dict[str, Any]:
    """Apply the frozen conditional-at-landmark L80 rule."""

    capacities = {
        int(cycle): float(value)
        for cycle, value in capacities_by_cycle.items()
        if np.isfinite(float(value))
    }
    baseline = [capacities[i] for i in range(1, 11) if i in capacities]
    if not baseline:
        return {
            "landmark": landmark,
            "reference_capacity_ah": None,
            "baseline_qualifying_count": 0,
            "baseline_min5_sensitivity": False,
            "at_risk": False,
            "evaluable_after_landmark": False,
            "event_observed": False,
            "event_or_censor_cycle": None,
            "reason": "reference_capacity_missing",
        }
    reference = float(np.median(np.asarray(baseline, dtype=float)))
    threshold = threshold_fraction * reference
    if landmark not in capacities:
        return {
            "landmark": landmark,
            "reference_capacity_ah": reference,
            "baseline_qualifying_count": len(baseline),
            "baseline_min5_sensitivity": len(baseline) >= 5,
            "threshold_capacity_ah": threshold,
            "at_risk": False,
            "evaluable_after_landmark": False,
            "event_observed": False,
            "event_or_censor_cycle": None,
            "reason": "exact_landmark_capacity_missing",
        }
    prior_crossings = [
        cycle
        for cycle, value in capacities.items()
        if 11 <= cycle <= landmark and value <= threshold
    ]
    if prior_crossings:
        return {
            "landmark": landmark,
            "reference_capacity_ah": reference,
            "baseline_qualifying_count": len(baseline),
            "baseline_min5_sensitivity": len(baseline) >= 5,
            "threshold_capacity_ah": threshold,
            "at_risk": False,
            "evaluable_after_landmark": False,
            "event_observed": False,
            "event_or_censor_cycle": min(prior_crossings),
            "reason": "threshold_crossed_by_landmark",
        }
    follow_up = sorted(
        (cycle, value) for cycle, value in capacities.items() if cycle > landmark
    )
    if not follow_up:
        return {
            "landmark": landmark,
            "reference_capacity_ah": reference,
            "baseline_qualifying_count": len(baseline),
            "baseline_min5_sensitivity": len(baseline) >= 5,
            "threshold_capacity_ah": threshold,
            "at_risk": True,
            "evaluable_after_landmark": False,
            "event_observed": False,
            "event_or_censor_cycle": landmark,
            "reason": "no_qualifying_post_landmark_followup",
        }
    event_cycles = [cycle for cycle, value in follow_up if value <= threshold]
    event_observed = bool(event_cycles)
    endpoint_cycle = min(event_cycles) if event_observed else follow_up[-1][0]
    return {
        "landmark": landmark,
        "reference_capacity_ah": reference,
        "baseline_qualifying_count": len(baseline),
        "baseline_min5_sensitivity": len(baseline) >= 5,
        "threshold_capacity_ah": threshold,
        "at_risk": True,
        "evaluable_after_landmark": True,
        "event_observed": event_observed,
        "event_or_censor_cycle": endpoint_cycle,
        "reason": "event_observed" if event_observed else "right_censored",
    }


def _as_operations(value: object) -> list[Mapping[str, Any]]:
    if isinstance(value, Mapping):
        return [value]
    if isinstance(value, np.ndarray):
        items = value.reshape(-1).tolist()
    elif isinstance(value, (list, tuple)):
        items = list(value)
    else:
        raise NasaAmesQualificationError("MAT cycle payload is not an operation array")
    _require(all(isinstance(item, Mapping) for item in items), "MAT operation type")
    return items


def _optional_scalar(value: object) -> float | None:
    try:
        array = np.asarray(value, dtype=float).reshape(-1)
    except (TypeError, ValueError):
        return None
    if array.size != 1 or not np.isfinite(array[0]):
        return None
    return float(array[0])


def _campaign_by_cell(rule: Mapping[str, Any]) -> dict[str, str]:
    return {
        str(cell_id): str(campaign["campaign_id"])
        for campaign in rule["campaigns"]
        for cell_id in campaign["cell_ids"]
    }


def qualify_nasa_ames_aging(
    source_directory: str | Path,
    protocol_directory: str | Path,
) -> dict[str, Any]:
    """Load the pinned 34-cell snapshot and derive V2 qualification records."""

    source_root = Path(source_directory).resolve()
    protocol_dir = Path(protocol_directory).resolve()
    rule_receipt = validate_nasa_ames_aging_rule(protocol_dir)
    frozen_receipt_path = protocol_dir / RULE_RECEIPT
    _require(frozen_receipt_path.is_file(), "NASA rule receipt missing")
    frozen_receipt = json.loads(frozen_receipt_path.read_text(encoding="utf-8"))
    _require(
        frozen_receipt["rule_bundle_sha256"] == rule_receipt["rule_bundle_sha256"],
        "NASA rule changed after receipt",
    )
    rule = json.loads((protocol_dir / RULE_FILES[0]).read_text(encoding="utf-8"))
    campaign_by_cell = _campaign_by_cell(rule)

    metadata = audit_nasa_extracted_metadata(source_root)
    _require(metadata["status"] == "passed", "NASA metadata intake failed")
    _require(metadata["mat_file_count"] == 38, "NASA physical MAT count changed")
    _require(
        metadata["unique_physical_battery_count"] == 34,
        "NASA physical identity count changed",
    )
    canonical_rows = [
        row
        for row in metadata["physical_identity_rows"]
        if row["canonical_or_duplicate"] == "canonical"
    ]
    _require(len(canonical_rows) == 34, "NASA canonical identity count")

    cell_rows: list[dict[str, Any]] = []
    operation_rows: list[dict[str, Any]] = []
    qc_total: Counter[str] = Counter()
    for identity in sorted(canonical_rows, key=lambda row: row["physical_battery_id"]):
        cell_id = str(identity["physical_battery_id"])
        _require(cell_id in campaign_by_cell, f"campaign missing for {cell_id}")
        path = source_root / str(identity["relative_path"])
        loaded = loadmat(path, simplify_cells=True, variable_names=[cell_id])
        _require(cell_id in loaded, f"top-level variable missing for {cell_id}")
        payload = loaded[cell_id]
        _require(isinstance(payload, Mapping), f"top-level payload for {cell_id}")
        _require("cycle" in payload, f"cycle field missing for {cell_id}")
        operations = _as_operations(payload["cycle"])

        capacities: dict[int, float] = {}
        discharge_index = 0
        qc_cell: Counter[str] = Counter()
        for raw_operation_index, operation in enumerate(operations, start=1):
            operation_type = str(operation.get("type", "")).strip().lower()
            if operation_type != "discharge":
                continue
            discharge_index += 1
            data = operation.get("data")
            if not isinstance(data, Mapping):
                result: dict[str, Any] = {
                    "eligible": False,
                    "reason": "discharge_data_missing",
                }
            else:
                result = standardized_capacity_to_cutoff(
                    data.get("Time", []),
                    data.get("Current_measured", []),
                    data.get("Voltage_measured", []),
                    cutoff_voltage_v=float(
                        rule["capacity_observation"]["cutoff_voltage_v"]
                    ),
                    maximum_capacity_ah=float(
                        rule["capacity_quality_gate"]["maximum_capacity_ah"]
                    ),
                )
            reason = str(result["reason"])
            qc_cell[reason] += 1
            qc_total[reason] += 1
            source_capacity = (
                _optional_scalar(data.get("Capacity"))
                if isinstance(data, Mapping) and "Capacity" in data
                else None
            )
            capacity = result.get("capacity_ah")
            if bool(result["eligible"]):
                capacities[discharge_index] = float(capacity)
            operation_rows.append(
                {
                    "cell_id": cell_id,
                    "campaign_id": campaign_by_cell[cell_id],
                    "raw_operation_index": raw_operation_index,
                    "discharge_cycle_index": discharge_index,
                    "capacity_eligible": bool(result["eligible"]),
                    "capacity_reason": reason,
                    "standardized_capacity_ah": capacity,
                    "source_capacity_audit_ah": source_capacity,
                    "source_capacity_minus_standardized_ah": (
                        source_capacity - float(capacity)
                        if source_capacity is not None and capacity is not None
                        else None
                    ),
                }
            )

        p50 = derive_landmark_outcome(capacities, landmark=50)
        p100 = derive_landmark_outcome(capacities, landmark=100)
        cell_rows.append(
            {
                "source_family_id": rule["source_family_id"],
                "campaign_id": campaign_by_cell[cell_id],
                "cell_id": cell_id,
                "canonical_relative_path": str(identity["relative_path"]),
                "source_sha256": str(identity["sha256"]),
                "total_discharge_operations": discharge_index,
                "qualifying_capacity_observations": len(capacities),
                "capacity_qc_failure_count": discharge_index - len(capacities),
                "baseline_qualifying_count": p100["baseline_qualifying_count"],
                "baseline_min5_sensitivity": p100["baseline_min5_sensitivity"],
                "reference_capacity_ah": p100["reference_capacity_ah"],
                "p50_at_risk": p50["at_risk"],
                "p50_evaluable": p50["evaluable_after_landmark"],
                "p50_event_observed": p50["event_observed"],
                "p50_event_or_censor_cycle": p50["event_or_censor_cycle"],
                "p50_reason": p50["reason"],
                "p100_at_risk": p100["at_risk"],
                "p100_evaluable": p100["evaluable_after_landmark"],
                "p100_event_observed": p100["event_observed"],
                "p100_event_or_censor_cycle": p100["event_or_censor_cycle"],
                "p100_reason": p100["reason"],
                "qc_reason_counts_json": json.dumps(
                    dict(sorted(qc_cell.items())), separators=(",", ":")
                ),
            }
        )

    p100_at_risk = sum(bool(row["p100_at_risk"]) for row in cell_rows)
    p100_evaluable = sum(bool(row["p100_evaluable"]) for row in cell_rows)
    p100_events = sum(bool(row["p100_event_observed"]) for row in cell_rows)
    p50_at_risk = sum(bool(row["p50_at_risk"]) for row in cell_rows)
    p50_events = sum(bool(row["p50_event_observed"]) for row in cell_rows)
    gate = rule["family_gate"]
    ageing_subcohort_gate_passed = (
        p100_at_risk >= int(gate["minimum_at_risk_cells_p100"])
        and p100_events >= int(gate["minimum_observed_post_p100_events"])
    )

    per_campaign: list[dict[str, Any]] = []
    for campaign in rule["campaigns"]:
        campaign_id = str(campaign["campaign_id"])
        rows = [row for row in cell_rows if row["campaign_id"] == campaign_id]
        per_campaign.append(
            {
                "campaign_id": campaign_id,
                "cell_count": len(rows),
                "p100_at_risk_count": sum(bool(row["p100_at_risk"]) for row in rows),
                "p100_evaluable_count": sum(bool(row["p100_evaluable"]) for row in rows),
                "p100_event_count": sum(
                    bool(row["p100_event_observed"]) for row in rows
                ),
                "p50_at_risk_count": sum(bool(row["p50_at_risk"]) for row in rows),
                "p50_event_count": sum(bool(row["p50_event_observed"]) for row in rows),
            }
        )

    snapshot_rows = [
        {
            "cell_id": row["physical_battery_id"],
            "relative_path": row["relative_path"],
            "byte_count": row["byte_count"],
            "sha256": row["sha256"],
        }
        for row in sorted(canonical_rows, key=lambda item: item["physical_battery_id"])
    ]
    summary = {
        "status": "passed",
        "rule_id": rule["rule_id"],
        "rule_bundle_sha256": rule_receipt["rule_bundle_sha256"],
        "source_family_id": rule["source_family_id"],
        "evidence_role": rule["role"],
        "source_snapshot_sha256": _json_sha256(snapshot_rows),
        "counts": {
            "physical_mat_files": metadata["mat_file_count"],
            "unique_physical_cells": len(cell_rows),
            "campaigns": len(per_campaign),
            "discharge_operations": len(operation_rows),
            "qualifying_capacity_observations": sum(
                int(row["qualifying_capacity_observations"]) for row in cell_rows
            ),
            "p50_at_risk_cells": p50_at_risk,
            "p50_observed_events": p50_events,
            "p100_at_risk_cells": p100_at_risk,
            "p100_evaluable_cells": p100_evaluable,
            "p100_observed_events": p100_events,
        },
        "capacity_qc_reason_counts": dict(sorted(qc_total.items())),
        "per_campaign": per_campaign,
        "gate": {
            "minimum_at_risk_cells_p100": gate["minimum_at_risk_cells_p100"],
            "minimum_observed_post_p100_events": gate[
                "minimum_observed_post_p100_events"
            ],
            "ageing_subcohort_gate_passed": ageing_subcohort_gate_passed,
            "nasa_family_qualified": ageing_subcohort_gate_passed,
            "campaigns_counted_as_independent_families": False,
        },
        "rights_boundary": rule["rights_boundary"],
        "random_walk_included": False,
        "tongji_accessed": False,
    }
    return {
        "summary": summary,
        "cell_rows": cell_rows,
        "operation_rows": operation_rows,
        "snapshot_rows": snapshot_rows,
    }


def _write_csv(path: Path, rows: Iterable[Mapping[str, Any]]) -> None:
    materialized = list(rows)
    if not materialized:
        raise NasaAmesQualificationError(f"cannot write empty CSV: {path.name}")
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(materialized[0]))
        writer.writeheader()
        writer.writerows(materialized)


def write_nasa_ames_aging_qualification(
    source_directory: str | Path,
    protocol_directory: str | Path,
    output_directory: str | Path,
) -> dict[str, Any]:
    """Write an immutable qualification artifact directory."""

    output = Path(output_directory)
    if output.exists():
        raise FileExistsError(f"NASA qualification output exists: {output}")
    result = qualify_nasa_ames_aging(source_directory, protocol_directory)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.mkdir(exist_ok=False)
    (output / "aggregate_qualification.json").write_text(
        json.dumps(result["summary"], indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    _write_csv(output / "cell_qualification_development_only.csv", result["cell_rows"])
    _write_csv(output / "capacity_operation_audit_development_only.csv", result["operation_rows"])
    _write_csv(output / "canonical_source_snapshot.csv", result["snapshot_rows"])

    counts = result["summary"]["counts"]
    gate = result["summary"]["gate"]
    decision = (
        "NASA ageing alone passes the frozen p100 family gate."
        if gate["ageing_subcohort_gate_passed"]
        else "NASA ageing does not pass the frozen p100 family gate; no threshold was lowered."
    )
    report = f"""# NASA Ames ageing V2 qualification

Status: completed, prior-exposed development evidence only

The 38 MAT files resolved to {counts['unique_physical_cells']} physical cells in
{counts['campaigns']} campaigns. A total of {counts['discharge_operations']}
raw discharge operations were indexed and {counts['qualifying_capacity_observations']}
produced a qualifying, non-interpolated 2.7 V capacity observation.

At p100, {counts['p100_at_risk_cells']} cells were at risk,
{counts['p100_evaluable_cells']} had post-landmark follow-up, and
{counts['p100_observed_events']} had an observed L80 event. {decision}

Campaigns remain nested within one NASA source family. The raw MAT files and
individual capacity trajectories are not public-release artifacts. The official
catalog is public and names prognostic development as an intended use, but no
dataset-specific license identifier is supplied; raw redistribution remains
disabled and final institutional rights review remains required.

Random-Walk data were not included in this run, and Tongji was not accessed.
"""
    (output / "qualification_report.md").write_text(report, encoding="utf-8")

    entries = []
    for path in sorted(item for item in output.iterdir() if item.is_file()):
        entries.append(
            {
                "relative_path": path.name,
                "byte_count": path.stat().st_size,
                "sha256": _sha256(path),
            }
        )
    manifest = {
        "rule_id": result["summary"]["rule_id"],
        "source_snapshot_sha256": result["summary"]["source_snapshot_sha256"],
        "entries": entries,
        "manifest_self_hash_excluded": True,
    }
    (output / "output_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return result
