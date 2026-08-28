from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.data.xjtu_interval_qualification_v2 import (
    EXPOSED_MEMBER,
    EXPECTED_MEMBER_IDENTITY,
    EXPECTED_MD5,
    EXPECTED_SHA256,
    EXPECTED_SIZE,
)
from lifetwin.experiments.q1_interval_evaluation_lock import (
    validate_interval_evaluation_lock,
)
from lifetwin.experiments.q1_protocol_v2_a4 import validate_protocol_a4


PROTOCOL_DIR = Path("research/early_cycle_shift/q1_protocol_v2")
RULE_JSON = (
    PROTOCOL_DIR / "XJTU_INTERVAL_HOLDOUT_QUALIFICATION_RULE_V2_1_A4_20260824.json"
)
RULE_MARKDOWN = (
    PROTOCOL_DIR / "XJTU_INTERVAL_HOLDOUT_QUALIFICATION_RULE_V2_1_A4_20260824.md"
)
STRUCTURE_JSON = PROTOCOL_DIR / "XJTU_RAW_STRUCTURE_AUDIT_PRENUMERIC_20260824.json"
RECEIPT_JSON = (
    PROTOCOL_DIR / "XJTU_INTERVAL_HOLDOUT_QUALIFICATION_RULE_V2_1_A4_RECEIPT.json"
)


