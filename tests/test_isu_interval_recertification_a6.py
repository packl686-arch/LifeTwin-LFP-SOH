from lifetwin.data.isu_ilcc_qualification import ISUILLCRPTObservation
from lifetwin.data.isu_interval_recertification_a6 import derive_isu_interval_variant


def _visit(position: int, cycle: int, capacity: float) -> ISUILLCRPTObservation:
    return ISUILLCRPTObservation(
        source_position=position,
        start_ns=position * 10,
        stop_ns=position * 10 + 1,
        mapped_cycle=cycle,
        capacity_ah=capacity,
    )


def test_isu_sparse_rpt_uses_latest_prior_anchor_without_exact_p100() -> None:
    endpoint = derive_isu_interval_variant(
        [_visit(1, 80, 0.24), _visit(2, 125, 0.19)],
        prefix_complete=True,
        threshold_fraction=0.8,
        persistence_required=False,
        endpoint_id="primary",
    )
    assert endpoint["exact_landmark_observed"] is False
    assert endpoint["landmark_anchor_coordinate"] == 80
    assert endpoint["left_bound_coordinate"] == 80
    assert endpoint["right_bound_coordinate"] == 125


def test_isu_sparse_rpt_requires_post_landmark_followup() -> None:
    endpoint = derive_isu_interval_variant(
        [_visit(1, 80, 0.24)],
        prefix_complete=True,
        threshold_fraction=0.8,
        persistence_required=False,
        endpoint_id="primary",
    )
    assert endpoint["state"] == "no_valid_rpt_followup_after_landmark"
    assert endpoint["at_risk"] is False


def test_isu_sparse_rpt_rejects_nonpositive_mapped_interval() -> None:
    endpoint = derive_isu_interval_variant(
        [_visit(1, 100, 0.24), _visit(2, 101, 0.24), _visit(3, 101, 0.19)],
        prefix_complete=True,
        threshold_fraction=0.8,
        persistence_required=False,
        endpoint_id="primary",
    )
    assert endpoint["state"] == "nonpositive_mapped_cycle_interval_not_scoreable"
    assert endpoint["censor_type"] is None

