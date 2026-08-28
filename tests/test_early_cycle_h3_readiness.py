from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from lifetwin.data.integrity import canonical_json_sha256


WORKSPACE = Path(__file__).resolve().parents[1]
RESEARCH = WORKSPACE / "research" / "early_cycle_shift"


def _gate() -> dict[str, object]:
    return json.loads(
        (RESEARCH / "H3_READINESS_GATE_V0.json").read_text(encoding="utf-8")
    )


def test_h3_gate_is_content_valid_and_fails_closed() -> None:
    gate = _gate()
    payload = dict(gate)
    content_hash = payload.pop("gate_content_sha256")

    assert canonical_json_sha256(payload) == content_hash
    assert gate["status"] == "blocked_no_role_locked_few_shot_target"
    assert gate["current_role_inventory"]["role_locked_few_shot_target_count"] == 0
    assert gate["tongji_policy"]["few_shot_use_allowed"] is False
    assert gate["sample_grid_state"]["candidate_sample_sizes_frozen"] is False
    assert gate["gate_validation_authorizes_any_execution"] is False
    assert not any(gate["execution_state"].values())


def test_h3_gate_matches_current_source_family_roles() -> None:
    gate = _gate()
    roles = pd.read_csv(RESEARCH / "SOURCE_FAMILY_ROLE_LOCK_V1.csv")
    observed = dict(zip(roles["source_family_id"], roles["project_role"]))

    assert observed["MATR_A123_FASTCHARGE"] == "development"
    assert observed["UCONN_ISU_ILCC_AGING"] == "development"
    assert observed["TONGJI_COMMERCIAL_18650"] == (
        "process_sealed_same_path_holdout"
    )
    assert gate["current_role_inventory"] == {
        "MATR_A123_FASTCHARGE": "development_family",
        "UCONN_ISU_ILCC_AGING": "development_family",
        "TONGJI_COMMERCIAL_18650": "process_sealed_same_path_holdout",
        "role_locked_few_shot_target_count": 0,
    }
