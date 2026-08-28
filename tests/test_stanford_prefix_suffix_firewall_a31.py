from __future__ import annotations

import copy
import hashlib
import json
import pickle
from pathlib import Path
from zipfile import ZipFile

import pytest

from lifetwin.data.stanford_prefix_suffix_firewall_a31 import (
    audit_stanford_prefix_suffix_firewall_a31,
    canonical_prefix_release_bytes_a31,
)


def _record(position: int, capacity: float) -> dict[str, object]:
    return {
        "cycle_number": position,
        "current_in_A": [-0.2, -0.2],
        "voltage_in_V": [4.1, 3.0],
        "charge_capacity_in_Ah": [0.0, capacity],
        "discharge_capacity_in_Ah": [0.0, capacity],
        "time_in_s": [0.0, 1.0],
        "temperature_in_C": [25.0, 25.0],
        "internal_resistance_in_ohm": [0.1, 0.1],
    }


def _cell(cell_id: str, count: int = 120) -> dict[str, object]:
    records = [
        _record(position, 0.19 if position >= 110 else 0.24)
        for position in range(1, count + 1)
    ]
    return {
        "cell_id": cell_id,
        "cycle_data": records,
        "nominal_capacity_in_Ah": 0.24,
        "already_spent_cycles": 0,
    }


def _audit(tmp_path: Path, value: dict[str, object], name: str) -> dict[str, object]:
    archive = tmp_path / f"{name}.zip"
    with ZipFile(archive, "w") as stream:
        stream.writestr("private/member.pkl", pickle.dumps(value, protocol=4))
    return audit_stanford_prefix_suffix_firewall_a31(
        archive, expected_member_count=1
    )


def _prefix_signature(result: dict[str, object]) -> tuple[int, list[str], bytes, str]:
    rows = result["prefix_rows"]
    assert isinstance(rows, list)
    serialized = canonical_prefix_release_bytes_a31(rows)
    hashes = sorted(str(row["anonymous_cell_hash"]) for row in rows)
    return len(rows), hashes, serialized, hashlib.sha256(serialized).hexdigest()


def _records(value: dict[str, object]) -> list[dict[str, object]]:
    records = value["cycle_data"]
    assert isinstance(records, list)
    return records


@pytest.mark.parametrize(
    "mutation",
    [
        "suffix_nan",
        "suffix_negative",
        "truncate_after_100",
        "crossing_timing",
        "recovery",
        "suffix_cycle_duplicate",
        "suffix_cycle_decrease",
    ],
)
def test_a31_suffix_mutations_leave_prefix_bytes_invariant(
    mutation: str, tmp_path: Path
) -> None:
    baseline_cell = _cell("suffix-invariant")
    mutated_cell = copy.deepcopy(baseline_cell)
    records = _records(mutated_cell)
    if mutation == "suffix_nan":
        records[100]["voltage_in_V"] = [4.1, float("nan")]
    elif mutation == "suffix_negative":
        records[100]["discharge_capacity_in_Ah"] = [-0.01, 0.24]
    elif mutation == "truncate_after_100":
        mutated_cell["cycle_data"] = records[:100]
    elif mutation == "crossing_timing":
        for index in range(100, len(records)):
            records[index]["discharge_capacity_in_Ah"] = [0.0, 0.24]
    elif mutation == "recovery":
        records[110]["discharge_capacity_in_Ah"] = [0.0, 0.24]
    elif mutation == "suffix_cycle_duplicate":
        records[101]["cycle_number"] = records[100]["cycle_number"]
    elif mutation == "suffix_cycle_decrease":
        records[100]["cycle_number"] = 102
        records[101]["cycle_number"] = 101
    baseline = _audit(tmp_path, baseline_cell, f"baseline-{mutation}")
    changed = _audit(tmp_path, mutated_cell, f"changed-{mutation}")
    assert _prefix_signature(changed) == _prefix_signature(baseline)
    baseline_rows = baseline["prefix_rows"]
    changed_rows = changed["prefix_rows"]
    assert json.dumps(baseline_rows, sort_keys=True, allow_nan=False) == json.dumps(
        changed_rows, sort_keys=True, allow_nan=False
    )


def test_a31_prefix_mutation_is_a_working_negative_control(tmp_path: Path) -> None:
    baseline_cell = _cell("prefix-negative-control")
    mutated_cell = copy.deepcopy(baseline_cell)
    _records(mutated_cell)[99]["discharge_capacity_in_Ah"] = [-0.01, 0.24]
    baseline = _audit(tmp_path, baseline_cell, "prefix-baseline")
    changed = _audit(tmp_path, mutated_cell, "prefix-changed")
    assert _prefix_signature(changed) != _prefix_signature(baseline)
    ledger = changed["prefix_qualification_ledger_rows"]
    assert len(ledger) == 1
    assert ledger[0]["prefix_eligible"] is False
    assert ledger[0]["prefix_terminal_reason"] == "positions_1_to_100_QC_fail"


def test_a31_prefix_ledger_preserves_short_member_itt(tmp_path: Path) -> None:
    result = _audit(tmp_path, _cell("short", count=99), "short")
    assert result["prefix_rows"] == []
    ledger = result["prefix_qualification_ledger_rows"]
    assert len(ledger) == 1
    assert ledger[0]["intended_member"] is True
    assert ledger[0]["prefix_terminal_reason"] == (
        "fewer_than_100_processed_sequence_records"
    )
    aggregate = result["aggregate"]
    assert aggregate["prefix_qualification_ledger_row_count"] == 1
    assert aggregate["prefix_eligibility_uses_post_position_100_information"] is False


def test_a31_prefix_release_has_no_endpoint_or_followup_fields(tmp_path: Path) -> None:
    result = _audit(tmp_path, _cell("firewall"), "firewall")
    serialized = canonical_prefix_release_bytes_a31(result["prefix_rows"])
    lowered = serialized.lower()
    for forbidden in (b"event", b"censor", b"followup", b"endpoint"):
        assert forbidden not in lowered
