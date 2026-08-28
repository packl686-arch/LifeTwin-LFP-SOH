import pickle
from pathlib import Path
from zipfile import ZipFile

import pytest

from lifetwin.data.stanford_protocol_role_callsite_a25 import (
    PROTOCOL_ENTRY_REQUIRED_KEYS,
    audit_stanford_protocol_role_callsite_a25,
)


RECORD = {
    "cycle_number": 1,
    "current_in_A": [0.1],
    "discharge_capacity_in_Ah": [1.0],
    "time_in_s": [0.0],
    "voltage_in_V": [3.2],
}
PROTOCOL_ENTRY = {
    "current_in_A": 1.0,
    "end_soc": 0.8,
    "end_voltage_in_V": 4.1,
    "power_in_W": 2.0,
    "rate_in_C": 1.0,
    "start_soc": 0.2,
    "start_voltage_in_V": 3.0,
    "voltage_in_V": 4.0,
}
CORE = {
    "cell_id": "opaque",
    "cycle_data": [RECORD],
    "nominal_capacity_in_Ah": 1.0,
    "charge_protocol": [PROTOCOL_ENTRY],
    "discharge_protocol": [PROTOCOL_ENTRY],
}


def _audit(tmp_path: Path, objects: list[object]) -> dict:
    path = tmp_path / "cells.zip"
    with ZipFile(path, "w") as archive:
        for index, value in enumerate(objects):
            archive.writestr(f"opaque/{index}.pkl", pickle.dumps(value, protocol=4))
    return audit_stanford_protocol_role_callsite_a25(
        path, expected_member_count=len(objects)
    )


def test_a25_valid_root_protocol_lists_and_entries_pass(tmp_path: Path) -> None:
    result = _audit(tmp_path, [CORE])
    assert result["protocol_role_member_coverage"] == {
        "charge_protocol": 1,
        "discharge_protocol": 1,
    }
    assert result["misplaced_known_task_key_member_counts"] == {}
    assert result["hierarchical_mapping_schema_contract_status"] == "passed"


def test_a25_protocol_current_voltage_do_not_fill_cycle_record(tmp_path: Path) -> None:
    record = dict(RECORD)
    record.pop("current_in_A")
    value = {**CORE, "cycle_data": [record]}
    result = _audit(tmp_path, [value])
    assert result["cycle_required_key_missing_in_any_record_member_counts"]["current_in_A"] == 1
    assert "current_in_A" not in result["misplaced_known_task_key_member_counts"]
    assert result["hierarchical_mapping_schema_contract_status"] == "failed_or_blocked"


@pytest.mark.parametrize("role", ["root", "cycle", "description"])
def test_a25_condition_fields_outside_protocol_entry_fail(role: str, tmp_path: Path) -> None:
    value = dict(CORE)
    if role == "root":
        value["end_soc"] = 0.9
    elif role == "cycle":
        value["cycle_data"] = [{**RECORD, "end_soc": 0.9}]
    else:
        value["description"] = {"end_soc": 0.9}
    result = _audit(tmp_path, [value])
    assert result["misplaced_known_task_key_member_counts"]["end_soc"] == 1
    assert result["hierarchical_mapping_schema_contract_status"] == "failed_or_blocked"


def test_a25_protocol_container_nonlist_fails(tmp_path: Path) -> None:
    result = _audit(tmp_path, [{**CORE, "charge_protocol": PROTOCOL_ENTRY}])
    assert result["protocol_role_wrong_container_type_member_counts"]["charge_protocol"] == 1
    assert result["hierarchical_mapping_schema_contract_status"] == "failed_or_blocked"


def test_a25_protocol_entry_nonmapping_fails(tmp_path: Path) -> None:
    result = _audit(tmp_path, [{**CORE, "charge_protocol": [3]}])
    assert result["protocol_role_nonmapping_direct_element_member_counts"]["charge_protocol"] == 1
    assert result["hierarchical_mapping_schema_contract_status"] == "failed_or_blocked"


def test_a25_protocol_entry_missing_required_field_fails(tmp_path: Path) -> None:
    entry = dict(PROTOCOL_ENTRY)
    entry.pop("power_in_W")
    result = _audit(tmp_path, [{**CORE, "charge_protocol": [entry]}])
    assert result["protocol_entry_required_key_missing_in_any_entry_member_counts"]["power_in_W"] == 1
    assert result["hierarchical_mapping_schema_contract_status"] == "failed_or_blocked"


def test_a25_new_unlisted_protocol_field_still_fails_closed(tmp_path: Path) -> None:
    entry = {**PROTOCOL_ENTRY, "new_condition": 1}
    result = _audit(tmp_path, [{**CORE, "charge_protocol": [entry]}])
    assert result["members_with_unknown_string_mapping_key_at_any_depth"] == 1
    assert result["hierarchical_mapping_schema_contract_status"] == "failed_or_blocked"


def test_a25_protocol_vocabulary_is_exact_eight_fields() -> None:
    assert set(PROTOCOL_ENTRY) == set(PROTOCOL_ENTRY_REQUIRED_KEYS)
