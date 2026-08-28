from __future__ import annotations

import copy
import io
import json
import pickle
from pathlib import Path
from zipfile import ZipFile

import pytest

from lifetwin.data.stanford_numeric_interval_a30 import (
    StanfordNumericIntervalA30Error,
    audit_stanford_numeric_interval_a30,
    parse_pickle_numeric_stream_a30,
    validate_endpoint_row_a30,
    validate_prefix_row_a30,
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


def _cell(
    cell_id: str,
    *,
    count: int = 120,
    already_spent_cycles: object = 0,
) -> dict[str, object]:
    records = []
    for position in range(1, count + 1):
        capacity = 0.24
        if position >= 110:
            capacity = 0.19
        records.append(_record(position, capacity))
    return {
        "cell_id": cell_id,
        "cycle_data": records,
        "nominal_capacity_in_Ah": 0.24,
        "already_spent_cycles": already_spent_cycles,
    }


def _audit(tmp_path: Path, values: list[object]) -> dict[str, object]:
    archive_path = tmp_path / "stanford.zip"
    with ZipFile(archive_path, "w") as archive:
        for index, value in enumerate(values):
            archive.writestr(
                f"private/{index}.pkl", pickle.dumps(value, protocol=4)
            )
    return audit_stanford_numeric_interval_a30(
        archive_path, expected_member_count=len(values)
    )


def _primary_endpoint(result: dict[str, object]) -> dict[str, object]:
    endpoint_rows = result["endpoint_rows"]
    assert isinstance(endpoint_rows, list)
    row = endpoint_rows[0]
    assert isinstance(row, dict)
    variants = row["endpoint_variants"]
    assert isinstance(variants, list)
    variant = variants[0]
    assert isinstance(variant, dict)
    return variant


def test_a30_nonexecuting_parser_reads_builtin_numeric_container() -> None:
    parsed = parse_pickle_numeric_stream_a30(
        io.BytesIO(pickle.dumps(_cell("opaque"), protocol=4))
    )
    assert parsed.protocol == 4
    assert parsed.opcode_counts["BINFLOAT"] > 0


class _ReduceFixture:
    def __reduce__(self) -> tuple[object, tuple[()]]:
        return list, ()


def test_a30_reconstruction_opcode_fails_closed() -> None:
    with pytest.raises(StanfordNumericIntervalA30Error):
        parse_pickle_numeric_stream_a30(
            io.BytesIO(pickle.dumps(_ReduceFixture(), protocol=4))
        )


def test_a30_outputs_are_anonymous_and_physically_separable(tmp_path: Path) -> None:
    result = _audit(tmp_path, [_cell("secret-cell-id")])
    prefix_rows = result["prefix_rows"]
    endpoint_rows = result["endpoint_rows"]
    assert isinstance(prefix_rows, list) and len(prefix_rows) == 1
    assert isinstance(endpoint_rows, list) and len(endpoint_rows) == 1
    serialized = json.dumps({"prefix": prefix_rows, "endpoint": endpoint_rows})
    assert "secret-cell-id" not in serialized
    assert "already_spent_cycles" not in serialized
    assert result["raw_member_paths_or_cell_ids_exported"] is False
    prefix = prefix_rows[0]
    assert isinstance(prefix, dict)
    assert len(prefix["normalized_capacity_positions_1_to_100"]) == 100
    assert "event_observed" not in prefix


def test_a30_primary_interval_and_flow_are_exact(tmp_path: Path) -> None:
    result = _audit(tmp_path, [_cell("event-cell")])
    endpoint = _primary_endpoint(result)
    assert endpoint["terminal_reason"] == "at_risk"
    assert endpoint["left_bound_coordinate"] == 109
    assert endpoint["right_bound_coordinate"] == 110
    aggregate = result["aggregate"]
    assert isinstance(aggregate, dict)
    primary = aggregate["variant_flows"][
        "primary80_first_crossing_primary_reference"
    ]
    assert primary["interval_event"] == 1
    assert primary["terminal_reason_counts"]["at_risk"] == 1
    assert primary["total_terminal_reason_equation_passed"] is True
    assert primary["at_risk_event_censor_equation_passed"] is True


@pytest.mark.parametrize(
    "invalid_value",
    [True, -1, 1.5, float("nan"), float("inf")],
)
def test_a30_already_spent_invalid_values_fail_semantic_qc(
    invalid_value: object, tmp_path: Path
) -> None:
    result = _audit(
        tmp_path, [_cell("invalid-already", already_spent_cycles=invalid_value)]
    )
    aggregate = result["aggregate"]
    assert isinstance(aggregate, dict)
    assert aggregate["semantic_QC_failure_member_count"] == 1
    already = aggregate["already_spent_cycles_aggregate"]
    assert already["invalid_count"] == 1
    assert _primary_endpoint(result)["terminal_reason"] == "semantic_QC_fail"


def test_a30_heterogeneous_already_spent_does_not_shift_coordinate(
    tmp_path: Path,
) -> None:
    result = _audit(
        tmp_path,
        [
            _cell("zero", already_spent_cycles=0),
            _cell("one-hundred", already_spent_cycles=100),
        ],
    )
    aggregate = result["aggregate"]
    assert isinstance(aggregate, dict)
    already = aggregate["already_spent_cycles_aggregate"]
    assert already["heterogeneous_values"] is True
    assert already["main_coordinate_shifted"] is False
    endpoint_rows = result["endpoint_rows"]
    assert isinstance(endpoint_rows, list)
    rights = [row["endpoint_variants"][0]["right_bound_coordinate"] for row in endpoint_rows]
    assert rights == [110, 110]
    assert aggregate["measurement_comparability_status"] == "not_evaluated_blocked"


def test_a30_five_of_ten_reference_is_incomplete_not_imputed(tmp_path: Path) -> None:
    result = _audit(tmp_path, [_cell("short", count=5)])
    endpoint = _primary_endpoint(result)
    assert endpoint["terminal_reason"] == "reference_incomplete"
    assert result["prefix_rows"] == []


def test_a30_negative_exact_cycle_number_is_diagnostic_not_coordinate_shift(
    tmp_path: Path,
) -> None:
    value = _cell("negative-cycle")
    records = value["cycle_data"]
    assert isinstance(records, list)
    for position, record in enumerate(records, start=-119):
        assert isinstance(record, dict)
        record["cycle_number"] = position
    result = _audit(tmp_path, [value])
    aggregate = result["aggregate"]
    assert isinstance(aggregate, dict)
    assert aggregate["semantic_QC_failure_member_count"] == 0
    assert aggregate["stored_cycle_number_diagnostics"][
        "used_to_sort_fill_renumber_or_shift"
    ] is False


def test_a30_mixed_scalar_in_cycle_data_fails_closed(tmp_path: Path) -> None:
    value = _cell("mixed-cycle-data")
    records = value["cycle_data"]
    assert isinstance(records, list)
    records.append(1.0)
    with pytest.raises(StanfordNumericIntervalA30Error):
        _audit(tmp_path, [value])


@pytest.mark.parametrize(
    ("mutation", "expected_code_fragment"),
    [
        ("array_length_one", "required_array_length_below_2"),
        ("time_decrease", "time_in_s::decrease"),
        ("time_zero_span", "time_in_s::nonpositive_span"),
        ("negative_capacity", "discharge_capacity_in_Ah::negative_value"),
        ("boolean_numeric", "current_in_A::nonfinite_boolean_or_nonnumeric"),
        ("nonfinite_numeric", "voltage_in_V::nonfinite_boolean_or_nonnumeric"),
        ("unit_magnification", "capacity_unit_scale_ratio_above_2"),
        ("cycle_number_fractional", "cycle_number::not_exact_integer"),
        ("cycle_number_duplicate", "cycle_number::duplicate"),
        ("cycle_number_decrease", "cycle_number::decrease"),
    ],
)
def test_a30_semantic_qc_attacks_fail_closed(
    mutation: str, expected_code_fragment: str, tmp_path: Path
) -> None:
    value = _cell(f"attack-{mutation}")
    records = value["cycle_data"]
    assert isinstance(records, list)
    first = records[0]
    second = records[1]
    assert isinstance(first, dict) and isinstance(second, dict)
    if mutation == "array_length_one":
        first["time_in_s"] = [0.0]
        for key in (
            "current_in_A",
            "voltage_in_V",
            "charge_capacity_in_Ah",
            "discharge_capacity_in_Ah",
            "temperature_in_C",
            "internal_resistance_in_ohm",
        ):
            first[key] = [first[key][0]]
    elif mutation == "time_decrease":
        first["time_in_s"] = [1.0, 0.0]
    elif mutation == "time_zero_span":
        first["time_in_s"] = [0.0, 0.0]
    elif mutation == "negative_capacity":
        first["discharge_capacity_in_Ah"] = [-0.01, 0.24]
    elif mutation == "boolean_numeric":
        first["current_in_A"] = [False, -0.2]
    elif mutation == "nonfinite_numeric":
        first["voltage_in_V"] = [4.1, float("nan")]
    elif mutation == "unit_magnification":
        first["discharge_capacity_in_Ah"] = [0.0, 0.6]
    elif mutation == "cycle_number_fractional":
        first["cycle_number"] = 1.5
    elif mutation == "cycle_number_duplicate":
        second["cycle_number"] = first["cycle_number"]
    elif mutation == "cycle_number_decrease":
        first["cycle_number"] = 2
        second["cycle_number"] = 1
    result = _audit(tmp_path, [value])
    aggregate = result["aggregate"]
    assert isinstance(aggregate, dict)
    codes = aggregate["semantic_failure_code_counts"]
    assert expected_code_fragment in codes
    assert aggregate["scientific_support_gate_status"] == "failed"


def test_a30_prefix_firewall_rejects_endpoint_or_identity_fields(
    tmp_path: Path,
) -> None:
    result = _audit(tmp_path, [_cell("firewall")])
    prefix_rows = result["prefix_rows"]
    assert isinstance(prefix_rows, list)
    prefix = copy.deepcopy(prefix_rows[0])
    prefix["event_observed"] = True
    with pytest.raises(StanfordNumericIntervalA30Error):
        validate_prefix_row_a30(prefix)
    prefix = copy.deepcopy(prefix_rows[0])
    prefix["cell_id"] = "secret"
    with pytest.raises(StanfordNumericIntervalA30Error):
        validate_prefix_row_a30(prefix)


def test_a30_endpoint_firewall_rejects_raw_identity(tmp_path: Path) -> None:
    result = _audit(tmp_path, [_cell("endpoint-firewall")])
    endpoint_rows = result["endpoint_rows"]
    assert isinstance(endpoint_rows, list)
    endpoint = copy.deepcopy(endpoint_rows[0])
    endpoint["cell_id"] = "secret"
    with pytest.raises(StanfordNumericIntervalA30Error):
        validate_endpoint_row_a30(endpoint)
