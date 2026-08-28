from __future__ import annotations

from pathlib import Path

from lifetwin.experiments.nasa_a43r2r1_coordinate_qc import _capacity_reason


def test_capacity_reason_taxonomy_has_no_values() -> None:
    assert _capacity_reason(None) == "missing_capacity_field"
    assert _capacity_reason(True) == "missing_capacity_field"


def test_capacity_reason_rejects_non_scalar_nonpositive_and_nonfinite() -> None:
    class Data:
        Capacity = [1.0, 2.0]

    assert _capacity_reason(Data()) == "non_scalar_or_non_numeric"

    class Negative:
        Capacity = -1.0

    assert _capacity_reason(Negative()) == "nonpositive"


def test_protocol_is_post_result_mechanical_audit() -> None:
    import json

    payload = json.loads(Path("research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A43R2R1_COORDINATE_QC_AUDIT_20260826.json").read_text(encoding="utf-8"))
    assert payload["status"] == "post_result_mechanical_audit_frozen"
    assert payload["scientific_gate"]["support_qualification_increment"] == 0
    assert payload["mapping_contract"]["capacity_values_exported"] is False


def test_completed_audit_persists_per_cell_flow_and_mapping_contract() -> None:
    import json

    output = Path("research/early_cycle_shift/q1_v2_outputs/nasa_a43r2r1a1")
    aggregate = json.loads((output / "coordinate_qc_aggregate.json").read_text(encoding="utf-8"))
    per_cell = json.loads((output / "per_cell_coordinate_qc.json").read_text(encoding="utf-8"))
    mapping = json.loads((output / "raw_to_discharge_index_mapping.json").read_text(encoding="utf-8"))
    rows = per_cell["rows"]
    assert aggregate["total_cells"] == len(rows) == 34
    assert aggregate["risk_entry_count"] == 8
    assert aggregate["any_first_crossing_count"] == 4
    assert aggregate["persistence_confirmed_count"] == 3
    assert aggregate["nonpersistent_single_crossing_count"] == 1
    assert aggregate["right_censored_count"] == 4
    assert aggregate["reference_incomplete_count"] == 4
    assert aggregate["landmark_unavailable_count"] == 20
    assert aggregate["already_failed_before_diagnostic_index_count"] == 2
    assert len(mapping["rows"]) == 34
    required = {
        "cell_id",
        "raw_operation_count",
        "discharge_observation_count",
        "official_cycle_number_count",
        "official_cycle_field_status",
        "valid_capacity_count",
        "invalid_capacity_count",
        "reference_valid_count",
        "reference_invalid_reason_counts",
        "raw_operation_index_strictly_increasing",
        "discharge_index_mapping_hash",
        "terminal_reason",
    }
    assert required <= set(rows[0])
    assert all(row["capacity_values_exported"] is False for row in rows)
    assert all(row["endpoint_rows_exported"] is False for row in rows)


def test_reference_incomplete_reasons_are_machine_replayable() -> None:
    import json

    rows = json.loads(
        Path("research/early_cycle_shift/q1_v2_outputs/nasa_a43r2r1a1/per_cell_coordinate_qc.json")
        .read_text(encoding="utf-8")
    )["rows"]
    by_cell = {row["cell_id"]: row for row in rows}
    for cell_id in ("B0042", "B0043", "B0044"):
        row = by_cell[cell_id]
        assert row["terminal_reason"] == "reference_incomplete"
        assert row["reference_invalid_reason_counts"] == {"nonpositive": 1}
    assert by_cell["B0052"]["terminal_reason"] == "reference_incomplete"
    assert by_cell["B0052"]["reference_invalid_reason_counts"] == {
        "non_scalar_or_non_numeric": 6
    }
