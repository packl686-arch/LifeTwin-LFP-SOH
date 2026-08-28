"""Validation and receipt writer for LifeTwin protocol V2.1/A30."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a29 import validate_protocol_a29


DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A30_JSON = DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A30_STANFORD_ARCHIVE_PATH_IDENTITY_"
    "ERRATUM_20260824.json"
)
A30_MD = DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A30_STANFORD_ARCHIVE_PATH_IDENTITY_"
    "ERRATUM_20260824.md"
)
A30_RECEIPT = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A30_RECEIPT.json"
A30_MANIFEST = DIRECTORY / "PROTOCOL_V2_1_A30_EFFECTIVE_MANIFEST.json"
CANONICAL_ARCHIVE = (
    "D:/LFPData/_lifetwin_custody/"
    "STANFORD_181_PROCESSED_ACQUISITION_V2_1_A14_A1/Stanford_2.zip"
)
FORBIDDEN_ARCHIVE = "D:/LFPData/BatteryLife_v11_Stanford_processed/Stanford.zip"
EXPECTED_SIZE = 6_534_047_028
EXPECTED_SHA256 = "0b79cbec6b28adebb0511df60f28cc8e9bf88eb13101cd660a744112de1e2548"


class ProtocolA30ValidationError(ValueError):
    """Raised when the frozen A30 archive correction drifts."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _equal(actual: Any, expected: Any, label: str) -> None:
    if actual != expected:
        raise ProtocolA30ValidationError(f"A30 {label} drifted")


def _bools(
    mapping: Mapping[str, Any],
    keys: tuple[str, ...],
    expected: bool,
    label: str,
) -> None:
    for key in keys:
        if mapping.get(key) is not expected:
            raise ProtocolA30ValidationError(f"A30 {label} drifted: {key}")


def validate_a30_payload(payload: Mapping[str, Any]) -> None:
    known = payload.get("known_at_freeze", {})
    for key, expected in {
        "A27_declared_archive_path": FORBIDDEN_ARCHIVE,
        "A27_declared_archive_size_bytes": EXPECTED_SIZE,
        "A27_declared_archive_sha256": EXPECTED_SHA256,
        "A27_declared_path_current_file_size_bytes": 1_353_123_197,
        "A14_completed_archive_path": CANONICAL_ARCHIVE,
        "A14_completed_archive_size_bytes": EXPECTED_SIZE,
        "A14_completed_archive_sha256": EXPECTED_SHA256,
        "A26_result_sha256": (
            "f55de41202cf0c14330ec89febd40075b42989673e718009f78441cdf78ac066"
        ),
    }.items():
        _equal(known.get(key), expected, f"known {key}")
    _bools(
        known,
        (
            "declared_path_size_contradiction_identified",
            "A26_used_A14_completed_archive_path_and_reverified_identity",
        ),
        True,
        "known correction",
    )
    _bools(
        known,
        (
            "A27_declared_path_sha256_computed_during_A30_freeze",
            "A29_implementation_lock_exists",
            "A29_numeric_execution_started",
            "Stanford_numeric_values_or_endpoint_counts_seen",
            "source_or_model_result_seen",
        ),
        False,
        "known unseen disclosure",
    )
    correction = payload.get("archive_identity_correction", {})
    for key, expected in {
        "canonical_archive_path": CANONICAL_ARCHIVE,
        "canonical_archive_size_bytes": EXPECTED_SIZE,
        "canonical_archive_sha256": EXPECTED_SHA256,
        "forbidden_mismatched_path": FORBIDDEN_ARCHIVE,
    }.items():
        _equal(correction.get(key), expected, f"archive {key}")
    _bools(
        correction,
        (
            "A27_archive_path_field_is_superseded",
            "A27_archive_size_and_sha256_fields_remain_correct",
            "execution_must_recompute_size_and_sha256_before_member_access",
            "A14_A26_and_A30_byte_identity_must_match",
        ),
        True,
        "archive requirement",
    )
    _bools(
        correction,
        (
            "fallback_search_or_alternate_archive_selection_allowed",
            "path_may_be_changed_after_result",
            "archive_member_paths_may_be_exported",
            "this_correction_reads_member_names_payloads_or_numeric_values",
        ),
        False,
        "archive boundary",
    )
    boundary = payload.get("A29_inheritance_and_run_boundary", {})
    _equal(
        boundary.get("A30_run_id"),
        "STANFORD_NUMERIC_QC_INTERVAL_SUPPORT_V2_1_A30_A1",
        "run id",
    )
    _equal(
        boundary.get("measurement_comparability_increment_under_A30"),
        0,
        "comparability increment",
    )
    _bools(
        boundary,
        (
            "A29_flow_coordinate_support_comparability_QC_reference_and_firewall_rules_remain_in_force",
            "A29_protocol_files_and_receipts_remain_immutable",
            "A30_implementation_and_test_lock_required_before_numeric_execution",
        ),
        True,
        "inherited requirement",
    )
    _bools(
        boundary,
        (
            "A29_run_id_may_be_executed",
            "training_authorized",
            "RWTH_numeric_qualification_authorized",
            "Tongji_individual_truth_or_scoring_authorized",
            "holdout_prediction_commitment_authorized",
            "holdout_scoring_authorized",
            "tests_or_hashes_equal_scientific_support",
        ),
        False,
        "authorization boundary",
    )


def validate_protocol_a30(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    parent = validate_protocol_a29(root)
    payload = json.loads((root / A30_JSON).read_text(encoding="utf-8"))
    validate_a30_payload(payload)
    _equal(
        payload.get("parent_effective_protocol_chain_sha256"),
        parent["effective_protocol_chain_sha256"],
        "parent chain",
    )
    files = {
        A30_JSON.as_posix(): _sha256(root / A30_JSON),
        A30_MD.as_posix(): _sha256(root / A30_MD),
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    effective = hashlib.sha256(
        json.dumps(
            {"parent": parent["effective_protocol_chain_sha256"], "A30": bundle},
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A30_20260824",
        "decision": "bind_numeric_execution_to_A14_A26_verified_custody_archive_path",
        "parent_effective_protocol_chain_sha256": parent[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a30_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "frozen_before_any_Stanford_numeric_access": True,
            "canonical_archive_path": CANONICAL_ARCHIVE,
            "canonical_archive_size_bytes": EXPECTED_SIZE,
            "canonical_archive_sha256": EXPECTED_SHA256,
            "fallback_archive_selection_allowed": False,
            "training_or_holdout_access_authorized": False,
        },
    }


def write_protocol_a30_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a30(root)
    (root / A30_RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "parent_effective_protocol_chain_sha256": result[
            "parent_effective_protocol_chain_sha256"
        ],
        "amendment_a30_bundle_sha256": result["amendment_a30_bundle_sha256"],
        "run_id": "STANFORD_NUMERIC_QC_INTERVAL_SUPPORT_V2_1_A30_A1",
        "canonical_archive_path": CANONICAL_ARCHIVE,
        "canonical_archive_size_bytes": EXPECTED_SIZE,
        "canonical_archive_sha256": EXPECTED_SHA256,
        "A29_run_id_retired_without_execution": True,
        "training_authorized": False,
        "holdout_numeric_access_or_scoring_authorized": False,
    }
    (root / A30_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
