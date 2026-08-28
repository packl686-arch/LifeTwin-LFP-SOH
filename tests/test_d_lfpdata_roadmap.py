"""Contract checks for the D-drive historical-use correction and roadmap."""

from __future__ import annotations

import json
import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ROADMAP = ROOT / "research/early_cycle_shift/reproducibility/D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V1_20260827.json"
BOUNDARY = ROOT / "research/early_cycle_shift/reproducibility/D_LFPDATA_USAGE_BOUNDARY_CURRENT_R3_20260827.json"
LINEAGE = ROOT / "research/early_cycle_shift/reproducibility/D_LFPDATA_LINEAGE_ERRATUM_R1_20260827.json"
RELEASE_POINTER = ROOT / "research/early_cycle_shift/reproducibility/CURRENT_RELEASE_CANDIDATE_POINTER.json"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_historical_v1_d_drive_use_is_explicit_and_not_current_v2() -> None:
    roadmap = _load(ROADMAP)
    historical = roadmap["historical_v1_usage_correction"]
    assert historical["FastCharge"]["historical_training_and_lodo"] is True
    assert historical["ISU_ILCC_Figshare_v2_raw"]["historical_training_and_lodo"] is True
    assert historical["FastCharge"]["current_v2_training"] is False
    assert historical["ISU_ILCC_Figshare_v2_raw"]["current_v2_training"] is False
    state = roadmap["current_scientific_state"]
    assert state["current_analysis_eligible_comparable_families"] == 0
    assert state["current_model_ready_families"] == 0
    assert state["interval_holdout_families"] == 0


def test_roadmap_has_deduplicated_roles_and_no_one_shot_plan() -> None:
    roadmap = _load(ROADMAP)
    assert roadmap["no_one_shot_40gb_training"] is True
    by_family = {}
    for row in roadmap["rows"]:
        family = row["source_family_id"]
        if family and family not in {"not established", "not applicable"}:
            by_family.setdefault(family, []).append(row["object"])
    assert len(by_family["MATR_A123_FASTCHARGE"]) == 1
    assert len(by_family["UCONN_ISU_ILCC_AGING"]) == 1
    assert roadmap["priority_order"][0] == "SNL_COMMERCIAL_18650"


def test_current_boundary_links_roadmap_and_keeps_tongji_sealed() -> None:
    boundary = _load(BOUNDARY)
    assert boundary["roadmap"].endswith("D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V1_20260827.json")
    assert boundary["lineage_erratum"].endswith("D_LFPDATA_LINEAGE_ERRATUM_R1_20260827.json")
    assert boundary["corrected_root_matlab_role"]["source_family_id"] == "MATR_A123_FASTCHARGE"
    assert boundary["corrected_root_matlab_role"]["source_family_increment"] == 0
    assert boundary["role_rules"]["tongji_is_never_training"] is True
    assert boundary["current_scientific_state"]["current_analysis_eligible_comparable_families"] == 0
    assert boundary["current_scientific_state"]["current_model_ready_families"] == 0
    assert boundary["current_scientific_state"]["interval_holdout_families"] == 0


def test_root_matlab_lineage_erratum_deduplicates_to_matr_without_numeric_access() -> None:
    erratum = _load(LINEAGE)
    correction = erratum["correction"]
    assert correction["source_family_id"] == "MATR_A123_FASTCHARGE"
    assert correction["role"] == "historical_family_representation_not_new_candidate"
    assert correction["source_family_increment"] == 0
    assert correction["comparable_family_increment"] == 0
    assert correction["model_ready_increment"] == 0
    assert erratum["scientific_boundaries"]["numeric_qualification"] is False
    assert erratum["scientific_boundaries"]["current_scientific_increment"] == 0
    objects = erratum["objects"]
    assert len(objects) == 5
    assert {obj["mapped_source_family_id"] for obj in objects} == {"MATR_A123_FASTCHARGE"}
    assert all(obj["payload_values_read"] is False for obj in objects)
    assert all(obj["new_family"] is False for obj in objects)
    assert erratum["evidence"]["local_header_inventory"]["sha256"] == (
        "85a63d34b09cd59c338a69338673f4ac473136bab67d56ad52e621c94e6c66e7"
    )


def test_current_release_boundary_preserves_historical_d_drive_training_fact() -> None:
    pointer = _load(RELEASE_POINTER)
    manifest_path = ROOT / pointer["current_manifest"]["path"]
    manifest = _load(manifest_path)
    assert hashlib.sha256(manifest_path.read_bytes()).hexdigest() == pointer["current_manifest"]["sha256"]
    assert manifest["manifest_id"] == pointer["current_manifest"]["path"].split("/")[-1].removesuffix(".json")
    assert "historical V1 D-drive FastCharge/MATR+ISU used" in pointer["scientific_boundary"]
    boundary = manifest["data_boundary"]
    assert "entered the authorized MATR+ISU complete-case training/LODO release" in boundary
    assert "no D-drive source is promoted to comparable/model-ready/holdout evidence" in boundary
    included_paths = {entry["path"] for entry in manifest["included_files"].values()}
    assert "research/early_cycle_shift/reproducibility/D_LFPDATA_LINEAGE_ERRATUM_R1_20260827.json" in included_paths
    assert "research/early_cycle_shift/reproducibility/D_LFPDATA_USAGE_BOUNDARY_CURRENT_R3_20260827.json" in included_paths
    assert "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V29_20260827.md" in included_paths
