from lifetwin.evaluation.interval_survival_a5 import (
    evaluate_interval_censored_log_loss_a5,
)


def test_a5_interval_computation_separates_status_vocabulary() -> None:
    result = evaluate_interval_censored_log_loss_a5(
        [100.0, 120.0],
        [110.0, None],
        ["interval", "right"],
        [0.8, 0.7],
        [0.5, None],
    )
    payload = result.to_dict()
    assert payload["computation_status"] == "completed"
    assert "status" not in payload
    assert "scientific_gate_status" not in payload
    assert result.interval_event_count == 1
    assert result.right_censored_count == 1
