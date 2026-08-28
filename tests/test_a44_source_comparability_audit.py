from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/early_cycle_shift/q1_v2_outputs/a44r1a1"


def test_a44r1_source_rows_are_explicit_and_non_scientific() -> None:
    aggregate = json.loads((OUT / "comparability_aggregate.json").read_text(encoding="utf-8"))
    rows = {row["source_family_id"]: row for row in aggregate["source_rows"]}
    assert aggregate["run_id"] == "SOURCE_COMPARABILITY_AUDIT_A44R1_V2_1_A1"
    assert set(rows) == {"MATR_A123_FASTCHARGE", "UCONN_ISU_ILCC_AGING", "MICHIGAN_BATTERY_LAB_NMC"}
    assert all(row["measurement_class"] is not None for row in rows.values())
    assert all(row["coordinate_class"] is not None for row in rows.values())
    assert all(row["right_censored"] is not None for row in rows.values())
    assert rows["MATR_A123_FASTCHARGE"]["at_risk"] == 134
    assert rows["MATR_A123_FASTCHARGE"]["interval_events"] == 83
    assert rows["MATR_A123_FASTCHARGE"]["right_censored"] == 51
    assert rows["UCONN_ISU_ILCC_AGING"]["at_risk"] == 189
    assert rows["UCONN_ISU_ILCC_AGING"]["interval_events"] == 174
    assert rows["UCONN_ISU_ILCC_AGING"]["right_censored"] == 15
    assert rows["MICHIGAN_BATTERY_LAB_NMC"]["at_risk"] == 40
    assert rows["MICHIGAN_BATTERY_LAB_NMC"]["interval_events"] == 40
    assert rows["MICHIGAN_BATTERY_LAB_NMC"]["right_censored"] == 0
    assert rows["MICHIGAN_BATTERY_LAB_NMC"]["interval_width_median"] == 1.0
    assert all(row["measurement_comparability_increment"] == 0 for row in rows.values())
    assert all(row["model_ready_increment"] == 0 for row in rows.values())
    assert aggregate["training_authorized"] is False


def test_a44r1_completion_manifest_is_bound() -> None:
    complete = json.loads((OUT / "COMPLETE.json").read_text(encoding="utf-8"))
    manifest = json.loads((OUT / "PAYLOAD_MANIFEST.json").read_text(encoding="utf-8"))
    import hashlib

    digest = hashlib.sha256((OUT / "PAYLOAD_MANIFEST.json").read_bytes()).hexdigest()
    assert complete["payload_manifest_sha256"] == digest
    assert complete["completion_marker_written_last"] is True
    assert manifest["run_id"] == complete["run_id"]
