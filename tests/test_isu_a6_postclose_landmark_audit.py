from lifetwin.data.isu_a6_postclose_landmark_audit import classify_landmark_risk


def _endpoint(*, exact: bool, left: int | None, right: int | None) -> dict[str, object]:
    return {
        "state": "interval_event_observed",
        "at_risk": True,
        "exact_landmark_observed": exact,
        "left_bound_coordinate": left,
        "right_bound_coordinate": right,
    }


def test_crossing_landmark_interval_is_ambiguous() -> None:
    result = classify_landmark_risk(_endpoint(exact=False, left=80, right=125))
    assert result == "crossing_landmark_ambiguous"


def test_exact_or_post_p100_above_confirms_risk() -> None:
    assert (
        classify_landmark_risk(_endpoint(exact=True, left=100, right=125))
        == "exact_p100_above_confirmed"
    )
    assert (
        classify_landmark_risk(_endpoint(exact=False, left=110, right=125))
        == "post_p100_above_confirmed"
    )

