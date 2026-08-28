"""Validation and hashing for the A12 Farasis raw-byte custody amendment."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Callable, Mapping

from lifetwin.experiments.q1_protocol_v2_a11 import validate_protocol_a11


PROTOCOL_DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A12_JSON = (
    PROTOCOL_DIRECTORY
    / "PROTOCOL_V2_1_AMENDMENT_A12_FARASIS_RAW_CUSTODY_20260824.json"
)
A12_MARKDOWN = (
    PROTOCOL_DIRECTORY
    / "PROTOCOL_V2_1_AMENDMENT_A12_FARASIS_RAW_CUSTODY_20260824.md"
)
A12_RECEIPT = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A12_RECEIPT.json"
A12_EFFECTIVE_MANIFEST = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_A12_EFFECTIVE_MANIFEST.json"


class ProtocolA12ValidationError(ValueError):
    """Raised when the Farasis raw-custody amendment drifts."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_a12_payload(payload: Mapping[str, Any]) -> None:
    known = payload.get("known_at_freeze", {})
    expected_known = {
        "interval_support_qualified_development_families": 4,
        "interval_analysis_eligible_comparable_development_families": 3,
        "interval_internal_holdout_families": 0,
        "Stanford_full_representation_available_locally": False,
        "SDU_A8_measurement_comparability_established": False,
        "Farasis_small_RPT_archive_acquired": True,
        "Farasis_small_RPT_numeric_capacity_rows_seen": False,
        "Farasis_imported_lifetime_workbook_opened": False,
        "Farasis_raw_archive_acquired": False,
        "Farasis_raw_partial_file_exists": False,
        "Farasis_raw_completed_file_exists": False,
        "Farasis_raw_member_names_seen": False,
        "Farasis_raw_headers_or_rows_seen": False,
        "A11_model_predictions_seen": False,
    }
    for key, expected in expected_known.items():
        if known.get(key) != expected:
            raise ProtocolA12ValidationError(f"A12 known fact drifted: {key}")
    registry = payload.get("source_registry", {})
    for key, expected in (
        ("source_family_id", "FARASIS_COMMERCIAL_NMC"),
        ("prospective_attempt_number", 7),
        ("remaining_numeric_order_at_A4", 5),
        ("frozen_role", "development_candidate"),
        ("source_family_count", 1),
    ):
        if registry.get(key) != expected:
            raise ProtocolA12ValidationError(f"A12 source registry drifted: {key}")
    if registry.get("cell_types_or_protocol_groups_may_be_counted_as_independent_families") is not False:
        raise ProtocolA12ValidationError("A12 permits source pseudo-replication")
    record = payload.get("first_party_record", {})
    for key, expected in (
        ("record_id", 17654407),
        ("record_url", "https://zenodo.org/records/17654407"),
        ("dataset_doi", "10.5281/zenodo.17654407"),
        ("license", "CC_BY_4_0"),
        ("raw_archive_key", "raw_data.zip"),
        (
            "raw_archive_url",
            "https://zenodo.org/api/records/17654407/files/raw_data.zip/content",
        ),
        ("raw_archive_size_bytes", 8_988_222_015),
        ("raw_archive_md5", "f52a422126fd80c6722eb6e05508f4e1"),
    ):
        if record.get(key) != expected:
            raise ProtocolA12ValidationError(f"A12 official record drifted: {key}")
    contract = payload.get("raw_byte_custody_contract", {})
    if contract.get("run_id") != "FARASIS_RAW_ACQUISITION_V2_1_A12_A1":
        raise ProtocolA12ValidationError("A12 run ID drifted")
    expected_directory = (
        "D:/LFPData/_lifetwin_custody/FARASIS_RAW_ACQUISITION_V2_1_A12_A1"
    )
    expected_partial = f"{expected_directory}/raw_data.zip.partial"
    expected_completed = f"{expected_directory}/raw_data.zip"
    for key, expected in (
        ("target_directory", expected_directory),
        ("partial_archive", expected_partial),
        ("completed_archive", expected_completed),
    ):
        if contract.get(key) != expected:
            raise ProtocolA12ValidationError(f"A12 custody path drifted: {key}")
    if contract.get("partial_archive") == contract.get("completed_archive"):
        raise ProtocolA12ValidationError("A12 partial and completed paths coincide")
    if not str(contract.get("partial_archive", "")).endswith("raw_data.zip.partial"):
        raise ProtocolA12ValidationError("A12 partial suffix drifted")
    if not str(contract.get("completed_archive", "")).endswith("/raw_data.zip"):
        raise ProtocolA12ValidationError("A12 completed filename drifted")
    if contract.get("expected_size_bytes") != record.get("raw_archive_size_bytes"):
        raise ProtocolA12ValidationError("A12 custody size differs from official record")
    if contract.get("expected_md5") != record.get("raw_archive_md5"):
        raise ProtocolA12ValidationError("A12 custody MD5 differs from official record")
    if contract.get("leading_ZIP_magic_required") is not True:
        raise ProtocolA12ValidationError("A12 ZIP magic requirement drifted")
    forbidden = {
        "list ZIP member names",
        "extract or open ZIP members",
        "read table headers or rows",
        "read capacity current voltage EFC or lifetime values",
        "open number_relationship.xlsx",
        "derive individual or aggregate endpoint counts",
        "train models",
    }
    if not forbidden.issubset(
        set(contract.get("forbidden_before_separate_structure_and_endpoint_rule", []))
    ):
        raise ProtocolA12ValidationError("A12 custody boundary weakened")
    for key in (
        "failed_or_partial_download_must_not_be_called_acquired",
        "completed_verified_archive_may_not_be_overwritten",
        "pre_acquisition_receipt_requires_partial_and_completed_paths_absent",
    ):
        if contract.get(key) is not True:
            raise ProtocolA12ValidationError(f"A12 transport guard drifted: {key}")
    next_step = payload.get("next_step_after_success", {})
    if next_step.get("numeric_capacity_access_before_that_rule_allowed") is not False:
        raise ProtocolA12ValidationError("A12 permits premature numeric access")
    if next_step.get("imported_lifetime_labels_allowed") is not False:
        raise ProtocolA12ValidationError("A12 permits imported lifetime labels")
    if next_step.get("measurement_comparability_required_before_analysis_count") is not True:
        raise ProtocolA12ValidationError("A12 removed comparability gate")
    for key in (
        "member_listing_authorized",
        "numeric_access_authorized",
        "training_authorized",
        "holdout_prediction_commitment_authorized",
        "holdout_scoring_authorized",
    ):
        if payload.get(key) is not False:
            raise ProtocolA12ValidationError(f"A12 authorization drifted: {key}")


