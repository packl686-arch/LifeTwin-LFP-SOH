"""Validation and receipt writer for LifeTwin protocol V2.1/A21."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a20 import validate_protocol_a20


DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A21_JSON = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A21_STANFORD_STATIC_PICKLE_SCHEMA_20260824.json"
A21_MD = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A21_STANFORD_STATIC_PICKLE_SCHEMA_20260824.md"
A21_RECEIPT = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A21_RECEIPT.json"
A21_MANIFEST = DIRECTORY / "PROTOCOL_V2_1_A21_EFFECTIVE_MANIFEST.json"


class ProtocolA21ValidationError(ValueError):
    """Raised when the A21 static-access contract drifts."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_a21_payload(payload: Mapping[str, Any]) -> None:
    if payload.get("timing_class") != "post_A20_unresolved_186_to_181_lineage_pre_first_Stanford_181_member_payload_or_opcode_access_pre_numeric_semantic_access":
        raise ProtocolA21ValidationError("A21 timing drifted")
    known = payload.get("known_at_freeze", {})
    if known.get("A20_result_sha256") != "cefdd00f9f5f7f3443df0686803c5b7cbd7641863436b91c0694738a9e9762a3":
        raise ProtocolA21ValidationError("A21 A20-result binding drifted")
    if known.get("Stanford_181_payload_or_opcode_seen") is not False or known.get("Stanford_schema_numeric_endpoint_or_support_seen") is not False:
        raise ProtocolA21ValidationError("A21 prior-access disclosure drifted")
    contract = payload.get("static_audit_contract", {})
    expected_reads = {
        "revalidate exact A14 archive size and SHA256",
        "decode all 181 central-directory member paths inside restricted process for deterministic ordering without export",
        "decompress each Pickle payload as a stream and parse pickletools opcodes without executing reconstruction",
        "inspect opcode names string schema keys protocol and statically resolvable reconstruction-global names",
        "consume each stream to EOF to trigger ZIP CRC verification",
    }
    expected_outputs = {
        "member count completed count protocol counts and aggregate opcode-name counts",
        "documented schema-key union intersection and anonymous key-set-signature counts",
        "aggregate reconstruction-global names and member count with any global reference",
        "aggregate counts of REDUCE BUILD persistent extension object new-object and out-of-band buffer opcodes",
        "malformed trailing-byte CRC or static-safety failure counts without member identities",
        "whether all 181 streams share one documented key set and pass the frozen static safety gate",
    }
    expected_forbidden = {
        "execute pickle.load pickle.loads or any reconstruction callable",
        "interpret or output numeric opcode arguments arrays cycle coordinates capacities currents temperatures lifetimes endpoints or support counts",
        "output individual member paths identity tokens sizes CRCs schema variants or failure rows",
        "derive follow-up length L80 censoring at-risk events reference capacity or measurement comparability",
        "use BatteryLife train validation or test labels in ordering grouping selection or reporting",
        "split Stanford into more than one source family",
        "increment source count authorize training or score any holdout",
    }
    if set(contract.get("allowed_reads", [])) != expected_reads:
        raise ProtocolA21ValidationError("A21 allowed reads drifted")
    if set(contract.get("allowed_aggregate_outputs", [])) != expected_outputs:
        raise ProtocolA21ValidationError("A21 allowed outputs drifted")
    if set(contract.get("forbidden_reads_or_outputs", [])) != expected_forbidden:
        raise ProtocolA21ValidationError("A21 forbidden operations drifted")
    scalars = {
        "expected_Pickle_member_count": 181,
        "required_protocol": 4,
        "reconstruction_globals_allowed": False,
        "persistent_extension_object_newobject_or_out_of_band_opcodes_allowed": False,
        "unknown_documented_key_set_policy": "fail_closed_before_deserialization",
        "unlisted_reads_or_outputs_are_forbidden": True,
    }
    for key, expected in scalars.items():
        if contract.get(key) != expected:
            raise ProtocolA21ValidationError(f"A21 scalar drifted: {key}")
    rule = payload.get("post_audit_rule", {})
    if rule.get("third_party_split_firewall_persists") is not True or rule.get("Stanford_development_family_count_increment") != 0:
        raise ProtocolA21ValidationError("A21 post-audit rule drifted")
    for key in ("numeric_semantic_access_authorized", "training_authorized", "holdout_prediction_commitment_authorized", "holdout_scoring_authorized"):
        if payload.get(key) is not False:
            raise ProtocolA21ValidationError(f"A21 authorization drifted: {key}")


def validate_protocol_a21(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    parent = validate_protocol_a20(root)
    payload = json.loads((root / A21_JSON).read_text(encoding="utf-8"))
    validate_a21_payload(payload)
    if payload.get("parent_effective_protocol_chain_sha256") != parent["effective_protocol_chain_sha256"]:
        raise ProtocolA21ValidationError("A21 parent chain drifted")
    a20_result = root / "research/early_cycle_shift/q1_v2_outputs/stanford_external_html_lineage_v2_1_a20_a1/stanford_external_html_lineage_audit.json"
    if _sha256(a20_result) != payload["known_at_freeze"]["A20_result_sha256"]:
        raise ProtocolA21ValidationError("A21 bound A20 result drifted")
    archive = Path("D:/LFPData/_lifetwin_custody/STANFORD_181_PROCESSED_ACQUISITION_V2_1_A14_A1/Stanford_2.zip")
    if archive.stat().st_size != payload["known_at_freeze"]["A14_archive_size_bytes"]:
        raise ProtocolA21ValidationError("A21 archive size drifted")
    files = {A21_JSON.as_posix(): _sha256(root / A21_JSON), A21_MD.as_posix(): _sha256(root / A21_MD)}
    bundle = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    effective = hashlib.sha256(json.dumps({"parent": parent["effective_protocol_chain_sha256"], "A21": bundle}, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A21_20260824",
        "decision": "all_181_static_Pickle_streams_may_be_audited_once_without_deserialization_or_numeric_semantics",
        "parent_effective_protocol_chain_sha256": parent["effective_protocol_chain_sha256"],
        "amendment_a21_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "processed_selected_cohort_wording": True,
            "third_party_split_firewall_persists": True,
            "deserialization_authorized": False,
            "numeric_semantic_access_authorized": False,
            "source_count_increment": 0,
            "training_authorized": False,
        },
    }


def write_protocol_a21_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a21(root)
    (root / A21_RECEIPT).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "parent_effective_protocol_chain_sha256": result["parent_effective_protocol_chain_sha256"],
        "amendment_a21_bundle_sha256": result["amendment_a21_bundle_sha256"],
        "run_id": "STANFORD_STATIC_PICKLE_SCHEMA_V2_1_A21_A1",
        "deserialization_authorized": False,
        "numeric_semantic_access_authorized": False,
        "source_count_increment": 0,
        "training_authorized": False,
    }
    (root / A21_MANIFEST).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result
