"""Exact permission validation for the A16 Stanford member-audit erratum."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a15 import validate_protocol_a15


PROTOCOL_DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A16_JSON = (
    PROTOCOL_DIRECTORY
    / "PROTOCOL_V2_1_AMENDMENT_A16_STANFORD_PERMISSION_ERRATUM_20260824.json"
)
A16_MARKDOWN = (
    PROTOCOL_DIRECTORY
    / "PROTOCOL_V2_1_AMENDMENT_A16_STANFORD_PERMISSION_ERRATUM_20260824.md"
)
A16_RECEIPT = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A16_RECEIPT.json"
A16_EFFECTIVE_MANIFEST = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_A16_EFFECTIVE_MANIFEST.json"


EXPECTED_ALLOWED_READS = {
    "revalidate both archive byte identities",
    "read ZIP trailer central-directory and local-header metadata",
    "decode member paths inside the restricted process for safety and anonymous identity aggregation",
    "derive a case-folded basename-without-.pkl token only after requiring a .pkl file suffix",
    "compare anonymous 41-wrapper and 181-wrapper token sets",
    "validate compressed-data bounds and non-overlap without opening payloads",
}
EXPECTED_ALLOWED_OUTPUTS = {
    "member file directory and .pkl counts",
    "compression-method and encrypted-member counts",
    "normalized member-name and identity-token set SHA256 without names",
    "unique identity-token counts",
    "41-to-181 anonymous overlap count and subset boolean",
    "advertised 181 representation-count gate",
    "aggregate difference between first-party 186 and processed 181 counts",
}
EXPECTED_FORBIDDEN = {
    "extract or decompress member payloads",
    "run pickletools or inspect Pickle opcode streams",
    "deserialize Pickle objects",
    "output individual member paths or identity tokens",
    "read schema keys cycle coordinates capacities currents temperatures or lifetimes",
    "derive individual or aggregate L80 support",
    "open Life Labels.zip or any imported Stanford lifetime summary",
}


class ProtocolA16ValidationError(ValueError):
    """Raised when the exact A16 permission contract drifts."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _require_exact_mapping(
    actual: Mapping[str, Any], expected: Mapping[str, Any], label: str
) -> None:
    if dict(actual) != dict(expected):
        raise ProtocolA16ValidationError(f"A16 {label} mapping drifted")


