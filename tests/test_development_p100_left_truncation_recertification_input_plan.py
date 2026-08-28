from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PLAN_PATH = (
    ROOT
    / "research"
    / "early_cycle_shift"
    / "q1_v2_outputs"
    / "DEVELOPMENT_P100_LEFT_TRUNCATION_RECERTIFICATION_INPUT_PLAN_20260824.json"
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _rows(path: Path) -> list[dict[str, object]]:
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def test_plan_is_planning_only_and_keeps_scientific_count_at_zero() -> None:
    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))

    assert plan["status"] == (
        "planning_only_read_only_inventory_not_an_effective_protocol_not_executed"
    )
    assert plan["scope"]["holdout_or_Tongji_or_RWTH_data_read"] is False
    assert plan["scope"]["A34_touched"] is False
    assert plan["scope"]["protocol_or_current_state_pointer_changed"] is False
    assert plan["scope"]["recertification_implemented_or_executed"] is False
    assert (
        plan["current_scientific_status"][
            "corrected_endpoint_model_ready_development_family_count"
        ]
        == 0
    )
    assert plan["current_scientific_status"]["interval_holdout_family_count"] == 0
    assert (
        plan["current_scientific_status"]["training_authorized_by_this_plan"] is False
    )


def test_source_roles_and_conversion_decisions_are_fixed() -> None:
    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    sources = {item["source_family_id"]: item for item in plan["sources"]}

    assert set(sources) == {
        "MICHIGAN_BATTERY_LAB_NMC",
        "MATR_A123_FASTCHARGE",
        "UCONN_ISU_ILCC_AGING",
    }
    assert (
        sources["MICHIGAN_BATTERY_LAB_NMC"][
            "formal_raw_development_data_reread_required"
        ]
        is False
    )
    assert (
        sources["MATR_A123_FASTCHARGE"]["formal_raw_development_data_reread_required"]
        is True
    )
    assert (
        sources["UCONN_ISU_ILCC_AGING"]["formal_raw_development_data_reread_required"]
        is True
    )
    assert all(
        item["existing_cell_level_release"]["anonymous"] is False
        for item in sources.values()
    )


def test_hash_locked_existing_cell_level_releases_match_plan() -> None:
    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    for source in plan["sources"]:
        release = source["existing_cell_level_release"]
        path = ROOT / release["path"]
        assert path.is_file()
        assert _sha256(path) == release["sha256"]

        if path.suffix == ".jsonl":
            rows = _rows(path)
            assert len(rows) == release["row_count"]
            identity_field = (
                "cell_id"
                if source["source_family_id"] == "MICHIGAN_BATTERY_LAB_NMC"
                else "physical_cell_id"
            )
            assert all(identity_field in row for row in rows)
            if source["source_family_id"] == "UCONN_ISU_ILCC_AGING":
                assert all(
                    set(row["A7_variants"])
                    == {"primary_80", "persistence_80", "threshold_79", "threshold_81"}
                    for row in rows
                )
            else:
                assert all(
                    set(row["variants"])
                    == {"primary_80", "persistence_80", "threshold_79", "threshold_81"}
                    for row in rows
                )


def test_michigan_visit_release_schema_and_grid_evidence_match_plan() -> None:
    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    michigan = next(
        item
        for item in plan["sources"]
        if item["source_family_id"] == "MICHIGAN_BATTERY_LAB_NMC"
    )
    release = michigan["existing_cell_level_release"]
    path = ROOT / release["path"]
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))

    assert len(rows) == release["data_row_count"]
    assert list(rows[0]) == release["columns"]
    eligible = [row for row in rows if row["capacity_eligible"] == "True"]
    assert len(eligible) == release["eligible_capacity_row_count"]

    coordinates: dict[str, set[int]] = {}
    for row in eligible:
        coordinates.setdefault(row["cell_id"], set()).add(
            int(row["stored_cycle_number"])
        )
    assert len(coordinates) == release["physical_cell_count"]
    assert all(set(range(1, 101)).issubset(values) for values in coordinates.values())
    assert all(any(value > 100 for value in values) for values in coordinates.values())


def test_future_output_contract_has_independent_variant_and_flow_conservation() -> None:
    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    contract = plan["future_common_output_contract"]

    assert contract["required_standard_variants"] == [
        "primary_80",
        "persistence_80",
        "threshold_79",
        "threshold_81",
    ]
    assert contract["one_row_per_physical_cell_per_variant"] is True
    assert contract["stage_denominators_must_be_nonincreasing"] is True
    assert contract["support_pass_does_not_equal_measurement_comparability"] is True
    assert contract["support_pass_does_not_equal_model_performance"] is True