class XJTURuleValidationError(ValueError):
    """Raised when the frozen XJTU A4 rule or implementation drifts."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_xjtu_rule_payload(
    payload: Mapping[str, Any], structure: Mapping[str, Any]
) -> None:
    if payload.get("evidence_role") != (
        "process_sealed_internal_holdout_with_aggregate_qualification_exposure"
    ):
        raise XJTURuleValidationError("XJTU holdout role drifted")
    if payload.get("external_or_blinded_claim_allowed") is not False:
        raise XJTURuleValidationError("XJTU external or blinded claim is forbidden")
    timing = payload.get("timing", {})
    if timing.get("numeric_capacity_array_seen") is not False:
        raise XJTURuleValidationError("XJTU rule must precede capacity arrays")
    if timing.get("individual_L80_or_imported_cycle_life_seen") is not False:
        raise XJTURuleValidationError("XJTU rule must precede individual outcomes")
    if timing.get("custody_incident_member_length_seen") is not True:
        raise XJTURuleValidationError("XJTU custody incident was hidden")

    archive = payload.get("archive_contract", {})
    expected = {
        "size_bytes": EXPECTED_SIZE,
        "md5": EXPECTED_MD5,
        "sha256": EXPECTED_SHA256,
        "member_count": 58,
        "cell_mat_count": 55,
        "member_identity_sha256": EXPECTED_MEMBER_IDENTITY,
    }
    for key, value in expected.items():
        if archive.get(key) != value:
            raise XJTURuleValidationError(f"XJTU archive contract drift: {key}")
    if archive.get("batch_cell_counts") != [8, 15, 8, 8, 8, 8]:
        raise XJTURuleValidationError("XJTU batch counts drifted")
    if archive.get("all_batches_one_source_family") is not True:
        raise XJTURuleValidationError("XJTU batches must remain one family")

    incident = payload.get("custody_incident", {})
    if incident.get("excluded_member") != EXPOSED_MEMBER:
        raise XJTURuleValidationError("XJTU exposed-member exclusion changed")
    for key in (
        "numeric_array_may_be_opened_later",
        "counts_toward_support_gate",
        "future_scoring_allowed",
    ):
        if incident.get(key) is not False:
            raise XJTURuleValidationError(f"XJTU incident boundary drift: {key}")
    if incident.get("remaining_unexposed_cells") != 54:
        raise XJTURuleValidationError("XJTU unexposed-cell count drifted")

    access = payload.get("mat_access_contract", {})
    if access.get("summary_capacity_field_position_used") != 1:
        raise XJTURuleValidationError("XJTU capacity field drifted")
    if access.get("summary_imported_cycle_life_field_position_forbidden") != 8:
        raise XJTURuleValidationError("XJTU imported-label field changed")
    if access.get("imported_cycle_life_field_may_be_indexed_or_exported") is not False:
        raise XJTURuleValidationError("XJTU imported cycle life cannot be used")

    coordinate = payload.get("coordinate", {})
    for key in (
        "sort_or_reorder",
        "renumber",
        "interpolate_missing_visits",
        "equivalent_full_cycle_conversion",
    ):
        if coordinate.get(key) is not False:
            raise XJTURuleValidationError(f"forbidden XJTU coordinate change: {key}")

    capacity = payload.get("capacity_observation", {})
    if capacity.get("description_required_case_insensitive_substring") != "test capacity":
        raise XJTURuleValidationError("XJTU observed-capacity description drifted")
    if capacity.get("maximum_terminal_voltage_minimum_V") != 2.55:
        raise XJTURuleValidationError("XJTU discharge cutoff tolerance drifted")
    if capacity.get("minimum_charge_voltage_maximum_V") != 4.15:
        raise XJTURuleValidationError("XJTU charge cutoff tolerance drifted")
    for key in (
        "interpolation",
        "extrapolation",
        "smoothing",
        "monotonic_repair",
        "author_get_degradation_trajectory_allowed",
        "imported_summary_cycle_life_allowed",
    ):
        if capacity.get(key) is not False:
            raise XJTURuleValidationError(f"forbidden XJTU capacity operation: {key}")

    endpoint = payload.get("endpoint", {})
    if endpoint.get("primary_landmark") != 100:
        raise XJTURuleValidationError("XJTU p100 landmark drifted")
    if endpoint.get("minimum_reference_observations") != 5:
        raise XJTURuleValidationError("XJTU reference minimum drifted")
    if endpoint.get("threshold_fraction") != 0.8:
        raise XJTURuleValidationError("XJTU L80 threshold drifted")
    if endpoint.get("operational_first_recorded_L80_is_primary") is not False:
        raise XJTURuleValidationError("XJTU exact-record endpoint cannot be primary")

    gate = payload.get("scientific_gate", {})
    if gate.get("minimum_p100_at_risk_cells") != 25:
        raise XJTURuleValidationError("XJTU at-risk gate drifted")
    if gate.get("minimum_p100_interval_events") != 25:
        raise XJTURuleValidationError("XJTU event gate drifted")
    for key in (
        "threshold_reduction_after_result_allowed",
        "nearby_visit_relabelled_as_exact_p100_allowed",
        "six_batches_count_as_six_independent_families",
    ):
        if gate.get(key) is not False:
            raise XJTURuleValidationError(f"forbidden XJTU gate change: {key}")

    custody = payload.get("four_stage_custody", {})
    if custody.get("stage_1_aggregate_qualification") != "authorized_once_by_this_rule":
        raise XJTURuleValidationError("XJTU aggregate qualification authorization drifted")
    for key in (
        "stage_2_outcome_free_prefix_release",
        "stage_3_prediction_commitment",
        "stage_4_one_time_truth_scoring",
    ):
        if not str(custody.get(key, "")).startswith("not_"):
            raise XJTURuleValidationError(f"XJTU later custody stage opened: {key}")
    if payload.get("training_authorized") is not False:
        raise XJTURuleValidationError("XJTU rule cannot authorize training")
    if payload.get("holdout_scoring_authorized") is not False:
        raise XJTURuleValidationError("XJTU rule cannot authorize scoring")

    if structure.get("numeric_endpoint_arrays_opened") is not False:
        raise XJTURuleValidationError("XJTU structure audit crossed numeric endpoint")
    structure_incident = structure.get("custody_incident", {})
    if structure_incident.get("member") != EXPOSED_MEMBER:
        raise XJTURuleValidationError("XJTU structure incident mismatch")
    if structure.get("remaining_unexposed_cell_count") != 54:
        raise XJTURuleValidationError("XJTU structure unexposed count mismatch")


def validate_xjtu_interval_rule(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    a4 = validate_protocol_a4(root)
    interval_lock = validate_interval_evaluation_lock(root)
    payload = json.loads((root / RULE_JSON).read_text(encoding="utf-8"))
    structure = json.loads((root / STRUCTURE_JSON).read_text(encoding="utf-8"))
    validate_xjtu_rule_payload(payload, structure)
    if payload.get("effective_protocol_chain_sha256") != a4[
        "effective_protocol_chain_sha256"
    ]:
        raise XJTURuleValidationError("XJTU effective-chain mismatch")
    if payload.get("interval_score_lock_bundle_sha256") != interval_lock[
        "bundle_sha256"
    ]:
        raise XJTURuleValidationError("XJTU interval-score lock mismatch")
    declared = payload.get("implementation_sha256", {})
    if not declared:
        raise XJTURuleValidationError("XJTU implementation hashes missing")
    actual: dict[str, str] = {}
    for relative, expected in declared.items():
        actual[relative] = _sha256(root / relative)
        if actual[relative] != expected:
            raise XJTURuleValidationError(
                f"XJTU implementation hash mismatch: {relative}"
            )
    files = {
        RULE_JSON.as_posix(): _sha256(root / RULE_JSON),
        RULE_MARKDOWN.as_posix(): _sha256(root / RULE_MARKDOWN),
        STRUCTURE_JSON.as_posix(): _sha256(root / STRUCTURE_JSON),
        **actual,
    }
    canonical = json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    return {
        "rule_id": payload["rule_id"],
        "decision": "xjtu_aggregate_interval_qualification_may_run_once_internal_holdout_only",
        "effective_protocol_chain_sha256": a4["effective_protocol_chain_sha256"],
        "interval_score_lock_bundle_sha256": interval_lock["bundle_sha256"],
        "rule_bundle_sha256": hashlib.sha256(canonical).hexdigest(),
        "files": files,
        "assertions": {
            "capacity_and_L80_unseen_at_rule_freeze": True,
            "followup_length_incident_disclosed": True,
            "one_exposed_cell_excluded": True,
            "interval_endpoint_primary": True,
            "six_batches_one_family": True,
            "aggregate_only_repository_output": True,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        },
    }


def write_xjtu_interval_rule_receipt(workspace_root: Path) -> dict[str, Any]:
    receipt = validate_xjtu_interval_rule(workspace_root)
    (workspace_root.resolve() / RECEIPT_JSON).write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return receipt
