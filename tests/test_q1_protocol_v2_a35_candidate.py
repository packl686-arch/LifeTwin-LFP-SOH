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
    INPUT_PLAN_JSON,
    INPUT_PLAN_MD,
    PURE_KERNEL,
    ProtocolA35CandidateValidationError,
    SOURCE_ORDER,
    validate_a35_candidate_payload,
    validate_protocol_a35_candidate,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict[str, object]:
    return json.loads((ROOT / A35_CANDIDATE_JSON).read_text(encoding="utf-8"))


def _set_path(
    payload: dict[str, object], path: tuple[object, ...], value: object
) -> None:
    cursor: object = payload
    for part in path[:-1]:
        if isinstance(part, int):
            cursor = cursor[part]  # type: ignore[index]
        else:
            cursor = cursor[part]  # type: ignore[index]
    last = path[-1]
    if isinstance(last, int):
        cursor[last] = value  # type: ignore[index]
    else:
        cursor[last] = value  # type: ignore[index]


def test_a35_candidate_validates_without_becoming_effective() -> None:
    result = validate_protocol_a35_candidate(ROOT)
    assert result["validation_status"] == "candidate_validated_not_effective"
    assert result["source_family_order"] == list(SOURCE_ORDER)
    assert result["standard_variant_ids"] == [
        "primary_80",
        "persistence_80",
        "threshold_79",
        "threshold_81",
    ]
    assert result["training_authorized"] is False
    assert result["holdout_access_or_scoring_authorized"] is False
    assert result["data_read_by_validator"] is False
    assert result["receipt_or_pointer_written_by_validator"] is False


def test_a35_candidate_validator_needs_no_source_data(tmp_path: Path) -> None:
    # A minimal workspace contains only the candidate and its protocol/planning
    # evidence. No Michigan, MATR, ISU, Tongji, or RWTH data is copied.
    for relative_path in (
        A35_CANDIDATE_JSON,
        A35_CANDIDATE_MD,
        INPUT_PLAN_JSON,
        INPUT_PLAN_MD,
        PURE_KERNEL,
        A34_EFFECTIVE_MANIFEST,
    ):
        destination = tmp_path / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / relative_path, destination)

    result = validate_protocol_a35_candidate(tmp_path)
    assert result["validation_status"] == "candidate_validated_not_effective"


@pytest.mark.parametrize(
    "mutated_evidence",
    [INPUT_PLAN_JSON, INPUT_PLAN_MD, A34_EFFECTIVE_MANIFEST],
)
def test_a35_candidate_on_disk_evidence_mutations_fail_closed(
    tmp_path: Path, mutated_evidence: Path
) -> None:
    for relative_path in (
        A35_CANDIDATE_JSON,
        A35_CANDIDATE_MD,
        INPUT_PLAN_JSON,
        INPUT_PLAN_MD,
        PURE_KERNEL,
        A34_EFFECTIVE_MANIFEST,
    ):
        destination = tmp_path / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / relative_path, destination)
    with (tmp_path / mutated_evidence).open("ab") as stream:
        stream.write(b"\n")

    with pytest.raises(ProtocolA35CandidateValidationError):
        validate_protocol_a35_candidate(tmp_path)