def validate_a16_payload(payload: Mapping[str, Any]) -> None:
    if payload.get("timing_class") != (
        "post_A15_effective_receipt_pre_A15_implementation_lock_pre_first_Stanford_181_member_access"
    ):
        raise ProtocolA16ValidationError("A16 timing class drifted")
    if payload.get("classification") != (
        "forward_permission_contract_erratum_and_replacement_run_not_endpoint_or_model_preregistration"
    ):
        raise ProtocolA16ValidationError("A16 classification drifted")
    expected_supersession = {
        "A15_protocol_was_effective": True,
        "A15_protocol_receipt": (
            "research/early_cycle_shift/q1_protocol_v2/"
            "PROTOCOL_V2_1_AMENDMENT_A15_RECEIPT.json"
        ),
        "A15_protocol_receipt_sha256": (
            "44bf9044220367f7851a1b8443efec88249524bf2fee1d5629739c6e029bd5b5"
        ),
        "A15_effective_manifest": (
            "research/early_cycle_shift/q1_protocol_v2/"
            "PROTOCOL_V2_1_A15_EFFECTIVE_MANIFEST.json"
        ),
        "A15_effective_manifest_sha256": (
            "f8eafb35caa94e29c48f13fb688e44066c0b7f47c90a1145a054a02aefc947f0"
        ),
        "A15_implementation_lock_exists": False,
        "A15_execution_started": False,
        "A15_member_names_seen": False,
        "A15_output_directory_exists": False,
        "A15_status": "superseded_pre_execution_due_to_non_exact_permission_validation",
        "A15_run_id_may_be_reused": False,
        "A15_may_authorize_future_member_access": False,
    }
    _require_exact_mapping(
        payload.get("A15_supersession", {}), expected_supersession, "A15 supersession"
    )
    expected_known = {
        "Stanford_181_archive_path": (
            "D:/LFPData/_lifetwin_custody/"
            "STANFORD_181_PROCESSED_ACQUISITION_V2_1_A14_A1/Stanford_2.zip"
        ),
        "Stanford_181_archive_size_bytes": 6_534_047_028,
        "Stanford_181_archive_md5": "3484565dc7c1dd2baa3df02352bbe8a5",
        "Stanford_181_archive_sha256": (
            "0b79cbec6b28adebb0511df60f28cc8e9bf88eb13101cd660a744112de1e2548"
        ),
        "Stanford_181_member_names_seen": False,
        "Stanford_181_member_payloads_or_pickle_opcodes_seen": False,
        "Stanford_181_schema_coordinates_numeric_or_outcomes_seen": False,
        "Stanford_181_aggregate_qualification_seen": False,
        "analysis_eligible_comparable_development_families": 3,
        "interval_internal_holdout_families": 0,
        "V2_interval_model_predictions_seen": False,
    }
    _require_exact_mapping(payload.get("known_at_freeze", {}), expected_known, "known")
    expected_custody = {
        "byte_custody_receipt": (
            "D:/LFPData/_lifetwin_custody/"
            "STANFORD_181_PROCESSED_ACQUISITION_V2_1_A14_A1/"
            "BYTE_CUSTODY_RECEIPT.json"
        ),
        "byte_custody_receipt_sha256": (
            "b8e2ceb147acc7f792323668d8121bb2cbb2a58bfd5ca18db824bed6f5623a7f"
        ),
        "byte_custody_manifest": (
            "D:/LFPData/_lifetwin_custody/"
            "STANFORD_181_PROCESSED_ACQUISITION_V2_1_A14_A1/"
            "BYTE_CUSTODY_MANIFEST.json"
        ),
        "byte_custody_manifest_sha256": (
            "56b9d8a741bb3561618b22d4db47cf736611fe043d0d97e939dfaee36104be05"
        ),
        "completion_marker": (
            "D:/LFPData/_lifetwin_custody/"
            "STANFORD_181_PROCESSED_ACQUISITION_V2_1_A14_A1/COMPLETE.json"
        ),
        "completion_marker_sha256": (
            "e941be11f1ebeffe6c514017c9c1957878d8f205a39574a975988a560991e384"
        ),
    }
    _require_exact_mapping(
        payload.get("frozen_A14_custody_evidence", {}),
        expected_custody,
        "A14 custody evidence",
    )
    expected_reference = {
        "archive_path": "D:/LFPData/BatteryLife_v11_Stanford_processed/Stanford.zip",
        "archive_size_bytes": 1_353_123_197,
        "archive_sha256": (
            "6e367548ea413cdc837d93b92b9d264e060ce39ba994f4aa8a0b422f810c24b5"
        ),
        "member_count": 41,
        "member_identity_sha256_from_prior_audit": (
            "cf292cf51c8a6b3fd5fa87b2bb3edaa7fd8c967de236ba91eb39373b427fe7f1"
        ),
    }
    _require_exact_mapping(
        payload.get("frozen_Stanford_41_reference", {}),
        expected_reference,
        "Stanford-41 reference",
    )
    contract = payload.get("member_identity_audit_contract", {})
    if contract.get("run_id") != "STANFORD_181_MEMBER_IDENTITY_V2_1_A16_A1":
        raise ProtocolA16ValidationError("A16 run ID drifted")
    allowed_reads = set(contract.get("allowed_archive_reads", []))
    allowed_outputs = set(contract.get("allowed_aggregate_outputs", []))
    forbidden = set(contract.get("forbidden_reads_or_outputs", []))
    if allowed_reads & forbidden or allowed_outputs & forbidden:
        raise ProtocolA16ValidationError("A16 contradictory permission sets")
    if allowed_reads != EXPECTED_ALLOWED_READS:
        raise ProtocolA16ValidationError("A16 allowed archive reads drifted")
    if allowed_outputs != EXPECTED_ALLOWED_OUTPUTS:
        raise ProtocolA16ValidationError("A16 allowed aggregate outputs drifted")
    if forbidden != EXPECTED_FORBIDDEN:
        raise ProtocolA16ValidationError("A16 forbidden operations drifted")
    for key in (
        "allow_and_forbid_sets_must_be_disjoint",
        "unlisted_reads_or_outputs_are_forbidden",
        "path_safety_fail_closed",
        "casefold_duplicate_member_names_fail_closed",
        "casefold_duplicate_identity_tokens_fail_closed",
        "encrypted_members_fail_closed",
        "local_header_or_compressed_bound_failure_fail_closed",
    ):
        if contract.get(key) is not True:
            raise ProtocolA16ValidationError(f"A16 contract guard drifted: {key}")
    if contract.get("CRC_or_member_payload_integrity_claim_allowed") is not False:
        raise ProtocolA16ValidationError("A16 overclaims payload integrity")
    expected_decision = {
        "member_identity_pass_does_not_increment_source_count": True,
        "expected_processed_file_count": 181,
        "all_files_must_have_pkl_suffix": True,
        "all_41_reference_tokens_must_be_present_in_181_for_subset_consistency": True,
        "five_unrepresented_first_party_cells_require_exclusion_crosswalk_or_selection_sensitivity": True,
        "separate_static_pickle_schema_coordinate_and_endpoint_rule_required_before_payload_access": True,
        "support_pass_alone_may_establish_measurement_comparability_or_censoring_representativeness": False,
        "Stanford_41_181_186_may_count_as_separate_families": False,
    }
    _require_exact_mapping(
        payload.get("post_audit_decision_rule", {}), expected_decision, "decision"
    )
    for key in (
        "pickle_payload_or_opcode_access_authorized",
        "numeric_access_authorized",
        "training_authorized",
        "holdout_prediction_commitment_authorized",
        "holdout_scoring_authorized",
    ):
        if payload.get(key) is not False:
            raise ProtocolA16ValidationError(f"A16 authorization drifted: {key}")


