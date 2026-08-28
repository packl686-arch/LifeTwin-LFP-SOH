"""Validation and hashing for the A14 Stanford-181 byte-custody amendment."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any, Callable, Mapping

from lifetwin.experiments.q1_protocol_v2_a13 import validate_protocol_a13


PROTOCOL_DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A14_JSON = (
    PROTOCOL_DIRECTORY
    / "PROTOCOL_V2_1_AMENDMENT_A14_STANFORD_181_BYTE_CUSTODY_20260824.json"
)
A14_MARKDOWN = (
    PROTOCOL_DIRECTORY
    / "PROTOCOL_V2_1_AMENDMENT_A14_STANFORD_181_BYTE_CUSTODY_20260824.md"
)
A14_RECEIPT = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A14_RECEIPT.json"
A14_EFFECTIVE_MANIFEST = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_A14_EFFECTIVE_MANIFEST.json"


class ProtocolA14ValidationError(ValueError):
    """Raised when the Stanford-181 byte-custody amendment drifts."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_a14_payload(payload: Mapping[str, Any]) -> None:
    known = payload.get("known_at_freeze", {})
    expected_known = {
        "interval_support_qualified_development_families": 4,
        "interval_analysis_eligible_comparable_development_families": 3,
        "interval_internal_holdout_families": 0,
        "Stanford_41_representation_gate": "failed_before_numeric_access",
        "Stanford_41_pickle_deserialized": False,
        "Stanford_41_numeric_capacity_or_lifetime_seen": False,
        "Stanford_181_completed_archive_exists_in_new_target": False,
        "Stanford_181_partial_exists_in_new_target": False,
        "legacy_interrupted_partial_exists": True,
        "legacy_interrupted_partial_size_bytes": 5_890_048,
        "legacy_interrupted_partial_sha256": (
            "3cdd7b2d80f023cf65cde6d05849fd7bfc2c073dac19d267453f2b53c7b7cabf"
        ),
        "legacy_interrupted_partial_member_names_or_payload_seen": False,
        "official_processed_file_HEAD_seen": True,
        "official_processed_file_HEAD_content_length": 6_534_047_028,
        "Farasis_A13_member_structure_completed": True,
        "Farasis_scientific_support_seen": False,
        "V2_interval_model_predictions_seen": False,
    }
    for key, expected in expected_known.items():
        if known.get(key) != expected:
            raise ProtocolA14ValidationError(f"A14 known fact drifted: {key}")
    registry = payload.get("source_registry", {})
    for key, expected in (
        ("source_family_id", "STANFORD_FORMATION_NMC"),
        ("A4_registry_entry", "STANFORD_FORMATION_NMC_full_representation"),
        ("frozen_role", "development_candidate"),
        ("first_party_activity_cell_count", 186),
        ("processed_wrapper_advertised_cell_count", 181),
        ("source_family_count", 1),
    ):
        if registry.get(key) != expected:
            raise ProtocolA14ValidationError(f"A14 source registry drifted: {key}")
    if registry.get(
        "Stanford_41_181_186_representations_may_be_counted_as_independent_families"
    ) is not False:
        raise ProtocolA14ValidationError("A14 permits Stanford pseudo-replication")
    if registry.get("role_change_after_structure_or_support_result_allowed") is not False:
        raise ProtocolA14ValidationError("A14 permits result-dependent role drift")
    record = payload.get("processed_record", {})
    for key, expected in (
        ("record_id", 19688272),
        ("record_url", "https://zenodo.org/records/19688272"),
        ("dataset_doi", "10.5281/zenodo.19688272"),
        ("version", "v11"),
        ("processed_record_license", "CC_BY_4_0"),
        ("upstream_activity_license", "CC_BY_NC_4_0_controls_reuse"),
        ("archive_key", "Stanford_2.zip"),
        (
            "archive_url",
            "https://zenodo.org/api/records/19688272/files/Stanford_2.zip/content",
        ),
        ("archive_size_bytes", 6_534_047_028),
        ("archive_md5", "3484565dc7c1dd2baa3df02352bbe8a5"),
    ):
        if record.get(key) != expected:
            raise ProtocolA14ValidationError(f"A14 official record drifted: {key}")
    legacy = payload.get("legacy_partial_preservation", {})
    for key, expected in (
        (
            "path",
            "D:/LFPData/BatteryLife_v11_Stanford2_processed/Stanford_2.zip.part",
        ),
        ("size_bytes", 5_890_048),
        (
            "sha256",
            "3cdd7b2d80f023cf65cde6d05849fd7bfc2c073dac19d267453f2b53c7b7cabf",
        ),
        ("may_be_deleted_overwritten_renamed_or_resumed", False),
        ("may_seed_the_A14_download", False),
    ):
        if legacy.get(key) != expected:
            raise ProtocolA14ValidationError(f"A14 legacy partial guard drifted: {key}")
    contract = payload.get("processed_byte_custody_contract", {})
    expected_directory = (
        "D:/LFPData/_lifetwin_custody/"
        "STANFORD_181_PROCESSED_ACQUISITION_V2_1_A14_A1"
    )
    for key, expected in (
        ("run_id", "STANFORD_181_PROCESSED_ACQUISITION_V2_1_A14_A1"),
        ("target_directory", expected_directory),
        ("partial_archive", f"{expected_directory}/Stanford_2.zip.partial"),
        ("completed_archive", f"{expected_directory}/Stanford_2.zip"),
    ):
        if contract.get(key) != expected:
            raise ProtocolA14ValidationError(f"A14 custody path or run drifted: {key}")
    if contract.get("partial_archive") == contract.get("completed_archive"):
        raise ProtocolA14ValidationError("A14 partial and completed paths coincide")
    if not str(contract.get("partial_archive", "")).endswith(
        "/Stanford_2.zip.partial"
    ):
        raise ProtocolA14ValidationError("A14 partial suffix drifted")
    if not str(contract.get("completed_archive", "")).endswith("/Stanford_2.zip"):
        raise ProtocolA14ValidationError("A14 completed filename drifted")
    if contract.get("expected_size_bytes") != record.get("archive_size_bytes"):
        raise ProtocolA14ValidationError("A14 custody size differs from official record")
    if contract.get("expected_md5") != record.get("archive_md5"):
        raise ProtocolA14ValidationError("A14 custody MD5 differs from official record")
    if contract.get("leading_ZIP_magic_required") is not True:
        raise ProtocolA14ValidationError("A14 ZIP magic requirement drifted")
    if contract.get("minimum_free_bytes_before_start") != 10_737_418_240:
        raise ProtocolA14ValidationError("A14 free-space guard drifted")
    forbidden = {
        "resume from or concatenate the historical partial fragment",
        "list ZIP member names",
        "extract or open ZIP members",
        "run pickletools or deserialize Pickle objects",
        "read schema keys cycle coordinates capacities or lifetime values",
        "open or import Life Labels.zip or Stanford life-label summaries",
        "derive individual or aggregate endpoint counts",
        "train models",
    }
    if not forbidden.issubset(
        set(contract.get("forbidden_before_separate_representation_and_endpoint_rule", []))
    ):
        raise ProtocolA14ValidationError("A14 custody boundary weakened")
    for key in (
        "failed_or_partial_download_must_not_be_called_acquired",
        "completed_verified_archive_may_not_be_overwritten",
        "pre_acquisition_receipt_requires_new_partial_completed_and_target_directory_absent",
    ):
        if contract.get(key) is not True:
            raise ProtocolA14ValidationError(f"A14 transport guard drifted: {key}")
    next_step = payload.get("next_step_after_success", {})
    for key in (
        "numeric_capacity_access_before_that_rule_allowed",
        "imported_lifetime_labels_allowed",
        "support_threshold_lowering_allowed",
    ):
        if next_step.get(key) is not False:
            raise ProtocolA14ValidationError(f"A14 next-step boundary drifted: {key}")
    for key in (
        "measurement_comparability_required_before_analysis_count",
        "censoring_representativeness_or_exclusion_crosswalk_required_for_unqualified_primary_claim",
    ):
        if next_step.get(key) is not True:
            raise ProtocolA14ValidationError(f"A14 scientific gate weakened: {key}")
    for key in (
        "member_listing_authorized",
        "pickle_static_or_deserialization_access_authorized",
        "numeric_access_authorized",
        "training_authorized",
        "holdout_prediction_commitment_authorized",
        "holdout_scoring_authorized",
    ):
        if payload.get(key) is not False:
            raise ProtocolA14ValidationError(f"A14 authorization drifted: {key}")


