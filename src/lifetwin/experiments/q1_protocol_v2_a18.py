"""Validation and receipt writer for LifeTwin protocol V2.1/A18."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a17 import validate_protocol_a17


PROTOCOL_DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A18_JSON = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A18_STANFORD_SPLIT_FIREWALL_AND_FIRST_PARTY_DISCOVERY_20260824.json"
A18_MARKDOWN = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A18_STANFORD_SPLIT_FIREWALL_AND_FIRST_PARTY_DISCOVERY_20260824.md"
A18_RECEIPT = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A18_RECEIPT.json"
A18_EFFECTIVE_MANIFEST = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_A18_EFFECTIVE_MANIFEST.json"


class ProtocolA18ValidationError(ValueError):
    """Raised when A18 lineage, firewall, or landing-page permissions drift."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _exact(actual: Mapping[str, Any], expected: Mapping[str, Any], label: str) -> None:
    if dict(actual) != dict(expected):
        raise ProtocolA18ValidationError(f"A18 {label} drifted")


def validate_a18_payload(payload: Mapping[str, Any]) -> None:
    if payload.get("timing_class") != "post_A17_processed_list_match_pre_any_Stanford_payload_schema_numeric_endpoint_or_support_access_pre_data_matr_io_8_GET":
        raise ProtocolA18ValidationError("A18 timing drifted")
    known = payload.get("known_at_freeze", {})
    if known.get("A17_result_sha256") != "dea6ca24ab3ae008ee9185e8a8c21c9378c32454959060b0401f3e04922191c2":
        raise ProtocolA18ValidationError("A18 A17-result binding drifted")
    if known.get("Stanford_payload_schema_numeric_endpoint_or_support_seen") is not False:
        raise ProtocolA18ValidationError("A18 prior-access disclosure drifted")
    firewall = payload.get("third_party_split_firewall", {})
    expected_uses = {
        "feature_input",
        "outer_fold_assignment",
        "inner_fold_assignment",
        "model_or_hyperparameter_selection",
        "abstention_or_threshold_selection",
        "calibration_partition",
        "evaluation_grouping_or_claim_unit",
    }
    if set(firewall.get("forbidden_future_uses", [])) != expected_uses:
        raise ProtocolA18ValidationError("A18 forbidden split uses drifted")
    expected_markers = {
        "BatteryLife_split",
        "BatteryLife_train",
        "BatteryLife_validation",
        "BatteryLife_test",
        "Stanford_train_files",
        "Stanford_val_files",
        "Stanford_test_files",
        "third_party_split_label",
    }
    if set(firewall.get("forbidden_field_markers", [])) != expected_markers:
        raise ProtocolA18ValidationError("A18 forbidden field markers drifted")
    expected_firewall_scalars = {
        "metadata_source_role": "pinned_BatteryLife_third_party_processed_wrapper_provenance_only",
        "standardized_release_must_drop_third_party_split_fields": True,
        "outer_evaluation_unit": "source_family_id",
        "Stanford_source_family_count": 1,
        "inner_CV_may_reuse_BatteryLife_split": False,
        "unknown_third_party_split_alias_policy": "fail_closed",
    }
    for key, expected in expected_firewall_scalars.items():
        if firewall.get(key) != expected:
            raise ProtocolA18ValidationError(f"A18 firewall scalar drifted: {key}")
    discovery = payload.get("first_party_discovery_contract", {})
    if discovery.get("run_id") != "STANFORD_FIRST_PARTY_LANDING_DISCOVERY_V2_1_A18_A1":
        raise ProtocolA18ValidationError("A18 run ID drifted")
    if discovery.get("exact_URL") != "https://data.matr.io/8/":
        raise ProtocolA18ValidationError("A18 first-party URL drifted")
    expected_reads = {
        "one HTTPS GET of the exact data.matr.io/8 landing URL",
        "parse HTML title visible aggregate text and hyperlink attributes in memory",
        "classify hyperlinks by scheme host and suffix without following them",
    }
    expected_outputs = {
        "HTTP status final URL response byte count content type and SHA256",
        "HTML title and page language when present",
        "total hyperlink count unique hyperlink count same-host count and suffix counts",
        "sorted hyperlink-set SHA256 without URLs",
        "up to 100 total words of public aggregate statements containing Stanford and 181 or 186 after rejecting identity-like tokens",
        "whether a first-party paper documentation or supplementary link candidate exists without following it",
    }
    expected_forbidden = {
        "follow any hyperlink or fetch any archive paper supplement API or dataset payload",
        "open local Stanford ZIP members or Pickle payloads",
        "output individual cell filenames identity tokens or imported Life Labels",
        "read schema coordinates capacities currents temperatures lifetimes endpoints or support counts",
        "infer exclusions from file size follow-up length or outcome proxies",
        "treat the BatteryLife processed split as a Stanford first-party split",
        "increment Stanford source count or authorize training",
    }
    if set(discovery.get("allowed_reads", [])) != expected_reads:
        raise ProtocolA18ValidationError("A18 allowed reads drifted")
    if set(discovery.get("allowed_aggregate_outputs", [])) != expected_outputs:
        raise ProtocolA18ValidationError("A18 allowed outputs drifted")
    if set(discovery.get("forbidden_reads_or_outputs", [])) != expected_forbidden:
        raise ProtocolA18ValidationError("A18 forbidden operations drifted")
    if discovery.get("unlisted_reads_or_outputs_are_forbidden") is not True:
        raise ProtocolA18ValidationError("A18 closed-world guard drifted")
    if discovery.get("maximum_response_bytes") != 5_000_000:
        raise ProtocolA18ValidationError("A18 response limit drifted")
    for key in (
        "numeric_access_authorized",
        "training_authorized",
        "holdout_prediction_commitment_authorized",
        "holdout_scoring_authorized",
    ):
        if payload.get(key) is not False:
            raise ProtocolA18ValidationError(f"A18 authorization drifted: {key}")


