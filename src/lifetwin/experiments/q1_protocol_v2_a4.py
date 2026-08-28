from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Mapping

from jsonschema import Draft202012Validator

from lifetwin.experiments.q1_protocol_v2 import (
    validate_amendment_a1,
    validate_amendment_a2,
    validate_amendment_a3,
    validate_protocol_bundle,
)
from lifetwin.experiments.q1_survival_evaluation_lock import (
    validate_survival_evaluation_lock,
)


PROTOCOL_DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A4_JSON = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A4_20260823.json"
A4_MARKDOWN = (
    PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A4_INTERVAL_L80_20260823.md"
)
SOURCE_CUTOFF = PROTOCOL_DIRECTORY / "SOURCE_SEARCH_CUTOFF_V2_1_A4_20260823.csv"
ENDPOINT_SCHEMA = (
    PROTOCOL_DIRECTORY / "INTERVAL_L80_ENDPOINT_SCHEMA_V2_1_A4_20260823.json"
)
CLAIM_LADDER = PROTOCOL_DIRECTORY / "CLAIM_LADDER_V2_1_A4_20260823.md"
TRANSPORT_SPEC = (
    PROTOCOL_DIRECTORY / "TRANSPORT_ESTIMAND_AND_SENSITIVITY_SPEC_V2_0_20260823.md"
)
EFFECTIVE_MANIFEST = (
    PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_A4_EFFECTIVE_MANIFEST.json"
)
A4_RECEIPT = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A4_RECEIPT.json"


