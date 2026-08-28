"""Validation and hashing for the A9 RWTH byte-custody amendment."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a8 import validate_protocol_a8


PROTOCOL_DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A9_JSON = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A9_RWTH_CUSTODY_20260824.json"
A9_MARKDOWN = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A9_RWTH_CUSTODY_20260824.md"
A9_RECEIPT = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A9_RECEIPT.json"
A9_EFFECTIVE_MANIFEST = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_A9_EFFECTIVE_MANIFEST.json"


class ProtocolA9ValidationError(ValueError):
    """Raised when the prospective RWTH custody amendment drifts."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_a9_payload(payload: Mapping[str, Any]) -> None:
    known = payload.get("known_at_freeze", {})
    for key, expected in (
        ("interval_support_qualified_development_families", 4),
        ("interval_analysis_eligible_comparable_development_families", 3),
        ("interval_internal_holdout_families", 0),
        ("SDU_primary_schedule_gate_passed", False),
        ("SDU_A9_endpoint_created", False),
        ("RWTH_raw_archive_acquired", False),
        ("RWTH_numeric_rows_seen", False),
        ("RWTH_individual_outcomes_seen", False),
        ("Tongji_model_input_truth_or_score_seen", False),
        ("A8_model_predictions_seen", False),
    ):
        if known.get(key) != expected:
            raise ProtocolA9ValidationError(f"A9 known fact drifted: {key}")
    registry = payload.get("source_registry", {})
    if registry.get("source_family_id") != "RWTH_NMC":
        raise ProtocolA9ValidationError("A9 source drifted")
    if registry.get("frozen_role") != "process_sealed_internal_holdout_candidate":
        raise ProtocolA9ValidationError("A9 RWTH role drifted")
    if registry.get("remaining_numeric_order_at_A4") != 4:
        raise ProtocolA9ValidationError("A9 source order drifted")
    if registry.get("source_family_count") != 1:
        raise ProtocolA9ValidationError("A9 permits source splitting")
    evidence = payload.get("first_party_evidence", {})
    for key, expected in (
        ("dataset_doi", "10.18154/RWTH-2021-04545"),
        ("physical_cell_count", 48),
        ("chemistry", "NMC_graphite"),
        ("RPT_performance_measure", "2_A_discharge_capacity"),
        ("license", "CC_BY_4_0"),
    ):
        if evidence.get(key) != expected:
            raise ProtocolA9ValidationError(f"A9 official evidence drifted: {key}")
    custody = payload.get("byte_custody_contract", {})
    if custody.get("run_id") != "RWTH_RAW_ACQUISITION_V2_1_A9_A1":
        raise ProtocolA9ValidationError("A9 custody run ID drifted")
    if custody.get("target_archive") != (
        "D:/LFPData/_lifetwin_custody/RWTH_RAW_ACQUISITION_V2_1_A9_A1/Rawdata.zip"
    ):
        raise ProtocolA9ValidationError("A9 custody target drifted")
    required_forbidden = {
        "list ZIP central-directory members",
        "extract archive",
        "read CSV headers or rows",
        "derive per-cell or aggregate endpoint counts",
        "copy archive into modeling path",
    }
    if not required_forbidden.issubset(set(custody.get("forbidden_before_separate_qualification_rule", []))):
        raise ProtocolA9ValidationError("A9 custody boundary weakened")
    visibility = payload.get("visibility_contract", {})
    for key in (
        "modeling_path_archive_access_allowed",
        "individual_features_visible",
        "individual_labels_visible",
        "aggregate_at_risk_or_event_counts_visible",
        "source_may_be_called_external_or_blinded",
        "training_authorized",
        "holdout_prediction_commitment_authorized",
        "holdout_scoring_authorized",
    ):
        if payload.get(key, visibility.get(key)) is not False:
            raise ProtocolA9ValidationError(f"A9 no-go guard drifted: {key}")


def validate_protocol_a9(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    a8 = validate_protocol_a8(root)
    payload = json.loads((root / A9_JSON).read_text(encoding="utf-8"))
    validate_a9_payload(payload)
    if payload.get("parent_effective_protocol_chain_sha256") != a8[
        "effective_protocol_chain_sha256"
    ]:
        raise ProtocolA9ValidationError("A9 parent chain mismatch")
    files = {
        A9_JSON.as_posix(): _sha256(root / A9_JSON),
        A9_MARKDOWN.as_posix(): _sha256(root / A9_MARKDOWN),
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    chain = {
        "parent_effective_protocol_chain_sha256": a8[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a9_bundle_sha256": bundle,
    }
    effective = hashlib.sha256(
        json.dumps(chain, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A9_20260824",
        "decision": "RWTH_first_party_raw_bytes_may_be_acquired_into_custody_only",
        "parent_effective_protocol_chain_sha256": a8[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a9_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "pre_acquisition_timing_disclosed": True,
            "A8_and_SDU_failure_preserved": True,
            "RWTH_holdout_role_frozen": True,
            "byte_custody_only": True,
            "numeric_access_authorized": False,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        },
    }


def write_protocol_a9_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a9(root)
    (root / A9_RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "chain": [
            {
                "stage": "A8_effective_parent",
                "sha256": result["parent_effective_protocol_chain_sha256"],
            },
            {
                "stage": "A9_RWTH_raw_byte_custody",
                "sha256": result["amendment_a9_bundle_sha256"],
            },
        ],
        "RWTH_custody_run_id": "RWTH_RAW_ACQUISITION_V2_1_A9_A1",
        "numeric_access_authorized": False,
        "training_authorized": False,
        "holdout_scoring_authorized": False,
    }
    (root / A9_EFFECTIVE_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