def validate_protocol_a16(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    a15 = validate_protocol_a15(root)
    payload = json.loads((root / A16_JSON).read_text(encoding="utf-8"))
    validate_a16_payload(payload)
    if payload.get("parent_effective_protocol_chain_sha256") != a15[
        "effective_protocol_chain_sha256"
    ]:
        raise ProtocolA16ValidationError("A16 parent chain mismatch")
    for section in ("A15_supersession", "frozen_A14_custody_evidence"):
        evidence = payload[section]
        pairs = (
            (
                ("A15_protocol_receipt", "A15_protocol_receipt_sha256"),
                ("A15_effective_manifest", "A15_effective_manifest_sha256"),
            )
            if section == "A15_supersession"
            else (
                ("byte_custody_receipt", "byte_custody_receipt_sha256"),
                ("byte_custody_manifest", "byte_custody_manifest_sha256"),
                ("completion_marker", "completion_marker_sha256"),
            )
        )
        for path_key, hash_key in pairs:
            evidence_path = Path(evidence[path_key])
            if not evidence_path.is_absolute():
                evidence_path = root / evidence_path
            if _sha256(evidence_path) != evidence[hash_key]:
                raise ProtocolA16ValidationError(
                    f"A16 bound evidence drifted: {path_key}"
                )
    archive = Path(payload["known_at_freeze"]["Stanford_181_archive_path"])
    if not archive.is_file() or archive.stat().st_size != 6_534_047_028:
        raise ProtocolA16ValidationError("A16 Stanford archive existence drifted")
    files = {
        A16_JSON.as_posix(): _sha256(root / A16_JSON),
        A16_MARKDOWN.as_posix(): _sha256(root / A16_MARKDOWN),
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    chain = {
        "parent_effective_protocol_chain_sha256": a15[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a16_bundle_sha256": bundle,
    }
    effective = hashlib.sha256(
        json.dumps(chain, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A16_20260824",
        "decision": "A15_superseded_and_A16_exact_permission_member_identity_audit_may_be_implemented",
        "parent_effective_protocol_chain_sha256": a15[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a16_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "pre_member_access_timing_disclosed": True,
            "A15_preserved_and_superseded_pre_execution": True,
            "exact_permission_sets_bound": True,
            "permission_sets_disjoint": True,
            "exact_A14_custody_evidence_bound": True,
            "pickle_payload_or_opcode_access_authorized": False,
            "numeric_access_authorized": False,
            "source_count_increment": 0,
            "training_authorized": False,
        },
    }


def write_protocol_a16_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a16(root)
    (root / A16_RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "chain": [
            {
                "stage": "A15_effective_but_superseded_pre_execution_parent",
                "sha256": result["parent_effective_protocol_chain_sha256"],
            },
            {
                "stage": "A16_exact_permission_contract_erratum",
                "sha256": result["amendment_a16_bundle_sha256"],
            },
        ],
        "superseded_run_id": "STANFORD_181_MEMBER_IDENTITY_V2_1_A15_A1",
        "replacement_run_id": "STANFORD_181_MEMBER_IDENTITY_V2_1_A16_A1",
        "exact_permission_sets_bound": True,
        "individual_member_name_export_authorized": False,
        "pickle_payload_or_opcode_access_authorized": False,
        "numeric_access_authorized": False,
        "source_count_increment": 0,
        "training_authorized": False,
    }
    (root / A16_EFFECTIVE_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
