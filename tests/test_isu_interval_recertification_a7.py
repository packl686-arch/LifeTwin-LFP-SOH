from lifetwin.data.isu_interval_recertification_a7 import correct_isu_a7_endpoint


def _endpoint(*, exact: bool, left: int, right: int) -> dict[str, object]:
    return {
        "endpoint_id": "primary",
        "state": "interval_event_observed",
        "at_risk": True,
        "exact_landmark_observed": exact,
        "reference_capacity_Ah": 0.25,
        "threshold_fraction": 0.8,
        "threshold_capacity_Ah": 0.2,
        "persistence_required": False,
        "censor_type": "interval",
        "left_bound_coordinate": left,
        "right_bound_coordinate": right,
        "event_interval_width": right - left,
        "first_crossing_recovery_observed": False,
    }


def test_a7_excludes_crossing_landmark_interval() -> None:
    corrected = correct_isu_a7_endpoint(_endpoint(exact=False, left=80, right=125))
    assert corrected["at_risk"] is False
    assert corrected["risk_confirmation_class"] == "crossing_landmark_ambiguous"
    assert corrected["censor_type"] is None


def test_a7_keeps_exact_or_post_p100_confirmed_interval() -> None:
    exact = correct_isu_a7_endpoint(_endpoint(exact=True, left=100, right=125))
    post = correct_isu_a7_endpoint(_endpoint(exact=False, left=110, right=125))
    assert exact["at_risk"] is True
    assert post["at_risk"] is True
    assert exact["left_bound_coordinate"] == 100
    assert post["left_bound_coordinate"] == 110

