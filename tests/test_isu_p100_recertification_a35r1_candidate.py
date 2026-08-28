from lifetwin.data.isu_p100_recertification_a35r1_candidate import _prefix_from_cycling
from lifetwin.data.multi_source_left_truncation import (
    SPARSE_RPT_EXACT_OR_BRACKET,
    CapacityObservation,
    derive_left_truncated_endpoint,
)


def _cycling(count: int = 120) -> dict[str, object]:
    starts = [f"2020-01-{(index // 24) + 1:02d}T{index % 24:02d}:00:00" for index in range(count)]
    stops = [f"2020-02-{(index // 24) + 1:02d}T{index % 24:02d}:00:00" for index in range(count)]
    return {
        "capacity_discharge": [0.24] * count,
        "capacity_charge": [0.24] * count,
        "time_series_discharge": {"start": starts, "stop": stops},
    }


def test_prefix_uses_only_positions_one_to_one_hundred() -> None:
    rows, complete, reference, failures = _prefix_from_cycling(_cycling())
    assert len(rows) == 100
    assert complete is True
    assert reference is True
    assert failures == ()


def test_prefix_failure_does_not_depend_on_post_landmark_capacity() -> None:
    value = _cycling()
    value["capacity_discharge"] = [0.24] * 100 + [0.0] + [0.24] * 19
    rows, complete, _reference, failures = _prefix_from_cycling(value)
    assert len(rows) == 100
    assert complete is True
    assert failures == ()


def test_sparse_endpoint_keeps_delayed_entry_and_event_condition() -> None:
    endpoint = derive_left_truncated_endpoint(
        [CapacityObservation(80, 0.24), CapacityObservation(120, 0.24), CapacityObservation(150, 0.19)],
        source_family_id="ISU",
        anonymous_cell_key="cell",
        endpoint_variant_id="primary_80",
        landmark_mode=SPARSE_RPT_EXACT_OR_BRACKET,
        semantic_qc_pass=True,
        prefix_complete=True,
        reference_complete=True,
        reference_capacity_Ah=0.25,
    )
    assert endpoint.at_risk is True
    assert endpoint.entry_mode == "sparse_two_sided_delayed_entry"
    assert endpoint.entry_absolute_coordinate == 120
    assert endpoint.entry_remaining_coordinate == 20
    assert endpoint.left_bound_coordinate == 120
    assert endpoint.right_bound_coordinate == 150


def test_crossing_before_landmark_is_not_delayed_entry() -> None:
    endpoint = derive_left_truncated_endpoint(
        [CapacityObservation(80, 0.19), CapacityObservation(120, 0.24)],
        source_family_id="ISU",
        anonymous_cell_key="cell",
        endpoint_variant_id="primary_80",
        landmark_mode=SPARSE_RPT_EXACT_OR_BRACKET,
        semantic_qc_pass=True,
        prefix_complete=True,
        reference_complete=True,
        reference_capacity_Ah=0.25,
    )
    assert endpoint.at_risk is False
    assert endpoint.terminal_reason == "crossing_before_p100"


def test_prefix_output_has_no_post_landmark_fields() -> None:
    rows, *_ = _prefix_from_cycling(_cycling())
    assert max(int(row["coordinate"]) for row in rows) == 100
    assert all("l80" not in key.lower() and "followup" not in key.lower() for row in rows for key in row)

