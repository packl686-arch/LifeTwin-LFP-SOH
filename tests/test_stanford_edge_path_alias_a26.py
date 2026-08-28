from __future__ import annotations

import io
import pickle
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zipfile import ZipFile

import pytest

import lifetwin.data.stanford_hierarchical_callsite_a24 as a24
from lifetwin.data.stanford_edge_path_alias_a26 import (
    audit_stanford_edge_path_alias_a26,
    audit_stream_a26,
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


def _core(*, shared_protocol_list: bool = False) -> dict:
    charge = [dict(PROTOCOL_ENTRY)]
    discharge = charge if shared_protocol_list else [dict(PROTOCOL_ENTRY)]
    return {
        "cell_id": "opaque",
        "cycle_data": [dict(RECORD)],
        "nominal_capacity_in_Ah": 1.0,
        "charge_protocol": charge,
        "discharge_protocol": discharge,
    }


def _stream(value: object) -> dict:
    return audit_stream_a26(io.BytesIO(pickle.dumps(value, protocol=4)))


def _aggregate(tmp_path: Path, values: list[object]) -> dict:
    archive_path = tmp_path / "cells.zip"
    with ZipFile(archive_path, "w") as archive:
        for index, value in enumerate(values):
            archive.writestr(
                f"opaque/{index}.pkl", pickle.dumps(value, protocol=4)
            )
    return audit_stanford_edge_path_alias_a26(
        archive_path, expected_member_count=len(values)
    )


def test_a26_independent_protocol_lists_pass(tmp_path: Path) -> None:
    result = _aggregate(tmp_path, [_core()])
    assert result["hierarchical_edge_path_schema_contract_status"] == "passed"
    assert result["members_with_cross_role_container_alias"] == 0


def test_a26_shared_charge_and_discharge_list_is_allowed(tmp_path: Path) -> None:
    result = _aggregate(tmp_path, [_core(shared_protocol_list=True)])
    assert result["hierarchical_edge_path_schema_contract_status"] == "passed"
    assert result["members_with_cross_role_container_alias"] == 0


@pytest.mark.parametrize("auxiliary_key", ["description", "reference"])
def test_a26_protocol_list_auxiliary_alias_fails(
    auxiliary_key: str, tmp_path: Path
) -> None:
    value = _core(shared_protocol_list=True)
    value[auxiliary_key] = value["charge_protocol"]
    result = _aggregate(tmp_path, [value])
    assert result["members_with_cross_role_container_alias"] == 1
    assert result["cross_role_alias_container_count"] >= 1
    assert result["hierarchical_edge_path_schema_contract_status"] == (
        "failed_or_blocked"
    )


def test_a26_protocol_entry_auxiliary_alias_fails(tmp_path: Path) -> None:
    value = _core()
    value["description"] = value["charge_protocol"][0]
    result = _aggregate(tmp_path, [value])
    assert result["members_with_cross_role_container_alias"] == 1
    assert result["hierarchical_edge_path_schema_contract_status"] == (
        "failed_or_blocked"
    )


def test_a26_cycle_record_auxiliary_alias_fails(tmp_path: Path) -> None:
    value = _core()
    value["description"] = value["cycle_data"][0]
    result = _aggregate(tmp_path, [value])
    assert result["members_with_cross_role_container_alias"] == 1
    assert result["hierarchical_edge_path_schema_contract_status"] == (
        "failed_or_blocked"
    )


def test_a26_protocol_entry_does_not_fill_cycle_record(tmp_path: Path) -> None:
    value = _core()
    value["cycle_data"][0].pop("current_in_A")
    result = _aggregate(tmp_path, [value])
    missing = result["cycle_required_key_missing_in_any_record_member_counts"]
    assert missing["current_in_A"] == 1
    assert result["hierarchical_edge_path_schema_contract_status"] == (
        "failed_or_blocked"
    )


@pytest.mark.parametrize("placement", ["root", "cycle", "description"])
def test_a26_protocol_condition_wrong_path_fails(
    placement: str, tmp_path: Path
) -> None:
    value = _core()
    if placement == "root":
        value["end_soc"] = 0.9
    elif placement == "cycle":
        value["cycle_data"][0]["end_soc"] = 0.9
    else:
        value["description"] = {"end_soc": 0.9}
    result = _aggregate(tmp_path, [value])
    assert result["misplaced_known_task_key_member_counts"]["end_soc"] == 1


def test_a26_unknown_and_forbidden_still_fail(tmp_path: Path) -> None:
    value = _core()
    value["description"] = {"new_field": 1, "target": 2}
    result = _aggregate(tmp_path, [value])
    assert result["members_with_unknown_string_mapping_key_at_any_depth"] == 1
    assert result["members_with_forbidden_outcome_or_split_key_at_any_depth"] == 1
    assert result["hierarchical_edge_path_schema_contract_status"] == (
        "failed_or_blocked"
    )


def test_a26_does_not_mutate_a24_callback_and_concurrent_results_stay_distinct() -> None:
    identity_before = a24._audit_hierarchy
    a24_value = {
        "cell_id": "legacy",
        "cycle_data": [dict(RECORD)],
        "nominal_capacity_in_Ah": 1.0,
    }
    a26_value = _core(shared_protocol_list=True)

    def run_a24() -> str:
        audit = a24._audit_stream(
            io.BytesIO(pickle.dumps(a24_value, protocol=4))
        )
        return str(audit["hierarchy"]["root_is_mapping"])

    def run_a26() -> str:
        audit = _stream(a26_value)
        return str(audit["hierarchy"]["cross_role_alias_container_count"])

    for _ in range(20):
        with ThreadPoolExecutor(max_workers=2) as pool:
            a24_future = pool.submit(run_a24)
            a26_future = pool.submit(run_a26)
            assert a24_future.result() == "True"
            assert a26_future.result() == "0"
    assert a24._audit_hierarchy is identity_before
