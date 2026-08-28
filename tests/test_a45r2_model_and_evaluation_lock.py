from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from lifetwin.evaluation.interval_time_origin import (
    AbsoluteIntervalEndpoint,
    convert_absolute_endpoint,
)
from lifetwin.models.interval_discrete_time import discrete_time_observation_log_likelihood
from lifetwin.experiments.a45r2_model_and_evaluation_lock import (
    A45R2ProtocolError,
    validate_file,
    validate_protocol,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A45R2_MODEL_AND_EVALUATION_LOCK_20260826.json"
NOTICE = ROOT / "research/early_cycle_shift/q1_protocol_v2/A45R2_SUPERSESSION_NOTICE_20260826.json"


def _payload() -> dict[str, object]:
    return json.loads(PROTOCOL.read_text(encoding="utf-8"))


def test_a45r2_is_non_current_and_closes_the_review_gaps() -> None:
    result = validate_file(PROTOCOL)
    assert result["validation_status"] == "passed_engineering_contract_only"
    assert result["prefix_feature_count"] == 26
    assert result["outer_fold_count"] == 5
    assert result["inner_fold_count"] == 5
    assert result["interval_censoring_aware_ph"] is True
    assert result["direct_cross_source_average"] is False
    notice = json.loads(NOTICE.read_text(encoding="utf-8"))
    assert notice["scientific_evidence_increment"] == 0
    assert notice["superseding_protocol"].endswith("A45R2_MODEL_AND_EVALUATION_LOCK_20260826.json")


@pytest.mark.parametrize(
    "mutation",
    [
        lambda payload: payload["prefix_feature_contract"].update({"columns_in_order": []}),
        lambda payload: payload["nested_scoring_contract"].update({"outer_folds": 3}),
        lambda payload: payload["model_menu"]["interval_ph_full_likelihood"].update({"legacy_name_blocked": ""}),
        lambda payload: payload["inference_contract"].update({"bootstrap_replicates": 10}),
        lambda payload: payload["chemistry_and_aggregation_boundary"].update({"direct_cross_source_average": True}),
    ],
)
def test_a45r2_mutations_fail_closed(mutation) -> None:
    payload = _payload()
    mutation(payload)
    with pytest.raises(A45R2ProtocolError):
        validate_protocol(payload)


def test_discrete_interval_probability_sums_bin_event_mass() -> None:
    log_probability = discrete_time_observation_log_likelihood(
        [0.2, 0.3, 0.4],
        left_bin_index=0,
        right_bin_index=2,
        event=True,
        entry_bin_index=0,
    )
    assert math.exp(log_probability) == pytest.approx(
        0.2 + 0.8 * 0.3
    )


def test_remaining_coordinate_is_translation_invariant() -> None:
    base = AbsoluteIntervalEndpoint(
        task_id="synthetic_landmark",
        source_family_id="family",
        anonymous_cell_key="cell",
        endpoint_variant_id="primary",
        landmark_coordinate=100,
        censor_type="interval",
        absolute_left_bound=120,
        absolute_right_bound=130,
        time_scale="recorded",
        absolute_entry_bound=110,
    )
    translated = AbsoluteIntervalEndpoint(
        **{
            **base.__dict__,
            "landmark_coordinate": 1100,
            "absolute_left_bound": 1120,
            "absolute_right_bound": 1130,
            "absolute_entry_bound": 1110,
        }
    )
    first = convert_absolute_endpoint(base)
    second = convert_absolute_endpoint(translated)
    assert first.remaining_left_bound == second.remaining_left_bound == 20
    assert first.remaining_right_bound == second.remaining_right_bound == 30
    assert first.remaining_entry_bound == second.remaining_entry_bound == 10
