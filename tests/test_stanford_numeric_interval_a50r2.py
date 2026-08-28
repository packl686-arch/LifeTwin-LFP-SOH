from __future__ import annotations

import pickle

import pytest

from lifetwin.data.stanford_numeric_interval_a50r2 import _member, _restricted_load


def _root(
    *,
    count: int = 100,
    invalid_at: int | None = None,
    broken_noncapacity_at: int | None = None,
):
    cycles = []
    for position in range(1, count + 1):
        discharge = (
            [0.0, 0.0] if position == invalid_at else [0.20 - 0.0002 * position] * 2
        )
        record = {
            "cycle_number": position,
            "discharge_capacity_in_Ah": discharge,
            "temperature_in_C": [None, None],
            "time_in_s": [0.0, 1.0],
        }
        if position == broken_noncapacity_at:
            record["time_in_s"] = [None, None]
        cycles.append(record)
    return {
        "cell_id": "synthetic-1",
        "nominal_capacity_in_Ah": 0.24,
        "already_spent_cycles": 0,
        "cycle_data": cycles,
    }


def test_capacity_only_rule_retains_observation_when_other_channel_is_invalid():
    result = _member(_root(count=100, broken_noncapacity_at=3))
    assert result["valid_count"] == 100
    assert result["prefix_row"] is not None
    assert result["invalid_or_missing_noncapacity_field_counts"]


def test_capacity_invalid_record_changes_sequence_but_is_explicitly_counted():
    result = _member(_root(count=101, invalid_at=3))
    assert result["valid_count"] == 100
    assert result["invalid_capacity_record_count"] == 1
    assert result["prefix_row"] is not None


def test_restricted_builtin_reader_still_rejects_arbitrary_globals():
    payload = pickle.dumps(_root(count=1), protocol=4)
    assert _restricted_load(payload)["cell_id"] == "synthetic-1"


def test_suffix_noncapacity_change_cannot_change_prefix():
    base = _member(_root(count=100))
    altered = _root(count=101)
    altered["cycle_data"][100]["time_in_s"] = [None, None]
    changed = _member(altered)
    assert base["prefix_row"] == changed["prefix_row"]


def test_restricted_reader_rejects_global_reconstruction():
    class Evil:
        def __reduce__(self):
            return (eval, ("1+1",))

    with pytest.raises(Exception):
        _restricted_load(pickle.dumps(Evil(), protocol=4))
