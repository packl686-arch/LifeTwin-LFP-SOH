"""Exact validation for the post-result A17 Stanford public crosswalk audit."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a16 import validate_protocol_a16


PROTOCOL_DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A17_JSON = (
    PROTOCOL_DIRECTORY
    / "PROTOCOL_V2_1_AMENDMENT_A17_STANFORD_PUBLIC_CROSSWALK_20260824.json"
)
A17_MARKDOWN = (
    PROTOCOL_DIRECTORY
    / "PROTOCOL_V2_1_AMENDMENT_A17_STANFORD_PUBLIC_CROSSWALK_20260824.md"
)
A17_RECEIPT = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A17_RECEIPT.json"
A17_EFFECTIVE_MANIFEST = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_A17_EFFECTIVE_MANIFEST.json"


EXPECTED_ALLOWED_READS = {
    "HTTPS GET of the exact pinned Git tree API URL",
    "HTTPS GET of the exact pinned aging_conditions.py raw URL",
    "parse Git tree path type and object SHA metadata without fetching additional blobs",
    "parse Python AST string-list assignments named Stanford_train_files Stanford_val_files and Stanford_test_files",
    "decode local 181-wrapper and 41-wrapper member paths inside the restricted process for anonymous token comparison",
    "classify anonymous tokens as regular when containing _regular_ reference when containing _ref_ and other otherwise",
}
EXPECTED_ALLOWED_OUTPUTS = {
    "HTTP status final URL response byte count and SHA256 for the two pinned public text responses",
    "Git tree entry count and Stanford-related candidate path count plus path-set SHA256 without paths",
    "official train validation test list counts unique-token count and token-set SHA256 without filenames",
    "official-list to 181-wrapper anonymous overlap count and equality boolean",
    "181-wrapper and 41-wrapper regular reference and other category counts",
    "41-to-181 overlap counts stratified by regular reference and other category",
    "mechanism interpretation limited to list-version or reference-cell representation mismatch",
    "unresolved first-party 186 to processed 181 exclusion count",
}
EXPECTED_FORBIDDEN = {
    "fetch any Git blob other than the exact aging_conditions.py URL",
    "fetch or open Life Labels dataset archives or Pickle payloads",
    "run pickletools or deserialize local members",
    "output individual public filenames local member paths or identity tokens",
    "read local schema coordinates capacities currents temperatures lifetimes or endpoints",
    "derive individual or aggregate L80 support",
    "infer exclusion reasons from file size follow-up length or lifetime",
    "rewrite A16 representation gate as passed",
}


class ProtocolA17ValidationError(ValueError):
    """Raised when the A17 source or permission contract drifts."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _require_exact(actual: Mapping[str, Any], expected: Mapping[str, Any], label: str) -> None:
    if dict(actual) != dict(expected):
        raise ProtocolA17ValidationError(f"A17 {label} mapping drifted")


