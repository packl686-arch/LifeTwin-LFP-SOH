import pickle
import pickletools
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from lifetwin.data.stanford_hierarchical_callsite_a24 import (
    audit_stanford_hierarchical_callsite_a24,
)


RECORD = {
    "cycle_number": 1,
    "current_in_A": [0.1],
    "discharge_capacity_in_Ah": [1.0],
    "time_in_s": [0.0],
}
CORE = {
    "cell_id": "opaque",
    "cycle_data": [RECORD],
    "nominal_capacity_in_Ah": 1.0,
}


def _replace_description_none(payload: bytes, replacement: bytes) -> bytes:
    operations = list(pickletools.genops(payload))
    for index, (opcode, argument, _position) in enumerate(operations[:-1]):
        if opcode.name in {"BINUNICODE", "SHORT_BINUNICODE", "UNICODE"} and argument == "description":
            value_index = index + 1
            while operations[value_index][0].name in {
                "MEMOIZE",
                "PUT",
                "BINPUT",
                "LONG_BINPUT",
            }:
                value_index += 1
            value_opcode, _value_argument, value_position = operations[value_index]
            if value_opcode.name != "NONE":
                raise AssertionError("fixture description value is not NONE")
            next_position = operations[value_index + 1][2]
            return payload[:value_position] + replacement + payload[next_position:]
    raise AssertionError("description key not found")


def _invalid_reduce_payload(*, with_numpy: bool = False) -> bytes:
    value = {**CORE, "description": None}
    if with_numpy:
        value["reference"] = np.asarray([1.0])
    payload = pickle.dumps(value, protocol=2)
    return _replace_description_none(payload, b"]\x29R")


def _invalid_build_payload() -> bytes:
    payload = pickle.dumps({**CORE, "description": None}, protocol=2)
    return _replace_description_none(payload, b"]}b")


def _audit_payloads(tmp_path: Path, payloads: list[bytes]) -> dict:
    path = tmp_path / "cells.zip"
    with ZipFile(path, "w") as archive:
        for index, payload in enumerate(payloads):
            archive.writestr(f"opaque/{index}.pkl", payload)
    return audit_stanford_hierarchical_callsite_a24(
        path, expected_member_count=len(payloads)
    )


def test_a24_valid_hierarchy_without_reconstruction_passes_callsites(tmp_path: Path) -> None:
    result = _audit_payloads(tmp_path, [pickle.dumps(CORE, protocol=4)])
    assert result["hierarchical_mapping_schema_contract_status"] == "passed"
    assert result["members_with_any_unresolved_reconstruction_callsite"] == 0
    assert result["reconstruction_callsite_dependency_status"] == (
        "allowlisted_callsites_resolved_without_execution_not_safe_deserialization"
    )


def test_a24_no_global_reduce_callsite_fails_closed(tmp_path: Path) -> None:
    result = _audit_payloads(tmp_path, [_invalid_reduce_payload()])
    assert result["reconstruction_callsite_aggregate_counts"]["REDUCE"] == {
        "total": 1,
        "resolved": 0,
        "unresolved": 1,
    }
    assert result["members_with_any_unresolved_reconstruction_callsite"] == 1
    assert result["reconstruction_callsite_dependency_status"] == (
        "unresolved_or_unallowlisted_callsite_fail_closed"
    )


def test_a24_known_global_elsewhere_does_not_resolve_bad_reduce(tmp_path: Path) -> None:
    result = _audit_payloads(tmp_path, [_invalid_reduce_payload(with_numpy=True)])
    counts = result["reconstruction_callsite_aggregate_counts"]["REDUCE"]
    assert counts["resolved"] >= 1
    assert counts["unresolved"] >= 1
    assert result["members_with_any_unresolved_reconstruction_callsite"] == 1


def test_a24_build_on_unresolved_receiver_fails_closed(tmp_path: Path) -> None:
    result = _audit_payloads(tmp_path, [_invalid_build_payload()])
    assert result["reconstruction_callsite_aggregate_counts"]["BUILD"] == {
        "total": 1,
        "resolved": 0,
        "unresolved": 1,
    }
    assert result["reconstruction_callsite_dependency_status"] == (
        "unresolved_or_unallowlisted_callsite_fail_closed"
    )


def test_a24_numpy_ndarray_and_dtype_callsites_resolve(tmp_path: Path) -> None:
    record = {**RECORD, "current_in_A": np.asarray([0.1, 0.2])}
    payload = pickle.dumps({**CORE, "cycle_data": [record]}, protocol=4)
    result = _audit_payloads(tmp_path, [payload])
    callsites = result["reconstruction_callsite_aggregate_counts"]
    assert callsites["REDUCE"]["unresolved"] == 0
    assert callsites["REDUCE"]["resolved"] == 2
    assert callsites["BUILD"]["unresolved"] == 0
    assert callsites["BUILD"]["resolved"] == 2
    assert result["members_with_any_unresolved_reconstruction_callsite"] == 0
    assert result["pickle_reconstruction_or_deserialization_executed"] is False


def test_a24_hierarchy_attacks_still_fail(tmp_path: Path) -> None:
    malformed = {
        "cell_id": "opaque",
        "cycle_data": [],
        "nominal_capacity_in_Ah": 1.0,
        "description": {**RECORD, "nested": {"label": 4}},
    }
    result = _audit_payloads(tmp_path, [pickle.dumps(malformed, protocol=4)])
    assert result["members_with_empty_cycle_data"] == 1
    assert result["members_with_forbidden_outcome_or_split_key_at_any_depth"] == 1
    assert result["hierarchical_mapping_schema_contract_status"] == "failed_or_blocked"
