"""Validation and hashing for the A6 SDU identity correction."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a5 import validate_protocol_a5


PROTOCOL_DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A6_JSON = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A6_20260824.json"
A6_MARKDOWN = (
    PROTOCOL_DIRECTORY
    / "PROTOCOL_V2_1_AMENDMENT_A6_SDU_IDENTITY_CORRECTION_20260824.md"
)
A6_RECEIPT = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A6_RECEIPT.json"
A6_EFFECTIVE_MANIFEST = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_A6_EFFECTIVE_MANIFEST.json"


class ProtocolA6ValidationError(ValueError):
    """Raised when the forward SDU identity correction drifts."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_a6_payload(payload: Mapping[str, Any]) -> None:
    known = payload.get("known_at_freeze", {})
    if known.get("SDU_A1_execution_failure_known") is not True:
        raise ProtocolA6ValidationError("A6 must disclose SDU A1 failure")
    if known.get("SDU_A1_support_or_endpoint_counts_exist") is not False:
        raise ProtocolA6ValidationError("A6 cannot invent SDU A1 support")
    if known.get("SDU_identity_crosswalk_member_count") != 86:
        raise ProtocolA6ValidationError("A6 SDU member count drifted")
    if known.get("SDU_identity_crosswalk_unique_Battery_ID_count") != 86:
        raise ProtocolA6ValidationError("A6 one-to-one identity drifted")
    if known.get("SDU_filename_Battery_ID_mismatch_count") != 81:
        raise ProtocolA6ValidationError("A6 filename mismatch disclosure drifted")
    if known.get("SDU_capacity_cycle_or_L80_seen_during_identity_audit") is not False:
        raise ProtocolA6ValidationError("A6 identity audit crossed outcome boundary")
    if known.get("A5_model_prediction_seen") is not False:
        raise ProtocolA6ValidationError("A6 must precede A5 model predictions")

    identity = payload.get("SDU_identity_erratum", {})
    if identity.get("historical_A1_must_remain_failed") is not True:
        raise ProtocolA6ValidationError("A6 cannot erase SDU A1")
    if identity.get("historical_A1_retry_or_overwrite_allowed") is not False:
        raise ProtocolA6ValidationError("A6 cannot retry SDU A1")
    if identity.get("member_name_is_physical_Battery_ID") is not False:
        raise ProtocolA6ValidationError("A6 cannot restore filename identity")
    if identity.get("crosswalk_sha256") != (
        "737bb69c1d71872f201cb70e73df7d02b96e26a1a18ab8a151de534ecfd9124a"
    ):
        raise ProtocolA6ValidationError("A6 crosswalk hash drifted")
    if identity.get("crosswalk_is_outcome_free") is not True:
        raise ProtocolA6ValidationError("A6 crosswalk boundary drifted")

    attempt = payload.get("new_numeric_attempt", {})
    if attempt.get("run_id") != "SDU_INTERVAL_QUALIFICATION_V2_1_A6_A2":
        raise ProtocolA6ValidationError("A6 run ID drifted")
    if attempt.get("same_run_id_retry_allowed") is not False:
        raise ProtocolA6ValidationError("A6 run cannot retry")
    if attempt.get("all_86_members_required") is not True:
        raise ProtocolA6ValidationError("A6 cannot select SDU members")
    if attempt.get("endpoint_measurement_and_coordinate_rules_changed_from_A4") is not False:
        raise ProtocolA6ValidationError("A6 cannot change endpoint rules")
    for key, value in (
        ("primary_landmark", 100),
        ("primary_threshold_fraction", 0.8),
        ("minimum_reference_observations", 5),
        ("minimum_p100_at_risk_cells", 25),
        ("minimum_p100_interval_events", 25),
    ):
        if attempt.get(key) != value:
            raise ProtocolA6ValidationError(f"A6 scientific rule drifted: {key}")
    if attempt.get("support_threshold_lowering_allowed") is not False:
        raise ProtocolA6ValidationError("A6 cannot lower support threshold")
    if payload.get("training_authorized") is not False:
        raise ProtocolA6ValidationError("A6 cannot authorize training")
    if payload.get("holdout_scoring_authorized") is not False:
        raise ProtocolA6ValidationError("A6 cannot authorize scoring")


def validate_protocol_a6(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    a5 = validate_protocol_a5(root)
    payload = json.loads((root / A6_JSON).read_text(encoding="utf-8"))
    validate_a6_payload(payload)
    if payload.get("parent_effective_protocol_chain_sha256") != a5[
        "effective_protocol_chain_sha256"
    ]:
        raise ProtocolA6ValidationError("A6 parent chain mismatch")
    crosswalk = root / payload["SDU_identity_erratum"]["crosswalk_path"]
    if _sha256(crosswalk) != payload["SDU_identity_erratum"]["crosswalk_sha256"]:
        raise ProtocolA6ValidationError("A6 crosswalk bytes drifted")
    files = {
        A6_JSON.as_posix(): _sha256(root / A6_JSON),
        A6_MARKDOWN.as_posix(): _sha256(root / A6_MARKDOWN),
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    chain = {
        "parent_effective_protocol_chain_sha256": a5[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a6_bundle_sha256": bundle,
    }
    effective = hashlib.sha256(
        json.dumps(chain, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A6_20260824",
        "decision": "SDU_A6_new_identity_corrected_development_qualification_may_run_once_training_no_go",
        "parent_effective_protocol_chain_sha256": a5[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a6_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "SDU_A1_failure_preserved": True,
            "identity_crosswalk_outcome_free_and_one_to_one": True,
            "new_run_id_not_A1_retry": True,
            "endpoint_and_25_25_gate_unchanged": True,
            "post_failure_forward_correction_disclosed": True,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        },
    }


def write_protocol_a6_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a6(root)
    (root / A6_RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "chain": [
            {
                "stage": "A5_effective_parent",
                "sha256": result["parent_effective_protocol_chain_sha256"],
            },
            {
                "stage": "A6_SDU_identity_forward_correction",
                "sha256": result["amendment_a6_bundle_sha256"],
            },
        ],
        "SDU_A1_preserved": True,
        "SDU_A6_new_run_id": "SDU_INTERVAL_QUALIFICATION_V2_1_A6_A2",
        "training_authorized": False,
        "holdout_scoring_authorized": False,
    }
    (root / A6_EFFECTIVE_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
