"""Validation and hashing for the A15 Stanford member-identity amendment."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a14 import validate_protocol_a14


PROTOCOL_DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A15_JSON = (
    PROTOCOL_DIRECTORY
    / "PROTOCOL_V2_1_AMENDMENT_A15_STANFORD_181_MEMBER_IDENTITY_20260824.json"
)
A15_MARKDOWN = (
    PROTOCOL_DIRECTORY
    / "PROTOCOL_V2_1_AMENDMENT_A15_STANFORD_181_MEMBER_IDENTITY_20260824.md"
)
A15_RECEIPT = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A15_RECEIPT.json"
A15_EFFECTIVE_MANIFEST = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_A15_EFFECTIVE_MANIFEST.json"


class ProtocolA15ValidationError(ValueError):
    """Raised when the Stanford member-identity boundary drifts."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_a15_payload(payload: Mapping[str, Any]) -> None:
    known = payload.get("known_at_freeze", {})
    expected = {
        "Stanford_181_archive_size_bytes": 6_534_047_028,
        "Stanford_181_archive_md5": "3484565dc7c1dd2baa3df02352bbe8a5",
        "Stanford_181_archive_sha256": (
            "0b79cbec6b28adebb0511df60f28cc8e9bf88eb13101cd660a744112de1e2548"
        ),
        "Stanford_181_member_names_seen": False,
        "Stanford_181_member_payloads_or_pickle_opcodes_seen": False,
        "Stanford_181_schema_coordinates_numeric_or_outcomes_seen": False,
        "Stanford_181_aggregate_qualification_seen": False,
        "Stanford_41_member_names_seen_in_prior_failed_representation_audit": True,
        "Stanford_41_pickle_deserialized": False,
        "first_party_activity_cell_count": 186,
        "processed_wrapper_advertised_cell_count": 181,
        "analysis_eligible_comparable_development_families": 3,
        "interval_internal_holdout_families": 0,
        "V2_interval_model_predictions_seen": False,
    }
    for key, value in expected.items():
        if known.get(key) != value:
            raise ProtocolA15ValidationError(f"A15 known fact drifted: {key}")
    expected_archive = (
        "D:/LFPData/_lifetwin_custody/"
        "STANFORD_181_PROCESSED_ACQUISITION_V2_1_A14_A1/Stanford_2.zip"
    )
    if known.get("Stanford_181_archive_path") != expected_archive:
        raise ProtocolA15ValidationError("A15 Stanford-181 archive path drifted")
    reference = payload.get("frozen_Stanford_41_reference", {})
    for key, value in (
        ("archive_path", "D:/LFPData/BatteryLife_v11_Stanford_processed/Stanford.zip"),
        ("archive_size_bytes", 1_353_123_197),
        ("archive_md5", "6d6892eb5bd1b836635e5786c2b90c6a"),
        (
            "archive_sha256",
            "6e367548ea413cdc837d93b92b9d264e060ce39ba994f4aa8a0b422f810c24b5",
        ),
        ("member_count", 41),
        (
            "member_identity_sha256_from_prior_audit",
            "cf292cf51c8a6b3fd5fa87b2bb3edaa7fd8c967de236ba91eb39373b427fe7f1",
        ),
        ("numeric_or_individual_outcome_values_seen", False),
    ):
        if reference.get(key) != value:
            raise ProtocolA15ValidationError(f"A15 reference drifted: {key}")
    contract = payload.get("member_identity_audit_contract", {})
    if contract.get("run_id") != "STANFORD_181_MEMBER_IDENTITY_V2_1_A15_A1":
        raise ProtocolA15ValidationError("A15 run ID drifted")
    forbidden = {
        "extract or decompress member payloads",
        "run pickletools or inspect Pickle opcode streams",
        "deserialize Pickle objects",
        "output individual member paths or identity tokens",
        "read schema keys cycle coordinates capacities currents temperatures or lifetimes",
        "derive individual or aggregate L80 support",
        "open Life Labels.zip or any imported Stanford lifetime summary",
    }
    if not forbidden.issubset(set(contract.get("forbidden_reads_or_outputs", []))):
        raise ProtocolA15ValidationError("A15 member firewall weakened")
    for key in (
        "path_safety_fail_closed",
        "casefold_duplicate_member_names_fail_closed",
        "casefold_duplicate_identity_tokens_fail_closed",
        "encrypted_members_fail_closed",
        "local_header_or_compressed_bound_failure_fail_closed",
    ):
        if contract.get(key) is not True:
            raise ProtocolA15ValidationError(f"A15 fail-closed guard drifted: {key}")
    if contract.get("CRC_or_member_payload_integrity_claim_allowed") is not False:
        raise ProtocolA15ValidationError("A15 overclaims payload integrity")
    decision = payload.get("post_audit_decision_rule", {})
    for key in (
        "member_identity_pass_does_not_increment_source_count",
        "all_files_must_have_pkl_suffix",
        "all_41_reference_tokens_must_be_present_in_181_for_subset_consistency",
        "five_unrepresented_first_party_cells_require_exclusion_crosswalk_or_selection_sensitivity",
        "separate_static_pickle_schema_coordinate_and_endpoint_rule_required_before_payload_access",
    ):
        if decision.get(key) is not True:
            raise ProtocolA15ValidationError(f"A15 decision guard drifted: {key}")
    if decision.get("expected_processed_file_count") != 181:
        raise ProtocolA15ValidationError("A15 expected member count drifted")
    for key in (
        "support_pass_alone_may_establish_measurement_comparability_or_censoring_representativeness",
        "Stanford_41_181_186_may_count_as_separate_families",
    ):
        if decision.get(key) is not False:
            raise ProtocolA15ValidationError(f"A15 scientific boundary drifted: {key}")
    for key in (
        "pickle_payload_or_opcode_access_authorized",
        "numeric_access_authorized",
        "training_authorized",
        "holdout_prediction_commitment_authorized",
        "holdout_scoring_authorized",
    ):
        if payload.get(key) is not False:
            raise ProtocolA15ValidationError(f"A15 authorization drifted: {key}")


