from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a4 import validate_protocol_a4


PROTOCOL_DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A5_JSON = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A5_20260824.json"
A5_MARKDOWN = (
    PROTOCOL_DIRECTORY
    / "PROTOCOL_V2_1_AMENDMENT_A5_CUSTODY_AND_ENDPOINT_SENSITIVITY_20260824.md"
)
A5_RECEIPT = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A5_RECEIPT.json"
A5_EFFECTIVE_MANIFEST = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_A5_EFFECTIVE_MANIFEST.json"


class ProtocolA5ValidationError(ValueError):
    """Raised when the A5 custody/endpoint erratum drifts."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_a5_payload(payload: Mapping[str, Any]) -> None:
    known = payload.get("known_at_freeze", {})
    if known.get("xjtu_a4_a1_in_progress") is not True:
        raise ProtocolA5ValidationError("A5 must disclose in-progress XJTU A1")
    if known.get("xjtu_a4_a1_aggregate_result_seen") is not False:
        raise ProtocolA5ValidationError("A5 must precede XJTU aggregate result")
    if known.get("xjtu_individual_capacity_or_L80_seen_by_primary_path") is not False:
        raise ProtocolA5ValidationError("A5 primary path outcome boundary drifted")
    if known.get("V2_model_prediction_seen") is not False:
        raise ProtocolA5ValidationError("A5 must precede V2 prediction")

    cohort = payload.get("xjtu_cohort_erratum", {})
    if cohort.get("original_physical_cohort_count") != 55:
        raise ProtocolA5ValidationError("XJTU original cohort drifted")
    if cohort.get("primary_intent_to_evaluate_count") != 55:
        raise ProtocolA5ValidationError("XJTU primary must be 55-cell ITT")
    if cohort.get("exclusion_sensitivity_count") != 54:
        raise ProtocolA5ValidationError("XJTU exclusion sensitivity drifted")
    if cohort.get("primary_member_included") is not True:
        raise ProtocolA5ValidationError("proxy-exposed member must remain in primary")
    if cohort.get("exclusion_sensitivity_is_primary") is not False:
        raise ProtocolA5ValidationError("54-cell sensitivity cannot become primary")
    if cohort.get("external_blinded_or_untouched_claim_allowed") is not False:
        raise ProtocolA5ValidationError("XJTU cannot be external/blinded/untouched")

    endpoint = payload.get("event_definition", {})
    if endpoint.get("primary", {}).get("threshold_fraction") != 0.8:
        raise ProtocolA5ValidationError("A5 primary threshold drifted")
    persistence = endpoint.get("persistence_confirmed_sensitivity", {})
    if persistence.get("threshold_fraction") != 0.8:
        raise ProtocolA5ValidationError("A5 persistence threshold drifted")
    if persistence.get("select_sensitivity_if_more_favorable") is not False:
        raise ProtocolA5ValidationError("A5 cannot select favorable sensitivity")
    bands = endpoint.get("threshold_band_sensitivities", [])
    if [item.get("threshold_fraction") for item in bands] != [0.79, 0.81]:
        raise ProtocolA5ValidationError("A5 threshold band drifted")

    vocabulary = payload.get("status_vocabulary_erratum", {})
    if vocabulary.get("future_outputs_use_ambiguous_top_level_status") is not False:
        raise ProtocolA5ValidationError("A5 ambiguous top-level status reopened")
    if vocabulary.get("computation_success_value") != "completed":
        raise ProtocolA5ValidationError("A5 computation vocabulary drifted")

    reporting = payload.get("V1_and_A4_reporting_separation", {})
    if reporting.get("V1_negative_results_must_remain") is not True:
        raise ProtocolA5ValidationError("A5 cannot erase V1 negative results")
    if reporting.get("A4_model_performance_numbers_currently_allowed") is not False:
        raise ProtocolA5ValidationError("A5 cannot invent A4 performance")
    if reporting.get("V1_robustness_may_rescue_H1_or_H2") is not False:
        raise ProtocolA5ValidationError("A5 cannot let robustness rescue V1")

    sdu = payload.get("sdu_identity_audit", {})
    if sdu.get("same_run_id_retry_allowed") is not False:
        raise ProtocolA5ValidationError("SDU A1 retry cannot be reopened")
    if sdu.get("capacity_current_voltage_cycle_or_L80_access_allowed") is not False:
        raise ProtocolA5ValidationError("SDU identity audit crossed outcome boundary")
    if sdu.get("minimum_25_25_gate_may_be_lowered") is not False:
        raise ProtocolA5ValidationError("SDU 25/25 gate cannot be lowered")
    if payload.get("training_authorized") is not False:
        raise ProtocolA5ValidationError("A5 cannot authorize training")
    if payload.get("holdout_scoring_authorized") is not False:
        raise ProtocolA5ValidationError("A5 cannot authorize scoring")


def validate_protocol_a5(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    a4 = validate_protocol_a4(root)
    payload = json.loads((root / A5_JSON).read_text(encoding="utf-8"))
    validate_a5_payload(payload)
    if payload.get("parent_effective_protocol_chain_sha256") != a4[
        "effective_protocol_chain_sha256"
    ]:
        raise ProtocolA5ValidationError("A5 parent effective chain mismatch")
    files = {
        A5_JSON.as_posix(): _sha256(root / A5_JSON),
        A5_MARKDOWN.as_posix(): _sha256(root / A5_MARKDOWN),
    }
    canonical = json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    bundle = hashlib.sha256(canonical).hexdigest()
    chain = {
        "parent_effective_protocol_chain_sha256": a4[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a5_bundle_sha256": bundle,
    }
    effective = hashlib.sha256(
        json.dumps(chain, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A5_20260824",
        "decision": "effective_55_cell_itt_and_endpoint_sensitivities_locked_training_no_go",
        "parent_effective_protocol_chain_sha256": a4[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a5_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "xjtu_55_cell_itt_primary": True,
            "xjtu_54_cell_exclusion_sensitivity": True,
            "xjtu_aggregate_unseen_at_freeze": True,
            "persistence_and_79_81_sensitivities_frozen": True,
            "status_vocabulary_separated": True,
            "V1_negative_A4_no_results_separated": True,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        },
    }


def write_protocol_a5_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a5(root)
    (root / A5_RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result[
            "effective_protocol_chain_sha256"
        ],
        "chain": [
            {
                "stage": "A4_effective_parent",
                "sha256": result["parent_effective_protocol_chain_sha256"],
            },
            {
                "stage": "A5_custody_endpoint_sensitivity_erratum",
                "sha256": result["amendment_a5_bundle_sha256"],
            },
        ],
        "current_xjtu_primary_cohort": "55_cell_intent_to_evaluate",
        "current_xjtu_sensitivity_cohort": "54_cell_proxy_exclusion",
        "training_authorized": False,
        "holdout_scoring_authorized": False,
    }
    (root / A5_EFFECTIVE_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return result
