import json
from pathlib import Path

from lifetwin.evaluation.interval_endpoint_shift_a5 import (
    audit_endpoint_shifts,
    read_endpoint_records,
)


def _endpoint(left: int, right: int, *, at_risk: bool = True) -> dict[str, object]:
    return {
        "at_risk": at_risk,
        "censor_type": "interval" if at_risk else None,
        "left_bound_coordinate": left if at_risk else None,
        "right_bound_coordinate": right if at_risk else None,
        "event_interval_width": right - left if at_risk else None,
    }


def test_paired_audit_separates_risk_set_and_endpoint_shifts(tmp_path: Path) -> None:
    path = tmp_path / "records.jsonl"
    rows = [
        {
            "cell_id": "a",
            "variants": {
                "primary_80": _endpoint(10, 11),
                "persistence_80": _endpoint(12, 13),
                "threshold_79": _endpoint(14, 15),
                "threshold_81": _endpoint(10, 11, at_risk=False),
            },
        },
        {
            "cell_id": "b",
            "variants": {
                "primary_80": _endpoint(20, 21),
                "persistence_80": _endpoint(20, 21),
                "threshold_79": _endpoint(21, 22),
                "threshold_81": _endpoint(19, 20),
            },
        },
    ]
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    result = audit_endpoint_shifts(read_endpoint_records(path), source_path=path)
    persistence = result["comparisons"]["persistence_80"]
    assert persistence["changed_interval_count"] == 1
    assert persistence["right_bound_shift_comparator_minus_primary"]["median"] == 1.0
    threshold = result["comparisons"]["threshold_81"]
    assert threshold["primary_risk_set_count"] == 2
    assert threshold["comparator_risk_set_count"] == 1
    assert threshold["risk_set_primary_only_count"] == 1
    assert result["model_loss_or_nll_impact_computed"] is False