def validate_a14_preacquisition_filesystem_state(
    payload: Mapping[str, Any],
    *,
    path_exists: Callable[[Path], bool] | None = None,
    path_size: Callable[[Path], int] | None = None,
    path_sha256: Callable[[Path], str] | None = None,
    free_bytes: Callable[[Path], int] | None = None,
) -> dict[str, object]:
    """Fail closed unless the new target is absent and legacy partial preserved."""
    exists = path_exists or (lambda path: path.exists())
    size = path_size or (lambda path: path.stat().st_size)
    sha256 = path_sha256 or _sha256
    available = free_bytes or (lambda path: shutil.disk_usage(path.anchor).free)
    contract = payload["processed_byte_custody_contract"]
    target = Path(contract["target_directory"])
    partial = Path(contract["partial_archive"])
    completed = Path(contract["completed_archive"])
    for label, path in (
        ("target directory", target),
        ("new partial archive", partial),
        ("new completed archive", completed),
    ):
        if exists(path):
            raise ProtocolA14ValidationError(f"A14 {label} existed before receipt")
    legacy_contract = payload["legacy_partial_preservation"]
    legacy = Path(legacy_contract["path"])
    if not exists(legacy):
        raise ProtocolA14ValidationError("A14 legacy partial was not preserved")
    if size(legacy) != legacy_contract["size_bytes"]:
        raise ProtocolA14ValidationError("A14 legacy partial size drifted")
    if sha256(legacy) != legacy_contract["sha256"]:
        raise ProtocolA14ValidationError("A14 legacy partial hash drifted")
    free = available(Path(contract["target_directory"]))
    if free < contract["minimum_free_bytes_before_start"]:
        raise ProtocolA14ValidationError("A14 free-space guard failed")
    return {
        "new_target_directory_absent_before_effective_receipt": True,
        "new_partial_archive_absent_before_effective_receipt": True,
        "new_completed_archive_absent_before_effective_receipt": True,
        "legacy_partial_preserved_with_frozen_identity": True,
        "free_bytes_before_effective_receipt": free,
    }


