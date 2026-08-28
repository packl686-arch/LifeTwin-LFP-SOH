from __future__ import annotations

import copy
import json
import shutil
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a35_candidate import (
    A34_EFFECTIVE_MANIFEST,
    A35_CANDIDATE_JSON,
    A35_CANDIDATE_MD,
)
from lifetwin.experiments.q1_protocol_v2_a35r1_candidate import (
    A35R1_CANDIDATE_JSON,
    A35R1_CANDIDATE_MD,
    ENTRY_FIELDS,
    ProtocolA35R1CandidateValidationError,
    validate_a35r1_candidate_payload,
    validate_protocol_a35r1_candidate,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict[str, object]:
    return json.loads((ROOT / A35R1_CANDIDATE_JSON).read_text(encoding="utf-8"))


def _set_path(
    payload: dict[str, object], path: tuple[object, ...], value: object
) -> None:
    cursor: object = payload
    for part in path[:-1]:
        cursor = cursor[part]  # type: ignore[index]
    cursor[path[-1]] = value  # type: ignore[index]


def test_a35r1_candidate_validates_as_non_effective_forward_erratum() -> None:
    result = validate_protocol_a35r1_candidate(ROOT)
    assert result["validation_status"] == ("candidate_erratum_validated_not_effective")
    assert result["corrected_implementation_hashes_locked"] is False
    assert result["training_authorized"] is False
    assert result["holdout_access_or_scoring_authorized"] is False
    assert result["data_read_by_validator"] is False
    assert result["receipt_or_pointer_written_by_validator"] is False


def test_a35r1_validator_requires_only_protocol_candidate_evidence(
    tmp_path: Path,
) -> None:
    for relative_path in (
        A35_CANDIDATE_JSON,
        A35_CANDIDATE_MD,
        A35R1_CANDIDATE_JSON,
        A35R1_CANDIDATE_MD,
        A34_EFFECTIVE_MANIFEST,
    ):
        destination = tmp_path / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / relative_path, destination)

    result = validate_protocol_a35r1_candidate(tmp_path)
    assert result["validation_status"] == ("candidate_erratum_validated_not_effective")


@pytest.mark.parametrize(
    ("path", "mutated_value"),
    [
        (("status",), "effective"),
        (
            ("timing_and_predecessor_boundary", "A34_result_not_seen"),
            False,
        ),
        (
            (
                "timing_and_predecessor_boundary",
                "A34_effective_protocol_chain_sha256",
            ),
            "0" * 64,
        ),
        (
            (
                "timing_and_predecessor_boundary",
                "not_effective_until_A34_atomic_close_and_forward_receipt",
            ),
            False,
        ),
        (
            (
                "superseded_candidate_binding",
                "A35_original_candidate_status",
            ),
            "effective",
        ),
        (
            (
                "superseded_candidate_binding",
                "A35_original_candidate_may_be_made_effective_without_A35R1",
            ),
            True,
        ),
        (
            (
                "superseded_candidate_binding",
                "superseded_candidate_json_sha256",
            ),
            "0" * 64,
        ),
        (
            ("implementation_hash_boundary", "corrected_AFT_hash"),
            "premature_hash",
        ),
        (
            ("defect_and_correction", "exact_p100_entry_remaining_coordinate"),
            100,
        ),
        (
            (
                "defect_and_correction",
                "future_observations_used_to_confirm_delayed_entry_may_become_prediction_features",
            ),
            True,
        ),
        (
            ("required_endpoint_entry_fields",),
            ["entry_remaining_coordinate"],
        ),
        (
            (
                "entry_mode_contract",
                "exact_p100",
                "entry_remaining_coordinate",
            ),
            1,
        ),
        (
            (
                "entry_mode_contract",
                "sparse_two_sided_above",
                "entry_absolute_coordinate_rule",
            ),
            "landmark_coordinate",
        ),
        (
            (
                "time_origin_and_likelihood_contract",
                "event_conditional_probability",
            ),
            "S(L)-S(R)",
        ),
        (
            (
                "time_origin_and_likelihood_contract",
                "right_censor_conditional_probability",
            ),
            "S(C)",
        ),
        (
            (
                "time_origin_and_likelihood_contract",
                "unconditional_p100_likelihood_for_sparse_delayed_entry_forbidden",
            ),
            False,
        ),
        (
            (
                "training_and_scoring_implementation_requirements",
                "interval_AFT_training_must_accept_row_specific_entry",
            ),
            False,
        ),
        (
            (
                "training_and_scoring_implementation_requirements",
                "entry_or_inspection_gap_from_post_p100_may_be_used_as_prefix_prediction_feature",
            ),
            True,
        ),
        (
            (
                "training_and_scoring_implementation_requirements",
                "training_authorized_under_A35R1",
            ),
            True,
        ),
        (
            (
                "inspection_and_coarsening_contract",
                "assumption_is_empirically_proven_by_A35R1",
            ),
            True,
        ),
        (
            (
                "inspection_and_coarsening_contract",
                "planned_vs_realized_schedule_audit_required_before_model_interpretation",
            ),
            False,
        ),
        (
            (
                "inspection_and_coarsening_contract",
                "realized_post_p100_schedule_or_interval_width_used_as_prediction_feature",
            ),
            True,
        ),
        (
            (
                "candidate_only_boundary",
                "training_or_prediction_commitment_or_holdout_scoring_authorized",
            ),
            True,
        ),
    ],
)
def test_a35r1_mutations_fail_closed(
    path: tuple[object, ...], mutated_value: object
) -> None:
    payload = copy.deepcopy(_payload())
    _set_path(payload, path, mutated_value)
    with pytest.raises(ProtocolA35R1CandidateValidationError):
        validate_a35r1_candidate_payload(payload)