def validate_a17_payload(payload: Mapping[str, Any]) -> None:
    if payload.get("timing_class") != (
        "post_A16_38_of_41_identity_overlap_result_pre_public_code_retrieval_pre_any_member_payload_access"
    ):
        raise ProtocolA17ValidationError("A17 timing class drifted")
    if payload.get("classification") != (
        "post_result_outcome_free_public_identity_crosswalk_mechanism_audit_not_A16_retry_not_endpoint_or_model_preregistration"
    ):
        raise ProtocolA17ValidationError("A17 classification drifted")
    expected_known = {
        "A16_run_id": "STANFORD_181_MEMBER_IDENTITY_V2_1_A16_A1",
        "A16_result_sha256": (
            "1f02962d0a2dfbb1f8e3416f880c657a4d17368bb4c1372e7d58cbb6d013f129"
        ),
        "A16_primary_unique_identity_tokens": 181,
        "A16_reference_unique_identity_tokens": 41,
        "A16_anonymous_overlap_count": 38,
        "A16_all_41_reference_tokens_present_in_181": False,
        "A16_combined_representation_metadata_gate": "failed",
        "A16_scientific_support_status": "not_evaluated",
        "Stanford_member_payloads_or_pickle_opcodes_seen": False,
        "Stanford_numeric_or_outcome_values_seen": False,
        "public_GitHub_search_after_A16_exposed_Stanford_filename_lists": True,
        "public_search_exposure_was_source_code_metadata_not_local_outcome_data": True,
        "first_party_activity_cell_count": 186,
        "processed_wrapper_advertised_cell_count": 181,
        "analysis_eligible_comparable_development_families": 3,
        "interval_internal_holdout_families": 0,
    }
    _require_exact(payload.get("known_at_freeze", {}), expected_known, "known")
    expected_source = {
        "repository": "https://github.com/Ruifeng-Tan/BatteryLife",
        "commit": "3b17bb53202e10711deae0448c91f84144bb3dd9",
        "tree_API_url": (
            "https://api.github.com/repos/Ruifeng-Tan/BatteryLife/git/trees/"
            "3b17bb53202e10711deae0448c91f84144bb3dd9?recursive=1"
        ),
        "aging_conditions_raw_url": (
            "https://raw.githubusercontent.com/Ruifeng-Tan/BatteryLife/"
            "3b17bb53202e10711deae0448c91f84144bb3dd9/aging_conditions.py"
        ),
        "additional_blob_fetches_authorized": False,
        "Life_Labels_or_dataset_payload_fetch_authorized": False,
    }
    _require_exact(
        payload.get("public_source_lock", {}), expected_source, "public source"
    )
    contract = payload.get("crosswalk_audit_contract", {})
    if contract.get("run_id") != "STANFORD_PUBLIC_IDENTITY_CROSSWALK_V2_1_A17_A1":
        raise ProtocolA17ValidationError("A17 run ID drifted")
    reads = set(contract.get("allowed_reads", []))
    outputs = set(contract.get("allowed_aggregate_outputs", []))
    forbidden = set(contract.get("forbidden_reads_or_outputs", []))
    if reads & forbidden or outputs & forbidden:
        raise ProtocolA17ValidationError("A17 contradictory permission sets")
    if reads != EXPECTED_ALLOWED_READS:
        raise ProtocolA17ValidationError("A17 allowed reads drifted")
    if outputs != EXPECTED_ALLOWED_OUTPUTS:
        raise ProtocolA17ValidationError("A17 allowed outputs drifted")
    if forbidden != EXPECTED_FORBIDDEN:
        raise ProtocolA17ValidationError("A17 forbidden operations drifted")
    if contract.get("allow_and_forbid_sets_must_be_disjoint") is not True:
        raise ProtocolA17ValidationError("A17 disjointness guard drifted")
    if contract.get("unlisted_reads_or_outputs_are_forbidden") is not True:
        raise ProtocolA17ValidationError("A17 closed-world guard drifted")
    if contract.get("identity_token_normalization") != (
        "casefolded PurePosixPath basename stem"
    ):
        raise ProtocolA17ValidationError("A17 identity normalization drifted")
    if contract.get("category_precedence") != [
        "reference_if_token_contains__ref_",
        "regular_if_token_contains__regular_",
        "other",
    ]:
        raise ProtocolA17ValidationError("A17 category rule drifted")
    expected_decision = {
        "A16_failure_is_immutable": True,
        "official_list_exactly_matching_181_may_support_processed_list_provenance_only": True,
        "reference_category_explaining_three_mismatches_may_not_convert_A16_to_pass": True,
        "first_party_186_to_processed_181_exclusion_crosswalk_remains_required": True,
        "additional_candidate_source_files_require_a_new_protocol_before_content_fetch": True,
        "crosswalk_mechanism_result_does_not_increment_source_count": True,
        "payload_schema_coordinate_endpoint_or_support_access_authorized": False,
    }
    _require_exact(
        payload.get("post_audit_decision_rule", {}), expected_decision, "decision"
    )
    for key in (
        "numeric_access_authorized",
        "training_authorized",
        "holdout_prediction_commitment_authorized",
        "holdout_scoring_authorized",
    ):
        if payload.get(key) is not False:
            raise ProtocolA17ValidationError(f"A17 authorization drifted: {key}")


def validate_protocol_a17(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    a16 = validate_protocol_a16(root)
    payload = json.loads((root / A17_JSON).read_text(encoding="utf-8"))
    validate_a17_payload(payload)
    if payload.get("parent_effective_protocol_chain_sha256") != a16[
        "effective_protocol_chain_sha256"
    ]:
        raise ProtocolA17ValidationError("A17 parent chain mismatch")
    result_path = (
        root
        / "research/early_cycle_shift/q1_v2_outputs/"
        "stanford_181_member_identity_v2_1_a16_a1/"
        "stanford_member_identity_audit.json"
    )
    if _sha256(result_path) != payload["known_at_freeze"]["A16_result_sha256"]:
        raise ProtocolA17ValidationError("A17 bound A16 result drifted")
    files = {
        A17_JSON.as_posix(): _sha256(root / A17_JSON),
        A17_MARKDOWN.as_posix(): _sha256(root / A17_MARKDOWN),
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    chain = {
        "parent_effective_protocol_chain_sha256": a16[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a17_bundle_sha256": bundle,
    }
    effective = hashlib.sha256(
        json.dumps(chain, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A17_20260824",
        "decision": "post_result_public_crosswalk_mechanism_audit_may_run_once_without_payload_or_numeric_access",
        "parent_effective_protocol_chain_sha256": a16[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a17_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "post_result_timing_disclosed": True,
            "A16_failure_immutable": True,
            "exact_public_sources_bound": True,
            "exact_permission_sets_bound": True,
            "additional_blob_fetch_authorized": False,
            "payload_or_numeric_access_authorized": False,
            "source_count_increment": 0,
            "training_authorized": False,
        },
    }


def write_protocol_a17_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a17(root)
    (root / A17_RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "chain": [
            {
                "stage": "A16_effective_parent_with_failed_representation_gate",
                "sha256": result["parent_effective_protocol_chain_sha256"],
            },
            {
                "stage": "A17_post_result_public_identity_crosswalk_mechanism",
                "sha256": result["amendment_a17_bundle_sha256"],
            },
        ],
        "run_id": "STANFORD_PUBLIC_IDENTITY_CROSSWALK_V2_1_A17_A1",
        "A16_failure_immutable": True,
        "additional_blob_fetch_authorized": False,
        "payload_or_numeric_access_authorized": False,
        "source_count_increment": 0,
        "training_authorized": False,
    }
    (root / A17_EFFECTIVE_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
