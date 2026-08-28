from __future__ import annotations

import io
import pickle

from lifetwin.data.stanford_numeric_interval_a30 import parse_pickle_numeric_stream_a30
from lifetwin.data.stanford_numeric_interval_a50 import (
    _evaluate_member,
)


def _payload(
    *, count: int = 100, invalid_at: int | None = None, temp_missing: bool = True
) -> bytes:
    cycles = []
    for position in range(1, count + 1):
        bad = invalid_at == position
        discharge = (
            [0.0, 0.0] if bad else [0.20 - 0.0002 * position, 0.20 - 0.0002 * position]
        )
        cycles.append(
            {
                "cycle_number": position,
                "current_in_A": [1.0, 1.0],
                "voltage_in_V": [3.6, 3.5],
                "charge_capacity_in_Ah": [0.1, 0.1],
                "discharge_capacity_in_Ah": discharge,
                "time_in_s": [0.0, 1.0],
                "temperature_in_C": [None, None] if temp_missing else [25.0, 25.0],
            }
        )
    return pickle.dumps(
        {
            "cell_id": "synthetic-1",
            "nominal_capacity_in_Ah": 0.24,
            "already_spent_cycles": 0,
            "cycle_data": cycles,
        },
        protocol=4,
    )


def _evaluate(payload: bytes):
    parsed = parse_pickle_numeric_stream_a30(io.BytesIO(payload))
    return _evaluate_member(parsed)


def test_optional_temperature_missingness_does_not_fail_member():
    member = _evaluate(_payload())
    assert member.prefix_row is not None
    assert member.optional_missing_count == 100
    assert member.invalid_record_count == 0


def test_invalid_capacity_record_is_retained_in_audit_but_not_prefix():
    member = _evaluate(_payload(count=101, invalid_at=3))
    assert member.prefix_row is not None
    assert member.invalid_record_count == 1
    assert member.valid_capacities_Ah[2] != member.valid_capacities_Ah[1]


def test_suffix_invalid_capacity_cannot_change_prefix_row():
    good = _evaluate(_payload(count=100))
    suffix_bad = _evaluate(_payload(count=101, invalid_at=101))
    assert good.prefix_row is not None and suffix_bad.prefix_row is not None
    assert (
        good.prefix_row["normalized_capacity_positions_1_to_100"]
        == suffix_bad.prefix_row["normalized_capacity_positions_1_to_100"]
    )
    assert (
        good.prefix_row["frozen_early_features"]
        == suffix_bad.prefix_row["frozen_early_features"]
    )
    assert suffix_bad.invalid_record_count == 1
