import pickle
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from lifetwin.data.stanford_mapping_key_a22 import (
    audit_stanford_mapping_key_a22,
)


CORE = {
    "cell_id": "opaque",
    "cycle_data": [
        {
            "cycle_number": 1,
            "current_in_A": [0.1],
            "discharge_capacity_in_Ah": [1.0],
            "time_in_s": [0.0],
        },
        {
            "cycle_number": 2,
            "current_in_A": [0.1],
            "discharge_capacity_in_Ah": [0.9],
            "time_in_s": [1.0],
        },
    ],
    "nominal_capacity_in_Ah": 1.0,
}


def _audit(tmp_path: Path, objects: list[object]) -> dict:
    path = tmp_path / "cells.zip"
    with ZipFile(path, "w") as archive:
        for index, value in enumerate(objects):
            archive.writestr(f"opaque/{index}.pkl", pickle.dumps(value, protocol=4))
    return audit_stanford_mapping_key_a22(path, expected_member_count=len(objects))


def test_a22_does_not_count_documented_string_used_only_as_value(tmp_path: Path) -> None:
    result = _audit(
        tmp_path,
        [{"not_a_schema_key": "cell_id", "cycle_data": []}],
    )
    coverage = result["known_mapping_key_member_coverage"]
    assert coverage["cell_id"] == 0
    assert coverage["cycle_data"] == 1
    assert result["members_with_unknown_string_mapping_key"] == 1


def test_a22_core_present_optional_missing_passes_schema(tmp_path: Path) -> None:
    result = _audit(tmp_path, [CORE, CORE])
    assert result["members_missing_any_required_core_key"] == 0
    assert result["known_mapping_key_member_coverage"]["description"] == 0
    assert result["mapping_schema_contract_status"] == "passed"


def test_a22_nested_repeated_keys_and_memo_get_are_handled(tmp_path: Path) -> None:
    shared = CORE["cycle_data"]
    value = {**CORE, "cycle_data": [*shared, *shared]}
    result = _audit(tmp_path, [value])
    assert result["known_mapping_key_member_coverage"]["cycle_number"] == 1
    assert result["container_CRC_and_stream_completion_status"] == "passed"


def test_a22_forbidden_and_unknown_keys_block_schema(tmp_path: Path) -> None:
    result = _audit(tmp_path, [{**CORE, "label": 3}, {**CORE, "mystery_field": 4}])
    assert result["members_with_forbidden_outcome_or_split_key"] == 1
    assert result["members_with_unknown_string_mapping_key"] == 1
    assert result["mapping_schema_contract_status"] == "failed_or_blocked"


def test_a22_numpy_pickle_requires_known_reconstruction_not_malicious(tmp_path: Path) -> None:
    value = {**CORE, "current_in_A": np.asarray([0.1, 0.2])}
    result = _audit(tmp_path, [value])
    assert result["reconstruction_class_member_counts"] == {
        "requires_known_reconstruction_not_malicious": 1
    }
    assert result["reconstruction_dependency_status"] == (
        "pure_builtin_or_known_reconstruction_only"
    )


def test_a22_unknown_global_fails_closed_without_execution(tmp_path: Path) -> None:
    result = _audit(tmp_path, [{**CORE, "current_in_A": complex(1, 2)}])
    assert result["reconstruction_dependency_status"] == (
        "unknown_global_or_reference_fail_closed"
    )
    assert result["pickle_reconstruction_or_deserialization_executed"] is False