class ProtocolA4ValidationError(ValueError):
    """Raised when the A4 endpoint/search amendment is inconsistent."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_source_cutoff(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        raise ProtocolA4ValidationError("source-search cutoff is empty")
    identities = [row["source_family_id"] for row in rows]
    if len(set(identities)) != len(identities):
        raise ProtocolA4ValidationError("source-search cutoff contains duplicate families")
    return rows


def validate_interval_endpoint_row(
    workspace_root: Path, row: Mapping[str, Any]
) -> None:
    schema = json.loads((workspace_root.resolve() / ENDPOINT_SCHEMA).read_text())
    Draft202012Validator(schema).validate(dict(row))
    reference = float(row["reference_capacity"])
    threshold = float(row["threshold_capacity"])
    if not math.isclose(threshold, 0.8 * reference, rel_tol=1e-10, abs_tol=1e-12):
        raise ProtocolA4ValidationError("threshold_capacity must equal 0.8 reference")
    landmark = float(row["landmark_coordinate"])
    left = float(row["left_bound_coordinate"])
    if left < landmark:
        raise ProtocolA4ValidationError("left bound precedes the landmark")
    if row["censor_type"] == "interval":
        right = float(row["right_bound_coordinate"])
        if not right > left:
            raise ProtocolA4ValidationError("interval right bound must exceed left")
        width = float(row["event_interval_width"])
        if not math.isclose(width, right - left, rel_tol=1e-10, abs_tol=1e-12):
            raise ProtocolA4ValidationError("event interval width is inconsistent")
    elif row["censor_type"] == "right":
        if row["right_bound_coordinate"] is not None:
            raise ProtocolA4ValidationError("right-censored row cannot have right bound")
        if row.get("event_interval_width") is not None:
            raise ProtocolA4ValidationError("right-censored row cannot have event width")


def validate_protocol_a4(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    protocol_dir = root / PROTOCOL_DIRECTORY
    base = validate_protocol_bundle(protocol_dir)
    a1 = validate_amendment_a1(protocol_dir)
    a2 = validate_amendment_a2(protocol_dir)
    a3 = validate_amendment_a3(protocol_dir)
    survival_lock = validate_survival_evaluation_lock(root)
    payload = json.loads((root / A4_JSON).read_text(encoding="utf-8"))

    expected_parent = {
        "base_protocol_bundle_sha256": base["bundle_sha256"],
        "amendment_a1_bundle_sha256": a1["amendment_bundle_sha256"],
        "amendment_a2_bundle_sha256": a2["amendment_a2_bundle_sha256"],
        "amendment_a3_bundle_sha256": a3["amendment_a3_bundle_sha256"],
        "survival_v2_exact_event_lock_bundle_sha256": survival_lock[
            "bundle_sha256"
        ],
        "transport_spec_sha256": _sha256(root / TRANSPORT_SPEC),
    }
    if payload.get("parent_chain") != expected_parent:
        raise ProtocolA4ValidationError("A4 parent chain does not match frozen evidence")
    known = payload.get("known_at_amendment", {})
    for key in (
        "xjtu_download_in_progress_numeric_members_unopened",
        "sdu_download_in_progress_numeric_members_unopened",
    ):
        if known.get(key) is not True:
            raise ProtocolA4ValidationError(f"missing pre-numeric disclosure: {key}")
    if known.get("v2_model_predictions_seen") is not False:
        raise ProtocolA4ValidationError("A4 must precede V2 predictions")
    estimand = payload.get("primary_estimand", {})
    if estimand.get("interval_event_likelihood") != "S(left_bound)-S(right_bound)":
        raise ProtocolA4ValidationError("interval event likelihood changed")
    if estimand.get("right_censor_likelihood") != "S(left_bound)":
        raise ProtocolA4ValidationError("right-censor likelihood changed")
    tongji = payload.get("tongji_naming", {})
    if tongji.get("canonical_role") != (
        "process_sealed_internal_holdout_with_aggregate_qualification_exposure"
    ):
        raise ProtocolA4ValidationError("Tongji canonical role is not conservative")
    if any(tongji.get(key) is not False for key in ("external", "blinded")):
        raise ProtocolA4ValidationError("Tongji cannot be external or blinded")
    effects = payload.get("effects", {})
    if effects.get("training_authorized_now") is not False:
        raise ProtocolA4ValidationError("A4 cannot authorize training")
    if effects.get("holdout_scoring_authorized_now") is not False:
        raise ProtocolA4ValidationError("A4 cannot authorize holdout scoring")

    rows = _read_source_cutoff(root / SOURCE_CUTOFF)
    attempted = sorted(
        int(row["prospective_attempt_number"])
        for row in rows
        if row["prospective_attempt_number"]
    )
    if attempted != list(range(1, 9)):
        raise ProtocolA4ValidationError("prospective attempts must be exactly 1 through 8")
    remaining = [
        row
        for row in rows
        if row["remaining_numeric_order"]
    ]
    remaining.sort(key=lambda row: int(row["remaining_numeric_order"]))
    actual_order = [
        (
            "STANFORD_FORMATION_NMC_full_representation"
            if row["source_family_id"] == "STANFORD_FORMATION_NMC"
            else row["source_family_id"]
        )
        for row in remaining
    ]
    expected_order = payload["source_search_cutoff"][
        "fixed_remaining_numeric_qualification_order"
    ]
    if actual_order != expected_order:
        raise ProtocolA4ValidationError("remaining numeric qualification order drifted")
    tongji_rows = [
        row for row in rows if row["source_family_id"] == "TONGJI_COMMERCIAL_18650"
    ]
    if len(tongji_rows) != 1 or "aggregate_qualification_exposure" not in tongji_rows[0][
        "frozen_role"
    ]:
        raise ProtocolA4ValidationError("Tongji source-cutoff row is overstated")

    schema = json.loads((root / ENDPOINT_SCHEMA).read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    a4_files = [A4_JSON, A4_MARKDOWN, SOURCE_CUTOFF, ENDPOINT_SCHEMA, CLAIM_LADDER]
    file_hashes = {path.as_posix(): _sha256(root / path) for path in a4_files}
    canonical = json.dumps(
        file_hashes, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    a4_bundle = hashlib.sha256(canonical).hexdigest()
    effective_chain = {
        **expected_parent,
        "amendment_a4_bundle_sha256": a4_bundle,
    }
    effective_payload = json.dumps(
        effective_chain, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A4_20260823",
        "decision": "effective_interval_endpoint_locked_training_and_holdout_no_go",
        "amendment_a4_bundle_sha256": a4_bundle,
        "effective_protocol_chain_sha256": hashlib.sha256(
            effective_payload
        ).hexdigest(),
        "parent_chain": expected_parent,
        "files": file_hashes,
        "source_registry_family_count": len(rows),
        "prospective_attempt_limit": 8,
        "legacy_qualified_counts": {"development": 3, "internal_holdout": 1},
        "a4_interval_recertified_counts_at_freeze": {
            "development": 0,
            "process_sealed_internal_holdout": 0,
        },
        "assertions": {
            "interval_censoring_primary": True,
            "operational_first_recorded_secondary_only": True,
            "source_search_closed": True,
            "ipcw_source_shift_sensitivities_frozen": True,
            "tongji_aggregate_exposure_disclosed": True,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        },
    }


def write_protocol_a4_receipts(workspace_root: Path) -> dict[str, Any]:
    result = validate_protocol_a4(workspace_root)
    root = workspace_root.resolve()
    (root / A4_RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result[
            "effective_protocol_chain_sha256"
        ],
        "chain": [
            {"stage": "base", "sha256": result["parent_chain"]["base_protocol_bundle_sha256"]},
            {"stage": "A1", "sha256": result["parent_chain"]["amendment_a1_bundle_sha256"]},
            {"stage": "A2", "sha256": result["parent_chain"]["amendment_a2_bundle_sha256"]},
            {"stage": "A3", "sha256": result["parent_chain"]["amendment_a3_bundle_sha256"]},
            {"stage": "exact_event_implementation_lock_historical_sensitivity", "sha256": result["parent_chain"]["survival_v2_exact_event_lock_bundle_sha256"]},
            {"stage": "transport_estimand_spec", "sha256": result["parent_chain"]["transport_spec_sha256"]},
            {"stage": "A4_interval_endpoint_and_search_cutoff", "sha256": result["amendment_a4_bundle_sha256"]},
        ],
        "current_primary_estimand": "latent_physical_L80_interval_censored_on_predeclared_source_coordinate",
        "current_source_gate": "0_interval_recertified_development_plus_0_interval_recertified_internal_holdout_at_A4_freeze",
        "training_authorized": False,
        "holdout_scoring_authorized": False,
    }
    (root / EFFECTIVE_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