@pytest.mark.parametrize(
    ("path", "mutated_value"),
    [
        (("status",), "effective"),
        (
            (
                "timing_and_predecessor_boundary",
                "candidate_created_while_A34_running",
            ),
            False,
        ),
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
                "bound_planning_and_algorithm_evidence",
                "input_plan_json_sha256",
            ),
            "0" * 64,
        ),
        (
            (
                "candidate_only_boundary",
                "source_data_opened_or_read_by_candidate_creation",
            ),
            True,
        ),
        (("candidate_only_boundary", "training_authorized"), True),
        (
            ("fixed_execution_contract", "source_family_order"),
            [
                "MATR_A123_FASTCHARGE",
                "MICHIGAN_BATTERY_LAB_NMC",
                "UCONN_ISU_ILCC_AGING",
            ],
        ),
        (
            (
                "fixed_execution_contract",
                "earlier_source_results_may_change_thresholds_variants_references_or_support_gate",
            ),
            True,
        ),
        (("standard_endpoint_variants", 2, "threshold_fraction"), 0.78),
        (
            (
                "variant_lock",
                "interpolation_extrapolation_smoothing_monotonic_repair_or_manufactured_landmark_forbidden",
            ),
            False,
        ),
        (
            (
                "identity_and_ITT_contract",
                "future_endpoint_rows_may_export_plain_cell_id_or_physical_cell_id",
            ),
            True,
        ),
        (
            (
                "identity_and_ITT_contract",
                "source_ITT_physical_cell_counts",
            ),
            {
                "MICHIGAN_BATTERY_LAB_NMC": 41,
                "MATR_A123_FASTCHARGE": 135,
                "UCONN_ISU_ILCC_AGING": 251,
            },
        ),
        (
            ("mutually_exclusive_flow_contract", "terminal_reason_priority"),
            ["at_risk"],
        ),
        (
            (
                "mutually_exclusive_flow_contract",
                "risk_conservation_equation",
            ),
            "at_risk == interval_event",
        ),
        (("source_rules", 0, "event_search_start_coordinate"), 1),
        (
            (
                "source_rules",
                1,
                "interpolation_extrapolation_smoothing_or_monotonic_repair_allowed",
            ),
            True,
        ),
        (("source_rules", 2, "landmark_mode"), "dense_exact_p100"),
        (
            (
                "support_comparability_and_training_boundary",
                "analysis_eligible_comparable_family_increment_under_A35",
            ),
            1,
        ),
        (
            (
                "support_comparability_and_training_boundary",
                "training_No_Go_under_A35",
            ),
            False,
        ),
        (
            ("future_execution_output_contract", "terminal_marker_written_last"),
            "COMPLETE_can_be_written_early",
        ),
        (
            (
                "claim_boundary",
                "A35_candidate_or_future_computation_is_model_performance_evidence",
            ),
            True,
        ),
    ],
)
def test_a35_candidate_mutations_fail_closed(
    path: tuple[object, ...], mutated_value: object
) -> None:
    payload = copy.deepcopy(_payload())
    _set_path(payload, path, mutated_value)
    with pytest.raises(ProtocolA35CandidateValidationError):
        validate_a35_candidate_payload(payload)


def test_a35_candidate_rejects_extra_permission() -> None:
    payload = copy.deepcopy(_payload())
    payload["candidate_only_boundary"]["raw_archive_access_allowed"] = True
    with pytest.raises(ProtocolA35CandidateValidationError):
        validate_a35_candidate_payload(payload)


def test_a35_source_rules_match_bound_input_plan_roles() -> None:
    payload = _payload()
    plan = json.loads((ROOT / INPUT_PLAN_JSON).read_text(encoding="utf-8"))
    plan_sources = {item["source_family_id"]: item for item in plan["sources"]}

    assert [item["source_family_id"] for item in payload["source_rules"]] == list(
        SOURCE_ORDER
    )
    for source_rule in payload["source_rules"]:
        family = source_rule["source_family_id"]
        assert (
            source_rule["raw_development_archive_reread_required"]
            is (plan_sources[family]["formal_raw_development_data_reread_required"])
        )
        assert (
            source_rule["ITT_physical_cell_count"]
            == payload["identity_and_ITT_contract"]["source_ITT_physical_cell_counts"][
                family
            ]
        )


def test_a35_four_variants_are_exact_and_apply_to_every_ITT_cell() -> None:
    payload = _payload()
    variants = payload["standard_endpoint_variants"]
    assert variants == [
        {
            "endpoint_variant_id": "primary_80",
            "threshold_fraction": 0.8,
            "persistence_required": False,
        },
        {
            "endpoint_variant_id": "persistence_80",
            "threshold_fraction": 0.8,
            "persistence_required": True,
        },
        {
            "endpoint_variant_id": "threshold_79",
            "threshold_fraction": 0.79,
            "persistence_required": False,
        },
        {
            "endpoint_variant_id": "threshold_81",
            "threshold_fraction": 0.81,
            "persistence_required": False,
        },
    ]
    assert payload["identity_and_ITT_contract"][
        "one_row_per_physical_cell_per_standard_variant"
    ]
    assert (
        payload["support_comparability_and_training_boundary"][
            "analysis_eligible_comparable_family_increment_under_A35"
        ]
        == 0
    )
    assert payload["support_comparability_and_training_boundary"][
        "training_No_Go_under_A35"
    ]