def validate_protocol_a18(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    parent = validate_protocol_a17(root)
    payload = json.loads((root / A18_JSON).read_text(encoding="utf-8"))
    validate_a18_payload(payload)
    if payload.get("parent_effective_protocol_chain_sha256") != parent["effective_protocol_chain_sha256"]:
        raise ProtocolA18ValidationError("A18 parent chain drifted")
    result_path = root / "research/early_cycle_shift/q1_v2_outputs/stanford_public_identity_crosswalk_v2_1_a17_a1/stanford_public_identity_crosswalk_audit.json"
    if _sha256(result_path) != payload["known_at_freeze"]["A17_result_sha256"]:
        raise ProtocolA18ValidationError("A18 bound A17 result drifted")
    files = {A18_JSON.as_posix(): _sha256(root / A18_JSON), A18_MARKDOWN.as_posix(): _sha256(root / A18_MARKDOWN)}
    bundle = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    effective = hashlib.sha256(json.dumps({"parent": parent["effective_protocol_chain_sha256"], "A18": bundle}, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A18_20260824",
        "decision": "split_firewall_effective_and_exact_first_party_landing_discovery_may_run_once",
        "parent_effective_protocol_chain_sha256": parent["effective_protocol_chain_sha256"],
        "amendment_a18_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "third_party_split_provenance_only": True,
            "outer_unit_is_source_family": True,
            "Stanford_family_count": 1,
            "exact_landing_URL_only": True,
            "link_follow_authorized": False,
            "payload_or_numeric_access_authorized": False,
            "source_count_increment": 0,
            "training_authorized": False,
        },
    }


def write_protocol_a18_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a18(root)
    (root / A18_RECEIPT).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "parent_effective_protocol_chain_sha256": result["parent_effective_protocol_chain_sha256"],
        "amendment_a18_bundle_sha256": result["amendment_a18_bundle_sha256"],
        "run_id": "STANFORD_FIRST_PARTY_LANDING_DISCOVERY_V2_1_A18_A1",
        "third_party_split_role": "processed_wrapper_provenance_only",
        "link_follow_authorized": False,
        "payload_or_numeric_access_authorized": False,
        "source_count_increment": 0,
        "training_authorized": False,
    }
    (root / A18_EFFECTIVE_MANIFEST).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result
