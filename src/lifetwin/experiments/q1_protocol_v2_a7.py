"""Validation and hashing for the A7 p100 risk-set correction."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a6 import validate_protocol_a6


PROTOCOL_DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A7_JSON = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A7_20260824.json"
A7_MARKDOWN = (
    PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A7_LANDMARK_RISK_20260824.md"
)
A7_RECEIPT = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A7_RECEIPT.json"
A7_EFFECTIVE_MANIFEST = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_A7_EFFECTIVE_MANIFEST.json"


class ProtocolA7ValidationError(ValueError):
    """Raised when the forward landmark-risk correction drifts."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_a7_payload(payload: Mapping[str, Any]) -> None:
    known = payload.get("known_at_freeze", {})
    if known.get("current_countable_interval_development_families") != 2:
        raise ProtocolA7ValidationError("A7 must disclose the 2+0 current gate")
    if known.get("ISU_A6_primary_crossing_landmark_ambiguous") != 1:
        raise ProtocolA7ValidationError("A7 ISU ambiguity disclosure drifted")
    if known.get("A6_model_predictions_seen") is not False:
        raise ProtocolA7ValidationError("A7 must precede A6 model predictions")
    estimand = payload.get("estimand_wording", {})
    if estimand.get("latent_physical_L80_equivalence_claim_allowed") is not False:
        raise ProtocolA7ValidationError("A7 cannot claim latent physical L80 equivalence")
    risk = payload.get("p100_risk_set_correction", {})
    if risk.get("primary_landmark") != 100:
        raise ProtocolA7ValidationError("A7 landmark drifted")
    if risk.get("crossing_landmark_action") != (
        "exclude_from_conditional_p100_risk_set_as_landmark_risk_ambiguous"
    ):
        raise ProtocolA7ValidationError("A7 ambiguity action drifted")
    if risk.get("required_invariant") != (
        "no retained p100 interval event may satisfy L < 100 < R"
    ):
        raise ProtocolA7ValidationError("A7 crossing invariant drifted")
    if risk.get("future_observations_allowed_for_features") is not False:
        raise ProtocolA7ValidationError("A7 cannot leak future observations into features")
    transform = payload.get("ISU_forward_transform", {})
    if transform.get("run_id") != "ISU_INTERVAL_RECERTIFICATION_A7_A1":
        raise ProtocolA7ValidationError("A7 ISU run ID drifted")
    if transform.get("raw_archives_may_be_reopened") is not False:
        raise ProtocolA7ValidationError("A7 transform cannot reopen ISU raw archives")
    if transform.get("all_251_records_required") is not True:
        raise ProtocolA7ValidationError("A7 cannot select ISU rows")
    if transform.get("same_run_id_retry_allowed") is not False:
        raise ProtocolA7ValidationError("A7 run cannot retry")
    for key, value in (
        ("minimum_p100_at_risk_cells", 25),
        ("minimum_p100_interval_events", 25),
    ):
        if transform.get(key) != value:
            raise ProtocolA7ValidationError(f"A7 support rule drifted: {key}")
    if payload.get("training_authorized") is not False:
        raise ProtocolA7ValidationError("A7 cannot authorize training")
    if payload.get("holdout_scoring_authorized") is not False:
        raise ProtocolA7ValidationError("A7 cannot authorize scoring")


def validate_protocol_a7(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    a6 = validate_protocol_a6(root)
    payload = json.loads((root / A7_JSON).read_text(encoding="utf-8"))
    validate_a7_payload(payload)
    if payload.get("parent_effective_protocol_chain_sha256") != a6[
        "effective_protocol_chain_sha256"
    ]:
        raise ProtocolA7ValidationError("A7 parent chain mismatch")
    endpoint_path = root / payload["ISU_forward_transform"]["input_path"]
    if _sha256(endpoint_path) != payload["ISU_forward_transform"]["input_sha256"]:
        raise ProtocolA7ValidationError("A7 ISU input hash drifted")
    files = {
        A7_JSON.as_posix(): _sha256(root / A7_JSON),
        A7_MARKDOWN.as_posix(): _sha256(root / A7_MARKDOWN),
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    chain = {
        "parent_effective_protocol_chain_sha256": a6[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a7_bundle_sha256": bundle,
    }
    effective = hashlib.sha256(
        json.dumps(chain, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A7_20260824",
        "decision": "ISU_A7_forward_landmark_risk_transform_may_run_once_training_no_go",
        "parent_effective_protocol_chain_sha256": a6[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a7_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "post_result_timing_disclosed": True,
            "observation_defined_estimand": True,
            "crossing_landmark_excluded": True,
            "future_features_forbidden": True,
            "A6_history_preserved": True,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        },
    }


def write_protocol_a7_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a7(root)
    (root / A7_RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "chain": [
            {
                "stage": "A6_effective_parent",
                "sha256": result["parent_effective_protocol_chain_sha256"],
            },
            {
                "stage": "A7_landmark_risk_and_estimand_forward_correction",
                "sha256": result["amendment_a7_bundle_sha256"],
            },
        ],
        "A6_history_preserved": True,
        "ISU_A7_run_id": "ISU_INTERVAL_RECERTIFICATION_A7_A1",
        "training_authorized": False,
        "holdout_scoring_authorized": False,
    }
    (root / A7_EFFECTIVE_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result