def validate_protocol_a15(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    a14 = validate_protocol_a14(root)
    payload = json.loads((root / A15_JSON).read_text(encoding="utf-8"))
    validate_a15_payload(payload)
    if payload.get("parent_effective_protocol_chain_sha256") != a14[
        "effective_protocol_chain_sha256"
    ]:
        raise ProtocolA15ValidationError("A15 parent chain mismatch")
    evidence = payload["frozen_A14_custody_evidence"]
    for path_key, hash_key in (
        ("byte_custody_receipt", "byte_custody_receipt_sha256"),
        ("byte_custody_manifest", "byte_custody_manifest_sha256"),
        ("completion_marker", "completion_marker_sha256"),
    ):
        if _sha256(Path(evidence[path_key])) != evidence[hash_key]:
            raise ProtocolA15ValidationError(f"A15 custody evidence drifted: {path_key}")
    for section, size_key in (
        (payload["known_at_freeze"], "Stanford_181_archive_size_bytes"),
        (payload["frozen_Stanford_41_reference"], "archive_size_bytes"),
    ):
        path_key = (
            "Stanford_181_archive_path"
            if section is payload["known_at_freeze"]
            else "archive_path"
        )
        archive = Path(section[path_key])
        if not archive.is_file() or archive.stat().st_size != section[size_key]:
            raise ProtocolA15ValidationError("A15 archive existence or size drifted")
    files = {
        A15_JSON.as_posix(): _sha256(root / A15_JSON),
        A15_MARKDOWN.as_posix(): _sha256(root / A15_MARKDOWN),
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    chain = {
        "parent_effective_protocol_chain_sha256": a14[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a15_bundle_sha256": bundle,
    }
    effective = hashlib.sha256(
        json.dumps(chain, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A15_20260824",
        "decision": "Stanford_181_aggregate_member_identity_audit_may_run_once_without_payload_access",
        "parent_effective_protocol_chain_sha256": a14[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a15_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "pre_181_member_access_timing_disclosed": True,
            "exact_A14_custody_evidence_bound": True,
            "individual_member_names_export_authorized": False,
            "pickle_payload_or_opcode_access_authorized": False,
            "numeric_access_authorized": False,
            "source_count_increment": 0,
            "training_authorized": False,
        },
    }


def write_protocol_a15_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a15(root)
    (root / A15_RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "chain": [
            {
                "stage": "A14_effective_parent",
                "sha256": result["parent_effective_protocol_chain_sha256"],
            },
            {
                "stage": "A15_Stanford_181_outcome_free_member_identity",
                "sha256": result["amendment_a15_bundle_sha256"],
            },
        ],
        "Stanford_member_identity_run_id": "STANFORD_181_MEMBER_IDENTITY_V2_1_A15_A1",
        "individual_member_name_export_authorized": False,
        "pickle_payload_or_opcode_access_authorized": False,
        "numeric_access_authorized": False,
        "source_count_increment": 0,
        "training_authorized": False,
    }
    (root / A15_EFFECTIVE_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
