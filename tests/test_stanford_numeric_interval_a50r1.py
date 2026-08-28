from __future__ import annotations

import pickle

from lifetwin.data.stanford_numeric_interval_a50r1 import _member, _restricted_load


def _root(*, count: int = 100, invalid_at: int | None = None):
    cycles = []
    for position in range(1, count + 1):
        bad = position == invalid_at
        discharge = [0.0, 0.0] if bad else [0.20 - 0.0002 * position] * 2
        cycles.append(
            {
                "cycle_number": position,
                "current_in_A": [1.0, 1.0],
                "voltage_in_V": [3.6, 3.5],
                "charge_capacity_in_Ah": [0.1, 0.1],
                "discharge_capacity_in_Ah": discharge,
                "time_in_s": [0.0, 1.0],
                "temperature_in_C": [None, None],
            }
        )
    return {
        "cell_id": "synthetic-1",
        "nominal_capacity_in_Ah": 0.24,
        "already_spent_cycles": 0,
        "cycle_data": cycles,
    }


def test_restricted_loader_accepts_builtin_only_payload():
    assert (
        _restricted_load(pickle.dumps(_root(), protocol=4))["cell_id"] == "synthetic-1"
    )


def test_optional_temperature_and_suffix_invalidity_do_not_erase_prefix():
    good = _member(_root(count=100))
    suffix = _member(_root(count=101, invalid_at=101))
    assert good["prefix_row"] == suffix["prefix_row"]
    assert suffix["invalid_count"] == 1
    assert suffix["optional_missing_count"] == 101


def test_invalid_capacity_is_a_record_ledger_not_member_failure():
    result = _member(_root(count=101, invalid_at=3))
    assert result["prefix_row"] is not None
    assert result["invalid_count"] == 1
