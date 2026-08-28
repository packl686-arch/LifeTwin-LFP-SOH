"""Validation and receipt writer for LifeTwin protocol V2.1/A20."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a19 import validate_protocol_a19


DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A20_JSON = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A20_STANFORD_EXTERNAL_HTML_LINEAGE_20260824.json"
A20_MD = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A20_STANFORD_EXTERNAL_HTML_LINEAGE_20260824.md"
A20_RECEIPT = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A20_RECEIPT.json"
A20_MANIFEST = DIRECTORY / "PROTOCOL_V2_1_A20_EFFECTIVE_MANIFEST.json"


class ProtocolA20ValidationError(ValueError):
    """Raised when the A20 correction contract drifts."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_a20_payload(payload: Mapping[str, Any]) -> None:
    if payload.get("timing_class") != "post_A19_zero_or_multiple_DOI_link_failure_pre_any_external_landing_link_follow_pre_Stanford_payload_schema_numeric_access":
        raise ProtocolA20ValidationError("A20 timing drifted")
    known = payload.get("known_at_freeze", {})
    if known.get("A19_failed_artifact_sha256") != "c0cdd09ddb2286327236ab2db4f5b29469e3ad4b357933e6f80bbd96654a8267":
        raise ProtocolA20ValidationError("A20 A19-failure binding drifted")
    if known.get("A19_publication_page_fetched") is not False or known.get("Stanford_payload_schema_numeric_endpoint_or_support_seen") is not False:
        raise ProtocolA20ValidationError("A20 access disclosure drifted")
    contract = payload.get("external_HTML_contract", {})
    expected_reads = {
        "refetch exact data.matr.io/8 landing page and require frozen SHA256",
        "select HTTPS hyperlinks with host other than data.matr.io and non-archive non-download paths",
        "follow HTTP redirects for at most three selected candidates",
        "read only successful final HTML responses and parse title citation metadata and aggregate text",
    }
    expected_outputs = {
        "selected candidate count exact requested and final public URLs status content type bytes SHA256 and redirect counts",
        "per-candidate HTML title citation title DOI journal date and author count",
        "up to 200 total words of aggregate statements containing Stanford formation cells and 181 or 186",
        "whether any candidate explicitly explains a non-outcome 186-to-181 difference",
    }
    expected_forbidden = {
        "follow same-host links or more than three external candidates",
        "fetch any URL whose selected path ends in tgz gz zip tar csv json mat parquet pkl xlsx pdf or contains download",
        "read a final response whose content type is not HTML",
        "follow links found inside selected external pages",
        "open local Stanford ZIP members or Pickle payloads",
        "output individual cell filenames identity tokens or imported Life Labels",
        "read schema coordinates capacities currents temperatures lifetimes endpoints or support counts",
        "infer exclusions from file size follow-up length or outcome proxies",
        "reuse BatteryLife split labels in any modeling role",
        "increment source counts or authorize training",
    }
    if set(contract.get("allowed_reads", [])) != expected_reads:
        raise ProtocolA20ValidationError("A20 allowed reads drifted")
    if set(contract.get("allowed_aggregate_outputs", [])) != expected_outputs:
        raise ProtocolA20ValidationError("A20 allowed outputs drifted")
    if set(contract.get("forbidden_reads_or_outputs", [])) != expected_forbidden:
        raise ProtocolA20ValidationError("A20 forbidden operations drifted")
    scalars = {
        "exact_landing_URL": "https://data.matr.io/8/",
        "landing_response_sha256_must_match": "e3001d7d4b273700d74f74ab1c84f6e2f5e659e94a7236061b4445fdc0542d2a",
        "maximum_candidate_count": 3,
        "maximum_HTML_bytes_per_candidate": 10_000_000,
        "unlisted_reads_or_outputs_are_forbidden": True,
    }
    for key, expected in scalars.items():
        if contract.get(key) != expected:
            raise ProtocolA20ValidationError(f"A20 scalar drifted: {key}")
    if payload.get("post_audit_rule", {}).get("A19_failure_is_immutable") is not True:
        raise ProtocolA20ValidationError("A20 A19 immutability drifted")
    for key in ("numeric_access_authorized", "training_authorized", "holdout_prediction_commitment_authorized", "holdout_scoring_authorized"):
        if payload.get(key) is not False:
            raise ProtocolA20ValidationError(f"A20 authorization drifted: {key}")


def validate_protocol_a20(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    parent = validate_protocol_a19(root)
    payload = json.loads((root / A20_JSON).read_text(encoding="utf-8"))
    validate_a20_payload(payload)
    if payload.get("parent_effective_protocol_chain_sha256") != parent["effective_protocol_chain_sha256"]:
        raise ProtocolA20ValidationError("A20 parent chain drifted")
    failed = root / "research/early_cycle_shift/q1_v2_outputs/stanford_first_party_doi_lineage_v2_1_a19_a1/FAILED.json"
    if _sha256(failed) != payload["known_at_freeze"]["A19_failed_artifact_sha256"]:
        raise ProtocolA20ValidationError("A20 bound A19 failure drifted")
    files = {A20_JSON.as_posix(): _sha256(root / A20_JSON), A20_MD.as_posix(): _sha256(root / A20_MD)}
    bundle = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    effective = hashlib.sha256(json.dumps({"parent": parent["effective_protocol_chain_sha256"], "A20": bundle}, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A20_20260824",
        "decision": "up_to_three_external_nonarchive_HTML_lineage_candidates_may_run_once",
        "parent_effective_protocol_chain_sha256": parent["effective_protocol_chain_sha256"],
        "amendment_a20_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "A19_failure_immutable": True,
            "maximum_candidates": 3,
            "archive_PDF_payload_access_authorized": False,
            "local_payload_or_numeric_access_authorized": False,
            "source_count_increment": 0,
            "training_authorized": False,
        },
    }


def write_protocol_a20_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a20(root)
    (root / A20_RECEIPT).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "parent_effective_protocol_chain_sha256": result["parent_effective_protocol_chain_sha256"],
        "amendment_a20_bundle_sha256": result["amendment_a20_bundle_sha256"],
        "run_id": "STANFORD_EXTERNAL_HTML_LINEAGE_V2_1_A20_A1",
        "A19_failure_immutable": True,
        "archive_PDF_payload_access_authorized": False,
        "local_payload_or_numeric_access_authorized": False,
        "source_count_increment": 0,
        "training_authorized": False,
    }
    (root / A20_MANIFEST).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result