def validate_protocol_a14(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    a13 = validate_protocol_a13(root)
    payload = json.loads((root / A14_JSON).read_text(encoding="utf-8"))
    validate_a14_payload(payload)
    if payload.get("parent_effective_protocol_chain_sha256") != a13[
        "effective_protocol_chain_sha256"
    ]:
        raise ProtocolA14ValidationError("A14 parent chain mismatch")
    files = {
        A14_JSON.as_posix(): _sha256(root / A14_JSON),
        A14_MARKDOWN.as_posix(): _sha256(root / A14_MARKDOWN),
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    chain = {
        "parent_effective_protocol_chain_sha256": a13[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a14_bundle_sha256": bundle,
    }
    effective = hashlib.sha256(
        json.dumps(chain, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A14_20260824",
        "decision": "Stanford_181_processed_archive_may_be_acquired_into_fresh_byte_custody_only",
        "parent_effective_protocol_chain_sha256": a13[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a14_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "legacy_partial_exposure_disclosed": True,
            "legacy_partial_resume_forbidden": True,
            "Stanford_development_role_frozen": True,
            "Stanford_representations_count_as_one_family": True,
            "byte_custody_only": True,
            "numeric_access_authorized": False,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        },
    }


def write_protocol_a14_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a14(root)
    payload = json.loads((root / A14_JSON).read_text(encoding="utf-8"))
    preacquisition = validate_a14_preacquisition_filesystem_state(payload)
    result["assertions"].update(preacquisition)
    (root / A14_RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "chain": [
            {
                "stage": "A13_effective_parent",
                "sha256": result["parent_effective_protocol_chain_sha256"],
            },
            {
                "stage": "A14_Stanford_181_fresh_processed_byte_custody",
                "sha256": result["amendment_a14_bundle_sha256"],
            },
        ],
        "Stanford_custody_run_id": (
            "STANFORD_181_PROCESSED_ACQUISITION_V2_1_A14_A1"
        ),
        "preacquisition_filesystem_state": preacquisition,
        "member_listing_authorized": False,
        "pickle_static_or_deserialization_access_authorized": False,
        "numeric_access_authorized": False,
        "training_authorized": False,
        "holdout_scoring_authorized": False,
    }
    (root / A14_EFFECTIVE_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
