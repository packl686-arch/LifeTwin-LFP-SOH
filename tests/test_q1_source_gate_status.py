from __future__ import annotations

import csv
from pathlib import Path

import pytest

from lifetwin.experiments.q1_source_gate_status import (
    SourceGateStatusError,
    validate_q1_source_gate_status,
)


ROOT = Path(__file__).resolve().parents[1]


def test_current_source_gate_matches_canonical_outputs_and_stays_closed() -> None:
    receipt = validate_q1_source_gate_status(ROOT)
    assert receipt["counts"] == {
        "qualified_development_families": 3,
        "qualified_holdout_families": 1,
        "qualified_total_families": 4,
    }
    assert receipt["assertions"]["nasa_failure_preserved"] is True
    assert receipt["assertions"]["michigan_pass_preserved"] is True
    assert receipt["assertions"]["source_gate_closed"] is True
    assert receipt["assertions"]["training_closed"] is True


def test_matr_count_drift_is_a_hard_failure(tmp_path: Path) -> None:
    copied = tmp_path / "project"
    source = ROOT / "research" / "early_cycle_shift"
    target = copied / "research" / "early_cycle_shift"
    (target / "q1_v2_outputs" / "nasa_ames_aging_qualification_v2_a1").mkdir(
        parents=True
    )
    (target / "q1_v2_outputs" / "michigan_formation_qualification_v2_a1").mkdir()
    for name in (
        "MATR_QUALIFICATION_SUMMARY_V0.csv",
        "ISU_ILCC_QUALIFICATION_SUMMARY_V0.csv",
        "TONGJI_QUALIFICATION_SUMMARY_V0.csv",
    ):
        (target / name).write_bytes((source / name).read_bytes())
    for subdir in (
        "nasa_ames_aging_qualification_v2_a1",
        "michigan_formation_qualification_v2_a1",
    ):
        src = source / "q1_v2_outputs" / subdir / "aggregate_qualification.json"
        dst = target / "q1_v2_outputs" / subdir / "aggregate_qualification.json"
        dst.write_bytes(src.read_bytes())
    for name in (
        "SOURCE_QUALIFICATION_LEDGER_V2_0_20260823.csv",
        "CURRENT_SOURCE_GATE_STATUS_V2_0_20260823.json",
        "CURRENT_SOURCE_GATE_STATUS_V2_0_20260823.md",
    ):
        src = source / "q1_v2_outputs" / name
        dst = target / "q1_v2_outputs" / name
        dst.write_bytes(src.read_bytes())

    ledger = target / "q1_v2_outputs" / "SOURCE_QUALIFICATION_LEDGER_V2_0_20260823.csv"
    with ledger.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
        fields = list(rows[0])
    for row in rows:
        if row["source_family_id"] == "MATR_A123_FASTCHARGE":
            row["p100_at_risk_cells"] = "133"
    with ledger.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    with pytest.raises(SourceGateStatusError, match="MATR.*drift"):
        validate_q1_source_gate_status(copied)
