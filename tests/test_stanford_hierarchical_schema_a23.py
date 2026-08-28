import pickle
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from lifetwin.data.stanford_hierarchical_schema_a23 import (
    audit_stanford_hierarchical_schema_a23,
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


def _audit(tmp_path: Path, objects: list[object]) -> dict:
    path = tmp_path / "cells.zip"
    with ZipFile(path, "w") as archive:
        for index, value in enumerate(objects):
            archive.writestr(f"opaque/{index}.pkl", pickle.dumps(value, protocol=4))
    return audit_stanford_hierarchical_schema_a23(
        path, expected_member_count=len(objects)
    )


def test_a23_valid_root_cycle_record_and_optional_missing_pass(tmp_path: Path) -> None:
    result = _audit(tmp_path, [CORE, CORE])
    assert result["hierarchical_mapping_schema_contract_status"] == "passed"
    assert result["root_optional_key_member_coverage"]["description"] == 0


def test_a23_misnested_cycle_keys_do_not_satisfy_cycle_record(tmp_path: Path) -> None:
    malformed = {
        "cell_id": "opaque",
        "cycle_data": [],
        "nominal_capacity_in_Ah": 1.0,
        "description": {
            "cycle_number": 1,
            "current_in_A": [0.1],
            "discharge_capacity_in_Ah": [1.0],
            "time_in_s": [0.0],
        },
    }
    result = _audit(tmp_path, [malformed])
    assert result["members_with_empty_cycle_data"] == 1
    assert set(result["misplaced_known_task_key_member_counts"]) == set(RECORD)
    assert result["hierarchical_mapping_schema_contract_status"] == "failed_or_blocked"


def test_a23_top_level_valid_but_cycle_data_empty_fails(tmp_path: Path) -> None:
    result = _audit(tmp_path, [{**CORE, "cycle_data": []}])
    assert result["members_with_empty_cycle_data"] == 1
    assert result["members_with_no_cycle_record"] == 1
    assert result["hierarchical_mapping_schema_contract_status"] == "failed_or_blocked"


def test_a23_cycle_record_missing_one_array_field_fails(tmp_path: Path) -> None:
    record = dict(RECORD)
    record.pop("time_in_s")
    result = _audit(tmp_path, [{**CORE, "cycle_data": [record]}])
    assert result["cycle_required_key_missing_in_any_record_member_counts"]["time_in_s"] == 1
    assert result["hierarchical_mapping_schema_contract_status"] == "failed_or_blocked"


def test_a23_same_name_only_in_metadata_does_not_fill_cycle_record(tmp_path: Path) -> None:
    record = dict(RECORD)
    record.pop("current_in_A")
    value = {**CORE, "cycle_data": [record], "description": {"current_in_A": [0.2]}}
    result = _audit(tmp_path, [value])
    assert result["cycle_required_key_missing_in_any_record_member_counts"]["current_in_A"] == 1
    assert result["misplaced_known_task_key_member_counts"]["current_in_A"] == 1


def test_a23_forbidden_key_at_deep_layer_fails_closed(tmp_path: Path) -> None:
    value = {**CORE, "description": {"nested": {"label": 4}}}
    result = _audit(tmp_path, [value])
    assert result["members_with_forbidden_outcome_or_split_key_at_any_depth"] == 1
    assert result["hierarchical_mapping_schema_contract_status"] == "failed_or_blocked"


def test_a23_repeated_memoized_record_and_setitems_are_handled(tmp_path: Path) -> None:
    shared = dict(RECORD)
    value = {**CORE, "cycle_data": [shared, shared]}
    result = _audit(tmp_path, [value])
    assert result["members_with_no_cycle_record"] == 0
    assert result["container_CRC_and_stream_completion_status"] == "passed"
    assert result["hierarchical_mapping_schema_contract_status"] == "passed"


def test_a23_nonmapping_cycle_data_element_fails(tmp_path: Path) -> None:
    result = _audit(tmp_path, [{**CORE, "cycle_data": [RECORD, 3]}])
    assert result["members_with_nonmapping_direct_cycle_data_element"] == 1
    assert result["hierarchical_mapping_schema_contract_status"] == "failed_or_blocked"


def test_a23_numpy_reconstruction_is_known_not_malicious(tmp_path: Path) -> None:
    record = {**RECORD, "current_in_A": np.asarray([0.1, 0.2])}
    result = _audit(tmp_path, [{**CORE, "cycle_data": [record]}])
    assert result["reconstruction_class_member_counts"] == {
        "requires_known_reconstruction_not_malicious": 1
    }
    assert result["reconstruction_dependency_status"] == (
        "pure_builtin_or_known_reconstruction_only"
    )


def test_a23_unknown_global_fails_closed_without_execution(tmp_path: Path) -> None:
    record = {**RECORD, "current_in_A": complex(1, 2)}
    result = _audit(tmp_path, [{**CORE, "cycle_data": [record]}])
    assert result["reconstruction_dependency_status"] == (
        "unknown_global_or_reference_fail_closed"
    )
    assert result["pickle_reconstruction_or_deserialization_executed"] is False