def validate_a12_preacquisition_filesystem_state(
    payload: Mapping[str, Any],
    *,
    path_exists: Callable[[Path], bool] | None = None,
) -> dict[str, bool]:
    """Fail closed if an A12 target already exists when receipts are written."""
    exists = path_exists or (lambda path: path.exists())
    contract = payload["raw_byte_custody_contract"]
    partial = Path(contract["partial_archive"])
    completed = Path(contract["completed_archive"])
    partial_exists = exists(partial)
    completed_exists = exists(completed)
    if partial_exists:
        raise ProtocolA12ValidationError(
            "A12 partial archive existed before the effective receipt"
        )
    if completed_exists:
        raise ProtocolA12ValidationError(
            "A12 completed archive existed before the effective receipt"
        )
    return {
        "partial_archive_absent_before_effective_receipt": True,
        "completed_archive_absent_before_effective_receipt": True,
    }


def validate_protocol_a12(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    a11 = validate_protocol_a11(root)
    payload = json.loads((root / A12_JSON).read_text(encoding="utf-8"))
    validate_a12_payload(payload)
    if payload.get("parent_effective_protocol_chain_sha256") != a11[
        "effective_protocol_chain_sha256"
    ]:
        raise ProtocolA12ValidationError("A12 parent chain mismatch")
    files = {
        A12_JSON.as_posix(): _sha256(root / A12_JSON),
        A12_MARKDOWN.as_posix(): _sha256(root / A12_MARKDOWN),
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    chain = {
        "parent_effective_protocol_chain_sha256": a11[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a12_bundle_sha256": bundle,
    }
    effective = hashlib.sha256(
        json.dumps(chain, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A12_20260824",
        "decision": "Farasis_first_party_raw_archive_may_be_acquired_into_byte_custody_only",
        "parent_effective_protocol_chain_sha256": a11[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a12_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "pre_acquisition_timing_disclosed": True,
            "Farasis_development_role_frozen": True,
            "small_RPT_incompatibility_preserved": True,
            "byte_custody_only": True,
            "numeric_access_authorized": False,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        },
    }


def write_protocol_a12_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a12(root)
    payload = json.loads((root / A12_JSON).read_text(encoding="utf-8"))
    preacquisition = validate_a12_preacquisition_filesystem_state(payload)
    result["assertions"].update(preacquisition)
    (root / A12_RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "chain": [
            {
                "stage": "A11_effective_parent",
                "sha256": result["parent_effective_protocol_chain_sha256"],
            },
            {
                "stage": "A12_Farasis_raw_byte_custody",
                "sha256": result["amendment_a12_bundle_sha256"],
            },
        ],
        "Farasis_custody_run_id": "FARASIS_RAW_ACQUISITION_V2_1_A12_A1",
        "preacquisition_filesystem_state": preacquisition,
        "member_listing_authorized": False,
        "numeric_access_authorized": False,
        "training_authorized": False,
        "holdout_scoring_authorized": False,
    }
    (root / A12_EFFECTIVE_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
