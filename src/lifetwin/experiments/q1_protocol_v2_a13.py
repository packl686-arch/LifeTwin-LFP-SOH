"""Validation and hashing for the A13 Farasis member-structure amendment."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a12 import validate_protocol_a12


PROTOCOL_DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A13_JSON = (
    PROTOCOL_DIRECTORY
    / "PROTOCOL_V2_1_AMENDMENT_A13_FARASIS_MEMBER_STRUCTURE_20260824.json"
)
A13_MARKDOWN = (
    PROTOCOL_DIRECTORY
    / "PROTOCOL_V2_1_AMENDMENT_A13_FARASIS_MEMBER_STRUCTURE_20260824.md"
)
A13_RECEIPT = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A13_RECEIPT.json"
A13_EFFECTIVE_MANIFEST = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_A13_EFFECTIVE_MANIFEST.json"


class ProtocolA13ValidationError(ValueError):
    """Raised when the Farasis member-structure boundary drifts."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_a13_payload(payload: Mapping[str, Any]) -> None:
    known = payload.get("known_at_freeze", {})
    expected = {
        "Farasis_archive_size_bytes": 8_988_222_015,
        "Farasis_archive_md5": "f52a422126fd80c6722eb6e05508f4e1",
        "Farasis_archive_sha256": (
            "12f5dbbc4c00196c23c3b5d1a3df58c9681b1918e1b04253d24f5c6c8811b2e0"
        ),
        "Farasis_leading_magic_hex": "504b0304",
        "Farasis_member_names_seen": False,
        "Farasis_member_payloads_seen": False,
        "Farasis_Parquet_schemas_or_rows_seen": False,
        "Farasis_numeric_or_outcome_values_seen": False,
        "Farasis_aggregate_qualification_seen": False,
        "Farasis_imported_lifetime_workbook_opened": False,
        "analysis_eligible_comparable_development_families": 3,
        "interval_internal_holdout_families": 0,
    }
    for key, value in expected.items():
        if known.get(key) != value:
            raise ProtocolA13ValidationError(f"A13 known fact drifted: {key}")
    if known.get("Farasis_archive_path") != (
        "D:/LFPData/_lifetwin_custody/"
        "FARASIS_RAW_ACQUISITION_V2_1_A12_A1/raw_data.zip"
    ):
        raise ProtocolA13ValidationError("A13 archive path drifted")
    contract = payload.get("member_metadata_audit_contract", {})
    if contract.get("run_id") != "FARASIS_RAW_MEMBER_STRUCTURE_V2_1_A13_A1":
        raise ProtocolA13ValidationError("A13 run ID drifted")
    forbidden = {
        "extract or decompress member payloads",
        "open Parquet footer schema row group or row data",
        "open spreadsheet workbook XML or values",
        "output individual member paths or cell identities",
        "read capacity current voltage temperature SOC EFC cycle or lifetime values",
        "derive individual or aggregate L80 support",
        "open number_relationship.xlsx",
    }
    if not forbidden.issubset(set(contract.get("forbidden_reads_or_outputs", []))):
        raise ProtocolA13ValidationError("A13 member firewall weakened")
    for key in (
        "path_safety_fail_closed",
        "casefold_duplicate_names_fail_closed",
        "encrypted_members_fail_closed",
        "local_header_or_compressed_bound_failure_fail_closed",
    ):
        if contract.get(key) is not True:
            raise ProtocolA13ValidationError(f"A13 fail-closed guard drifted: {key}")
    if contract.get("CRC_or_member_payload_integrity_claim_allowed") is not False:
        raise ProtocolA13ValidationError("A13 overclaims payload integrity")
    decision = payload.get("post_audit_decision_rule", {})
    for key in (
        "member_structure_pass_does_not_increment_source_count",
        "separate_Parquet_schema_and_coordinate_feasibility_rule_required_before_payload_access",
        "measurement_and_coordinate_comparability_must_be_assessed_separately_from_support",
    ):
        if decision.get(key) is not True:
            raise ProtocolA13ValidationError(f"A13 decision guard drifted: {key}")
    for key in (
        "published_L90_or_interpolated_EFC50_may_replace_current_L80_contract",
        "imported_lifetime_labels_allowed",
    ):
        if decision.get(key) is not False:
            raise ProtocolA13ValidationError(f"A13 endpoint guard drifted: {key}")
    for key in (
        "numeric_access_authorized",
        "training_authorized",
        "holdout_prediction_commitment_authorized",
        "holdout_scoring_authorized",
    ):
        if payload.get(key) is not False:
            raise ProtocolA13ValidationError(f"A13 authorization drifted: {key}")


def validate_protocol_a13(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    a12 = validate_protocol_a12(root)
    payload = json.loads((root / A13_JSON).read_text(encoding="utf-8"))
    validate_a13_payload(payload)
    if payload.get("parent_effective_protocol_chain_sha256") != a12[
        "effective_protocol_chain_sha256"
    ]:
        raise ProtocolA13ValidationError("A13 parent chain mismatch")
    evidence = payload["frozen_custody_evidence"]
    for path_key, hash_key in (
        ("byte_custody_receipt", "byte_custody_receipt_sha256"),
        ("byte_custody_manifest", "byte_custody_manifest_sha256"),
        ("completion_marker", "completion_marker_sha256"),
    ):
        if _sha256(Path(evidence[path_key])) != evidence[hash_key]:
            raise ProtocolA13ValidationError(f"A13 custody evidence drifted: {path_key}")
    archive = Path(payload["known_at_freeze"]["Farasis_archive_path"])
    if not archive.is_file() or archive.stat().st_size != 8_988_222_015:
        raise ProtocolA13ValidationError("A13 archive existence or size drifted")
    files = {
        A13_JSON.as_posix(): _sha256(root / A13_JSON),
        A13_MARKDOWN.as_posix(): _sha256(root / A13_MARKDOWN),
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    chain = {
        "parent_effective_protocol_chain_sha256": a12[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a13_bundle_sha256": bundle,
    }
    effective = hashlib.sha256(
        json.dumps(chain, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A13_20260824",
        "decision": "Farasis_aggregate_member_metadata_audit_may_run_once_without_payload_access",
        "parent_effective_protocol_chain_sha256": a12[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a13_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "pre_member_access_timing_disclosed": True,
            "exact_A12_custody_evidence_bound": True,
            "member_names_in_process_only": True,
            "member_payload_access_authorized": False,
            "numeric_access_authorized": False,
            "source_count_increment": 0,
            "training_authorized": False,
        },
    }


def write_protocol_a13_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a13(root)
    (root / A13_RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "chain": [
            {
                "stage": "A12_effective_parent",
                "sha256": result["parent_effective_protocol_chain_sha256"],
            },
            {
                "stage": "A13_Farasis_outcome_free_member_metadata_audit",
                "sha256": result["amendment_a13_bundle_sha256"],
            },
        ],
        "Farasis_member_structure_run_id": "FARASIS_RAW_MEMBER_STRUCTURE_V2_1_A13_A1",
        "member_payload_access_authorized": False,
        "numeric_access_authorized": False,
        "source_count_increment": 0,
        "training_authorized": False,
    }
    (root / A13_EFFECTIVE_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
