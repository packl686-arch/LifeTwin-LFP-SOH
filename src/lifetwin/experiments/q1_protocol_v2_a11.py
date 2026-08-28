"""Validation and hashing for the A11 RWTH ZIP64 forward correction."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a10 import validate_protocol_a10


PROTOCOL_DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A11_JSON = (
    PROTOCOL_DIRECTORY
    / "PROTOCOL_V2_1_AMENDMENT_A11_RWTH_ZIP64_FORWARD_CORRECTION_20260824.json"
)
A11_MARKDOWN = (
    PROTOCOL_DIRECTORY
    / "PROTOCOL_V2_1_AMENDMENT_A11_RWTH_ZIP64_FORWARD_CORRECTION_20260824.md"
)
A11_RECEIPT = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A11_RECEIPT.json"
A11_EFFECTIVE_MANIFEST = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_A11_EFFECTIVE_MANIFEST.json"


class ProtocolA11ValidationError(ValueError):
    """Raised when the A11 ZIP64 forward correction drifts."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_a11_payload(payload: Mapping[str, Any]) -> None:
    failure = payload.get("historical_failure", {})
    for key, expected in (
        ("run_id", "RWTH_RAW_BYTE_AND_CONTAINER_VALIDATION_V2_1_A10_A1"),
        ("computation_status", "failed"),
        ("exception_type", "ZipContainerIntegrityError"),
        ("same_run_retry_or_overwrite_allowed", False),
        ("scientific_gate_count_increment", 0),
    ):
        if failure.get(key) != expected:
            raise ProtocolA11ValidationError(f"A11 failure history drifted: {key}")
    known = payload.get("known_at_freeze", {})
    for key, expected in (
        ("eocd_disk_number", 65_535),
        ("eocd_central_directory_disk", 65_535),
        ("eocd_central_directory_size_32", 4_294_967_295),
        ("eocd_central_directory_offset_32", 4_294_967_295),
        ("zip64_locator_disk", 0),
        ("zip64_locator_disk_count", 1),
    ):
        if known.get(key) != expected:
            raise ProtocolA11ValidationError(f"A11 fixed field drifted: {key}")
    for key in (
        "RWTH_member_names_seen",
        "RWTH_member_payloads_seen",
        "RWTH_CSV_headers_or_rows_seen",
        "RWTH_numeric_values_seen",
        "RWTH_individual_outcomes_seen",
        "RWTH_aggregate_qualification_seen",
    ):
        if known.get(key) is not False:
            raise ProtocolA11ValidationError(f"A11 visibility drifted: {key}")
    root_cause = payload.get("root_cause", {})
    if root_cause.get("archive_corruption_or_multidisk_conclusion_supported_at_freeze") is not False:
        raise ProtocolA11ValidationError("A11 overstates the A10 failure")
    rule = payload.get("forward_parser_rule", {})
    if rule.get("ZIP64_detection_must_precede_traditional_disk_field_rejection") is not True:
        raise ProtocolA11ValidationError("A11 ZIP64 parse order drifted")
    if rule.get("traditional_EOCD_disk_pair_allowed_in_ZIP64") != [[0, 0], [65_535, 65_535]]:
        raise ProtocolA11ValidationError("A11 ZIP64 disk sentinel rule drifted")
    if rule.get("traditional_EOCD_disk_pair_allowed_in_ZIP32") != [[0, 0]]:
        raise ProtocolA11ValidationError("A11 ZIP32 disk rule drifted")
    locator = rule.get("ZIP64_locator_requirements", {})
    if locator.get("zip64_disk") != 0 or locator.get("disk_count") != 1:
        raise ProtocolA11ValidationError("A11 ZIP64 locator rule drifted")
    authoritative = rule.get("authoritative_ZIP64_EOCD_requirements", {})
    for key, expected in (
        ("disk_number", 0),
        ("central_directory_disk", 0),
        ("entries_on_disk_must_equal_total_entries", True),
        ("central_directory_bounds_must_precede_ZIP64_trailer", True),
    ):
        if authoritative.get(key) != expected:
            raise ProtocolA11ValidationError(f"A11 ZIP64 authority drifted: {key}")
    if rule.get("member_name_payload_header_row_or_numeric_access_allowed") is not False:
        raise ProtocolA11ValidationError("A11 crossed the member boundary")
    implementation = payload.get("new_implementation_contract", {})
    if implementation.get("new_run_id") != (
        "RWTH_RAW_BYTE_AND_CONTAINER_VALIDATION_V2_1_A11_A2"
    ):
        raise ProtocolA11ValidationError("A11 new run ID drifted")
    for key, expected in (
        ("implementation_lock_must_be_frozen_after_code_and_tests_but_before_execution", True),
        ("same_A10_run_id_may_be_reused", False),
        ("output_directory_must_be_new", True),
        ("A10_failed_output_must_remain_unchanged", True),
    ):
        if implementation.get(key) != expected:
            raise ProtocolA11ValidationError(f"A11 implementation guard drifted: {key}")
    if payload.get("RWTH_role_change_to_development_allowed") is not False:
        raise ProtocolA11ValidationError("A11 permits RWTH role drift")
    for key in (
        "member_listing_authorized",
        "numeric_access_authorized",
        "RWTH_qualification_authorized",
        "training_authorized",
        "holdout_prediction_commitment_authorized",
        "holdout_scoring_authorized",
    ):
        if payload.get(key) is not False:
            raise ProtocolA11ValidationError(f"A11 authorization drifted: {key}")


