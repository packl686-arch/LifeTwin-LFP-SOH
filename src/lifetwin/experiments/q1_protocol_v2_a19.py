"""Validation and receipt writer for LifeTwin protocol V2.1/A19."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a18 import validate_protocol_a18


DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A19_JSON = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A19_STANFORD_FIRST_PARTY_DOI_LINEAGE_20260824.json"
A19_MD = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A19_STANFORD_FIRST_PARTY_DOI_LINEAGE_20260824.md"
A19_RECEIPT = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A19_RECEIPT.json"
A19_MANIFEST = DIRECTORY / "PROTOCOL_V2_1_A19_EFFECTIVE_MANIFEST.json"


class ProtocolA19ValidationError(ValueError):
    """Raised when the A19 public-lineage contract drifts."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_a19_payload(payload: Mapping[str, Any]) -> None:
    if payload.get("timing_class") != "post_A18_landing_audit_pre_DOI_resolution_pre_any_Stanford_payload_schema_numeric_endpoint_or_support_access":
        raise ProtocolA19ValidationError("A19 timing drifted")
    known = payload.get("known_at_freeze", {})
    if known.get("A18_result_sha256") != "4266985dd3a4755886b5c126e4c60aee1d72cee84bb427c88eaea4b04eb1e195":
        raise ProtocolA19ValidationError("A19 A18-result binding drifted")
    if known.get("Stanford_payload_schema_numeric_endpoint_or_support_seen") is not False:
        raise ProtocolA19ValidationError("A19 prior-access disclosure drifted")
    contract = payload.get("publication_lineage_contract", {})
    expected_reads = {
        "refetch exact data.matr.io/8 landing page and require the frozen SHA256",
        "select exactly one hyperlink whose normalized hostname is doi.org without exporting other links",
        "resolve that DOI hyperlink through HTTP redirects to one final HTML publication landing page",
        "parse HTML title citation metadata and visible aggregate text in memory",
    }
    expected_outputs = {
        "DOI URL redirect hop count final publication URL HTTP status content type byte count and SHA256",
        "citation title DOI publication date journal and author count when present",
        "up to 200 words of public aggregate statements containing Stanford formation cells and 181 or 186 after rejecting identity-like tokens",
        "booleans for whether 181 and 186 refer to cells activities tests or processed records",
        "whether the five-record difference has an explicit non-outcome exclusion explanation",
    }
    expected_forbidden = {
        "follow any non-DOI landing hyperlink",
        "fetch PDF supplementary files archives APIs or dataset payloads",
        "open local Stanford ZIP members or Pickle payloads",
        "output individual cell filenames identity tokens or imported Life Labels",
        "read schema coordinates capacities currents temperatures lifetimes endpoints or support counts",
        "infer exclusions from file size follow-up length or outcome proxies",
        "reuse BatteryLife train validation or test labels for any LifeTwin modeling role",
        "increment source counts or authorize training",
    }
    if set(contract.get("allowed_reads", [])) != expected_reads:
        raise ProtocolA19ValidationError("A19 allowed reads drifted")
    if set(contract.get("allowed_aggregate_outputs", [])) != expected_outputs:
        raise ProtocolA19ValidationError("A19 allowed outputs drifted")
    if set(contract.get("forbidden_reads_or_outputs", [])) != expected_forbidden:
        raise ProtocolA19ValidationError("A19 forbidden operations drifted")
    expected_scalars = {
        "exact_landing_URL": "https://data.matr.io/8/",
        "landing_response_sha256_must_match": "e3001d7d4b273700d74f74ab1c84f6e2f5e659e94a7236061b4445fdc0542d2a",
        "DOI_link_count_must_equal": 1,
        "final_content_type_must_be_HTML": True,
        "maximum_landing_bytes": 5_000_000,
        "maximum_publication_HTML_bytes": 10_000_000,
        "unlisted_reads_or_outputs_are_forbidden": True,
    }
    for key, expected in expected_scalars.items():
        if contract.get(key) != expected:
            raise ProtocolA19ValidationError(f"A19 scalar drifted: {key}")
    rule = payload.get("post_audit_rule", {})
    if rule.get("third_party_split_firewall_remains_effective") is not True or rule.get("Stanford_development_family_count_increment") != 0:
        raise ProtocolA19ValidationError("A19 post-audit rule drifted")
    for key in ("numeric_access_authorized", "training_authorized", "holdout_prediction_commitment_authorized", "holdout_scoring_authorized"):
        if payload.get(key) is not False:
            raise ProtocolA19ValidationError(f"A19 authorization drifted: {key}")


def validate_protocol_a19(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    parent = validate_protocol_a18(root)
    payload = json.loads((root / A19_JSON).read_text(encoding="utf-8"))
    validate_a19_payload(payload)
    if payload.get("parent_effective_protocol_chain_sha256") != parent["effective_protocol_chain_sha256"]:
        raise ProtocolA19ValidationError("A19 parent chain drifted")
    a18_result = root / "research/early_cycle_shift/q1_v2_outputs/stanford_first_party_landing_discovery_v2_1_a18_a1/stanford_first_party_landing_audit.json"
    if _sha256(a18_result) != payload["known_at_freeze"]["A18_result_sha256"]:
        raise ProtocolA19ValidationError("A19 bound A18 result drifted")
    files = {A19_JSON.as_posix(): _sha256(root / A19_JSON), A19_MD.as_posix(): _sha256(root / A19_MD)}
    bundle = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    effective = hashlib.sha256(json.dumps({"parent": parent["effective_protocol_chain_sha256"], "A19": bundle}, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A19_20260824",
        "decision": "exact_DOI_lineage_audit_may_run_once_without_PDF_supplement_payload_or_numeric_access",
        "parent_effective_protocol_chain_sha256": parent["effective_protocol_chain_sha256"],
        "amendment_a19_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "third_party_split_firewall_persists": True,
            "exact_one_DOI_link": True,
            "PDF_or_supplement_access_authorized": False,
            "payload_or_numeric_access_authorized": False,
            "source_count_increment": 0,
            "training_authorized": False,
        },
    }


def write_protocol_a19_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a19(root)
    (root / A19_RECEIPT).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "parent_effective_protocol_chain_sha256": result["parent_effective_protocol_chain_sha256"],
        "amendment_a19_bundle_sha256": result["amendment_a19_bundle_sha256"],
        "run_id": "STANFORD_FIRST_PARTY_DOI_LINEAGE_V2_1_A19_A1",
        "third_party_split_firewall_persists": True,
        "PDF_or_supplement_access_authorized": False,
        "payload_or_numeric_access_authorized": False,
        "source_count_increment": 0,
        "training_authorized": False,
    }
    (root / A19_MANIFEST).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result
