from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a5 import validate_protocol_a5


PROTOCOL_DIR = Path("research/early_cycle_shift/q1_protocol_v2")
RULE_JSON = PROTOCOL_DIR / "MICHIGAN_INTERVAL_RECERTIFICATION_RULE_A5_20260824.json"
RULE_MARKDOWN = PROTOCOL_DIR / "MICHIGAN_INTERVAL_RECERTIFICATION_RULE_A5_20260824.md"
RECEIPT_JSON = PROTOCOL_DIR / "MICHIGAN_INTERVAL_RECERTIFICATION_RULE_A5_RECEIPT.json"


class MichiganA5RuleError(ValueError):
    """Raised when the Michigan A5 recertification rule drifts."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_michigan_a5_payload(payload: Mapping[str, Any]) -> None:
    if payload.get("role") != "development_only":
        raise MichiganA5RuleError("Michigan must remain development-only")
    timing = payload.get("timing_and_evidence", {})
    if timing.get("post_result_mechanical_recertification") is not True:
        raise MichiganA5RuleError("Michigan post-result timing hidden")
    if timing.get("prospective_performance_claim_allowed") is not False:
        raise MichiganA5RuleError("Michigan cannot become prospective evidence")
    inputs = payload.get("input_contract", {})
    if inputs.get("cell_count") != 40:
        raise MichiganA5RuleError("Michigan cell count drifted")
    if inputs.get("all_subgroups_one_source_family") is not True:
        raise MichiganA5RuleError("Michigan subgroups must remain one family")
    for descriptor in ("capacity_observations", "cell_qualification"):
        item = inputs.get(descriptor, {})
        if not item.get("path") or not item.get("sha256"):
            raise MichiganA5RuleError(f"Michigan input missing: {descriptor}")
    coordinate = payload.get("coordinate_and_measurement", {})
    for key in (
        "raw_Maccor_operation_count_claim_allowed",
        "sort_or_repair",
        "interpolate_or_extrapolate",
    ):
        if coordinate.get(key) is not False:
            raise MichiganA5RuleError(f"Michigan coordinate boundary drift: {key}")
    if payload.get("endpoint_variants") != [
        ["primary_80", 0.8, False],
        ["persistence_80", 0.8, True],
        ["threshold_79", 0.79, False],
        ["threshold_81", 0.81, False],
    ]:
        raise MichiganA5RuleError("Michigan endpoint variants drifted")
    gate = payload.get("scientific_gate", {})
    if gate.get("minimum_p100_at_risk_cells") != 25:
        raise MichiganA5RuleError("Michigan at-risk gate drifted")
    if gate.get("minimum_p100_interval_events") != 25:
        raise MichiganA5RuleError("Michigan event gate drifted")
    if gate.get("threshold_reduction_allowed") is not False:
        raise MichiganA5RuleError("Michigan threshold cannot be reduced")
    if payload.get("training_authorized") is not False:
        raise MichiganA5RuleError("Michigan recertification cannot authorize training")


def validate_michigan_a5_rule(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    a5 = validate_protocol_a5(root)
    payload = json.loads((root / RULE_JSON).read_text(encoding="utf-8"))
    validate_michigan_a5_payload(payload)
    if payload.get("effective_A5_protocol_chain_sha256") != a5[
        "effective_protocol_chain_sha256"
    ]:
        raise MichiganA5RuleError("Michigan A5 chain mismatch")
    for descriptor in ("capacity_observations", "cell_qualification"):
        item = payload["input_contract"][descriptor]
        if _sha256(root / item["path"]) != item["sha256"]:
            raise MichiganA5RuleError(f"Michigan input hash drift: {descriptor}")
    declared = payload.get("implementation_sha256", {})
    actual: dict[str, str] = {}
    for relative, expected in declared.items():
        actual[relative] = _sha256(root / relative)
        if actual[relative] != expected:
            raise MichiganA5RuleError(f"Michigan implementation drift: {relative}")
    files = {
        RULE_JSON.as_posix(): _sha256(root / RULE_JSON),
        RULE_MARKDOWN.as_posix(): _sha256(root / RULE_MARKDOWN),
        **actual,
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "decision": "Michigan_A5_interval_recertification_may_run_development_only",
        "rule_bundle_sha256": bundle,
        "files": files,
        "assertions": {
            "post_result_recertification_disclosed": True,
            "40_cells_one_family": True,
            "four_A5_endpoint_variants": True,
            "training_authorized": False,
        },
    }


def write_michigan_a5_rule_receipt(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    receipt = validate_michigan_a5_rule(root)
    (root / RECEIPT_JSON).write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return receipt