def validate_protocol_a11(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    a10 = validate_protocol_a10(root)
    payload = json.loads((root / A11_JSON).read_text(encoding="utf-8"))
    validate_a11_payload(payload)
    if payload.get("parent_effective_protocol_chain_sha256") != a10[
        "effective_protocol_chain_sha256"
    ]:
        raise ProtocolA11ValidationError("A11 parent chain mismatch")
    failure = payload["historical_failure"]
    if _sha256(root / failure["artifact"]) != failure["artifact_sha256"]:
        raise ProtocolA11ValidationError("A11 historical failure artifact drifted")
    known = payload["known_at_freeze"]
    if _sha256(root / known["postclose_diagnostic_artifact"]) != known[
        "postclose_diagnostic_sha256"
    ]:
        raise ProtocolA11ValidationError("A11 post-close diagnostic drifted")
    files = {
        A11_JSON.as_posix(): _sha256(root / A11_JSON),
        A11_MARKDOWN.as_posix(): _sha256(root / A11_MARKDOWN),
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    chain = {
        "parent_effective_protocol_chain_sha256": a10[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a11_bundle_sha256": bundle,
    }
    effective = hashlib.sha256(
        json.dumps(chain, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A11_20260824",
        "decision": "implement_and_hash_lock_ZIP64_sentinel_correction_before_new_container_run_all_scientific_actions_no_go",
        "parent_effective_protocol_chain_sha256": a10[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a11_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "A10_failed_run_preserved": True,
            "post_failure_timing_disclosed": True,
            "ZIP64_parser_rule_frozen_before_implementation": True,
            "member_access_authorized": False,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        },
    }


def write_protocol_a11_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a11(root)
    (root / A11_RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "chain": [
            {
                "stage": "A10_effective_parent",
                "sha256": result["parent_effective_protocol_chain_sha256"],
            },
            {
                "stage": "A11_ZIP64_post_failure_forward_correction",
                "sha256": result["amendment_a11_bundle_sha256"],
            },
        ],
        "A10_failed_run_preserved": True,
        "A11_implementation_lock_required_before_execution": True,
        "member_listing_authorized": False,
        "numeric_access_authorized": False,
        "training_authorized": False,
        "holdout_scoring_authorized": False,
    }
    (root / A11_EFFECTIVE_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