def test_a35r1_rejects_extra_permission() -> None:
    payload = copy.deepcopy(_payload())
    payload["candidate_only_boundary"]["source_access_allowed"] = True
    with pytest.raises(ProtocolA35R1CandidateValidationError):
        validate_a35r1_candidate_payload(payload)


def test_entry_fields_and_entry_modes_are_complete() -> None:
    payload = _payload()
    assert payload["required_endpoint_entry_fields"] == list(ENTRY_FIELDS)
    exact = payload["entry_mode_contract"]["exact_p100"]
    sparse = payload["entry_mode_contract"]["sparse_two_sided_above"]
    assert exact["entry_absolute_coordinate"] == 100
    assert exact["entry_remaining_coordinate"] == 0
    assert exact["left_risk_confirmation_anchor_coordinate"] == 100
    assert exact["right_risk_confirmation_anchor_coordinate"] == 100
    assert sparse["entry_absolute_coordinate_rule"] == (
        "right_risk_confirmation_anchor_coordinate"
    )
    assert sparse["entry_remaining_coordinate_rule"] == (
        "right_risk_confirmation_anchor_coordinate_minus_100"
    )


def test_conditional_likelihood_differs_from_unconditional_when_entry_is_delayed() -> (
    None
):
    survival_entry = 0.8
    survival_left = 0.6
    survival_right = 0.4
    survival_censor = 0.5
    conditional_event = (survival_left - survival_right) / survival_entry
    unconditional_event = survival_left - survival_right
    conditional_censor = survival_censor / survival_entry

    assert conditional_event == pytest.approx(0.25)
    assert unconditional_event == pytest.approx(0.20)
    assert conditional_event != pytest.approx(unconditional_event)
    assert conditional_censor == pytest.approx(0.625)
    assert (survival_left - survival_right) / 1.0 == pytest.approx(unconditional_event)


def test_inspection_contract_is_assumption_not_result() -> None:
    payload = _payload()
    contract = payload["inspection_and_coarsening_contract"]
    assert contract["assumption_is_empirically_proven_by_A35R1"] is False
    assert contract[
        "planned_vs_realized_schedule_audit_required_before_model_interpretation"
    ]
    assert contract[
        "common_inspection_schedule_coarsening_sensitivity_must_be_frozen_before_model_results"
    ]
    assert (
        contract[
            "realized_post_p100_schedule_or_interval_width_used_as_prediction_feature"
        ]
        is False
    )
