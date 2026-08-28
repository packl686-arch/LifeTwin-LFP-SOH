from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from lifetwin.data.hust_original_prefix_release import (
    HUST_ORIGINAL_NOMINAL_CAPACITY_AH,
    HUST_ORIGINAL_NOMINAL_CAPACITY_MAH,
    HustOriginalPrefixReleaseError,
    evaluate_hust_original_object,
    hust_original_qualification_rule,
    hust_original_qualification_rule_sha256,
    verify_hust_original_rule_artifact,
)


def _object_with_crossing(*, crossing: int | None) -> dict[str, object]:
    cycle_count = 150
    dq = {
        cycle: (
            870.0
            if crossing is not None and cycle >= crossing
            else HUST_ORIGINAL_NOMINAL_CAPACITY_MAH
        )
        for cycle in range(1, cycle_count + 1)
    }
    return {
        "1-1": {
            "dq": dq,
            "rul": {cycle: 9_999 for cycle in dq},
            "data": {
                cycle: pd.DataFrame(
                    {
                        "Status": ["charge"],
                        "Cycle number": [cycle],
                        "Current (mA)": [1_100.0],
                        "Voltage (V)": [3.3],
                        "Capacity (mAh)": [1_100.0],
                        "Time (s)": [0.0],
                    }
                )
                for cycle in dq
            },
        }
    }


def test_original_evaluation_uses_dq_and_ignores_rul_values() -> None:
    evaluation = evaluate_hust_original_object(
        _object_with_crossing(crossing=121),
        expected_cell_id="1-1",
        landmark_cycle=100,
    )

    assert evaluation.outcome_status == "observed_l80_after_landmark"
    assert evaluation.l80_cycle == 121
    assert len(evaluation.released_prefix) == 100
    assert evaluation.released_prefix[0] == (
        1,
        HUST_ORIGINAL_NOMINAL_CAPACITY_AH,
    )


def test_original_evaluation_marks_no_crossing_as_right_censored() -> None:
    evaluation = evaluate_hust_original_object(
        _object_with_crossing(crossing=None),
        expected_cell_id="1-1",
        landmark_cycle=50,
    )

    assert evaluation.outcome_status == "right_censored"
    assert evaluation.l80_cycle is None
    assert len(evaluation.released_prefix) == 50


def test_original_evaluation_rejects_nonpositive_dq() -> None:
    value = _object_with_crossing(crossing=None)
    value["1-1"]["dq"][75] = 0.0

    with pytest.raises(HustOriginalPrefixReleaseError, match="positive"):
        evaluate_hust_original_object(
            value, expected_cell_id="1-1", landmark_cycle=50
        )


def test_original_rule_artifact_is_exact(tmp_path: Path) -> None:
    rule_path = tmp_path / "rule.json"
    rule_path.write_text(
        json.dumps(hust_original_qualification_rule(), indent=2) + "\n",
        encoding="utf-8",
    )

    observed = verify_hust_original_rule_artifact(rule_path)

    assert observed == hust_original_qualification_rule_sha256()
