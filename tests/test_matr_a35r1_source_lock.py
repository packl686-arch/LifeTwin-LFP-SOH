from __future__ import annotations

from pathlib import Path

import pytest

from lifetwin.data.matr_p100_recertification_a35r1_candidate import (
    CapacityObservation,
    MatrCellSeries,
    MatrDevelopmentInput,
    _prefix_record,
    recertify_matr_development_input,
)
from lifetwin.data.matr_p100_recertification_a35r1_nominal_a2_candidate import (
    recertify_matr_nominal,
)
from lifetwin.experiments.matr_a35r1_source_lock import build_plan


def _series(cell_id: str, count: int = 120) -> MatrCellSeries:
    return MatrCellSeries(
        cell_id,
        tuple(CapacityObservation(i, 1.1 - 0.002 * i) for i in range(1, count + 1)),
        protocol_id="4.4C(55%)-6C",
    )


def test_prefix_has_no_post_landmark_values() -> None:
    record = _prefix_record(_series("MATR_X"), key="a" * 64)
    assert record["maximum_exported_coordinate"] == 100
    assert max(item["coordinate"] for item in record["prefix_observations"]) == 100
    assert record["post_p100_fields_exported"] is False


def test_synthetic_itt_recertification_is_not_science() -> None:
    cells = tuple(_series(f"MATR_{i:03d}") for i in range(135))
    result = recertify_matr_development_input(
        MatrDevelopmentInput(cells), pseudonym_key=b"k" * 32
    )
    assert result.aggregate["ITT_physical_cell_count"] == 135
    assert result.aggregate["analysis_eligible_comparable_family_increment"] == 0
    assert result.aggregate["training_authorized"] is False
    assert result.aggregate["primary_support_gate"]["scientific_support_gate_status"] == "passed_support_gate"


def test_nominal_a2_binds_reference_rule_across_prefix_endpoint_and_aggregate() -> None:
    cells = tuple(_series(f"MATR_{i:03d}") for i in range(135))
    result = recertify_matr_nominal(
        MatrDevelopmentInput(cells), pseudonym_key=b"n" * 32
    )
    assert result.aggregate["reference_capacity_Ah"] == 1.1
    assert result.aggregate["reference_rule"] == "frozen_nominal_1p1_Ah"
    assert result.aggregate["analysis_eligible_comparable_family_increment"] == 0
    assert result.aggregate["model_ready_family_increment"] == 0
    assert all(
        row["reference_rule"] == "frozen_nominal_1p1_Ah"
        and row["reference_capacity_Ah"] == 1.1
        for row in result.prefix_records
    )
    assert all(
        row["reference_rule"] == "frozen_nominal_1p1_Ah"
        and row["reference_capacity_Ah"] == 1.1
        for row in result.endpoint_records
    )


def test_lock_builder_rejects_reopening_matr_after_terminal_completion() -> None:
    root = Path(__file__).resolve().parents[1]
    with pytest.raises(Exception):
        build_plan(root, verification_time="2026-08-26T03:00:00+08:00", passed_count=1)


def test_lock_builder_rejects_wrong_current_state(monkeypatch: pytest.MonkeyPatch) -> None:
    root = Path(__file__).resolve().parents[1]
    import lifetwin.experiments.matr_a35r1_source_lock as lock_module

    original = lock_module._read_json

    def fake_read_json(path: Path):
        if path.name == "CURRENT_RESEARCH_STATE_POINTER.json":
            return {"current_state_json": "missing.json"}
        return original(path)

    monkeypatch.setattr(lock_module, "_read_json", fake_read_json)
    with pytest.raises(Exception):
        build_plan(root, verification_time="2026-08-26T03:00:00+08:00", passed_count=1)
