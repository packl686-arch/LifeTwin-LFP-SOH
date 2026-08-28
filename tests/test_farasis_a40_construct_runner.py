from lifetwin.experiments.farasis_a40_construct_runner import _json_bytes


def test_a40_decision_payload_is_serializable() -> None:
    assert b'"support_or_model_count_increment": 0' in _json_bytes(
        {"support_or_model_count_increment": 0}
    )
