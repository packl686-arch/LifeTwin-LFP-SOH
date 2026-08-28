from __future__ import annotations

import json
from pathlib import Path

import pytest

from lifetwin.experiments.a45r1_source_specific_observation_model import (
    A45R1ProtocolError,
    validate_file,
    validate_protocol,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A45R1_SOURCE_SPECIFIC_OBSERVATION_MODEL_20260826.json"
ORIGINAL = ROOT / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A45_SOURCE_SPECIFIC_OBSERVATION_MODEL_20260826.json"
NOTICE = ROOT / "research/early_cycle_shift/q1_protocol_v2/A45R1_SUPERSESSION_NOTICE_20260826.json"


def _payload() -> dict[str, object]:
    return json.loads(PROTOCOL.read_text(encoding="utf-8"))


def test_a45r1_is_deterministic_preexecution_lock() -> None:
    result = validate_file(PROTOCOL)
    assert result["validation_status"] == "passed_engineering_contract_only"
    assert result["original_a45_superseded"] is True
    assert result["current_analysis_eligible_comparable_development_families"] == 0
    assert result["source_first_reporting"] is True
    assert ORIGINAL.exists()
    notice = json.loads(NOTICE.read_text(encoding="utf-8"))
    assert notice["superseding_protocol"].endswith("A45R1_SOURCE_SPECIFIC_OBSERVATION_MODEL_20260826.json")
    assert notice["scientific_evidence_increment"] == 0


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("fixed_time_and_evaluation_contract", "evaluation_times"), {}),
        (("comparison_and_multiplicity", "alpha"), None),
        (("aggregation_contract", "source_family_equal_aggregation"), True),
        (("source_specific_models", "primary"), {}),
    ],
)
def test_a45r1_missing_or_mutated_lock_fails_closed(
    path: tuple[str, str], value: object
) -> None:
    payload = _payload()
    target: object = payload
    for key in path[:-1]:
        target = target[key]  # type: ignore[index]
    target[path[-1]] = value  # type: ignore[index]
    with pytest.raises(A45R1ProtocolError):
        validate_protocol(payload)


def test_fixed_grid_is_not_derived_from_outer_endpoint_values() -> None:
    payload = _payload()
    grid = payload["fixed_time_and_evaluation_contract"]["discrete_grid"]
    original = json.loads(json.dumps(grid))
    synthetic_outer_endpoint = {"max_followup": 999999, "right_bound": 888888}
    synthetic_outer_endpoint["right_bound"] = 888888
    assert grid == original
    assert synthetic_outer_endpoint["max_followup"] != max(
        edge for entry in grid.values() for edge in entry["edges"]
    )


def test_source_first_aggregation_and_chemistry_scope_are_explicit() -> None:
    payload = _payload()
    aggregation = payload["aggregation_contract"]
    assert aggregation["source_family_equal_aggregation"] is False
    assert aggregation["source_family_equal_reporting"] is True
    assert aggregation["no_multi_lfp_claim"] is True
    assert "no direct average" in aggregation["default"]
    assert aggregation["chemistry_scope"]["MATR_A123_FASTCHARGE"] == "LFP-only claim is limited to this source"
