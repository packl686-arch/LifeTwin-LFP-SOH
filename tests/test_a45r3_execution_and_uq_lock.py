from __future__ import annotations

import json
from pathlib import Path

import pytest

from lifetwin.experiments.a45r3_execution_and_uq_lock import (
    A45R3ProtocolError,
    validate_file,
    validate_protocol,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A45R3_EXECUTION_AND_UQ_LOCK_20260826.json"
NOTICE = ROOT / "research/early_cycle_shift/q1_protocol_v2/A45R3_SUPERSESSION_NOTICE_20260826.json"


def _payload() -> dict[str, object]:
    return json.loads(PROTOCOL.read_text(encoding="utf-8"))


def test_a45r3_validates_as_non_current_and_hash_bound() -> None:
    result = validate_file(PROTOCOL)
    assert result["validation_status"] == "passed_engineering_contract_only"
    assert result["feature_dimension"] == 30
    assert result["fold_algorithm"] == "hash_sort_round_robin_v1"
    assert result["primary_bootstrap_cluster_precedence"][0] == "campaign_id"
    notice = json.loads(NOTICE.read_text(encoding="utf-8"))
    assert notice["scientific_evidence_increment"] == 0


@pytest.mark.parametrize(
    "mutation",
    [
        lambda payload: payload["fold_and_selection_lock"].update({"algorithm_name": "modulo_only"}),
        lambda payload: payload["time_and_grid_lock"].update({"grid_sha256": "0" * 64}),
        lambda payload: payload["uncertainty_and_selective_prediction_lock"].update({"seed_count": 7}),
        lambda payload: payload["ipcw_and_inference_lock"].update({"positivity_threshold": 0.01}),
        lambda payload: payload["dimension_and_power_lock"].update({"fixed_fallback_features": []}),
    ],
)
def test_a45r3_mutations_fail_closed(mutation) -> None:
    payload = _payload()
    mutation(payload)
    with pytest.raises(A45R3ProtocolError):
        validate_protocol(payload)
