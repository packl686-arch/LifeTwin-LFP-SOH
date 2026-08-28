"""Validation and hashing for the prospective LifeTwin Q1 V2 protocol bundle."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any


CANONICAL_FILES = (
    "PROTOCOL_V2_0_20260823.md",
    "PROTOCOL_V2_0_20260823.json",
    "KNOWN_INFORMATION_AT_FREEZE_V2_0_20260823.md",
    "SOURCE_ROLE_LOCK_V2_0_20260823.csv",
    "LOCAL_DATA_SOURCE_AUDIT_V0_20260823.md",
    "BASELINE_AND_SURVIVAL_METRIC_SPEC_V2_0_20260823.md",
    "DATA_ACQUISITION_PLAN_V2_0_20260823.md",
)

AMENDMENT_A1_FILES = (
    "PROTOCOL_V2_0_AMENDMENT_A1_PRIOR_EXPOSURE_20260823.md",
    "PROTOCOL_V2_0_AMENDMENT_A1_20260823.json",
    "SOURCE_ROLE_LOCK_V2_0A1_OVERLAY_20260823.csv",
)

AMENDMENT_A2_FILES = (
    "PROTOCOL_V2_0_AMENDMENT_A2_SOURCE_EXPANSION_20260823.md",
    "PROTOCOL_V2_0_AMENDMENT_A2_20260823.json",
    "SOURCE_ROLE_LOCK_V2_0A2_OVERLAY_20260823.csv",
)

AMENDMENT_A3_FILES = (
    "PROTOCOL_V2_0_AMENDMENT_A3_MICHIGAN_CROSSWALK_20260823.md",
    "PROTOCOL_V2_0_AMENDMENT_A3_20260823.json",
    "SOURCE_ROLE_LOCK_V2_0A3_OVERLAY_20260823.csv",
)


class ProtocolValidationError(ValueError):
    """Raised when a frozen protocol invariant is violated."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ProtocolValidationError(message)


def validate_protocol_bundle(protocol_dir: Path) -> dict[str, Any]:
    """Validate scientific role locks and return a deterministic receipt payload."""

    protocol_dir = protocol_dir.resolve()
    missing = [name for name in CANONICAL_FILES if not (protocol_dir / name).is_file()]
    _require(not missing, f"missing canonical files: {missing}")

    protocol_path = protocol_dir / "PROTOCOL_V2_0_20260823.json"
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    _require(protocol["protocol_id"] == "LIFETWIN_Q1_V2_0_20260823", "protocol id")
    _require(protocol["landmarks"] == {"primary": 100, "secondary": 50}, "landmarks")
    _require(protocol["registration_boundary"]["v1"] == "post_result_redesign", "V1 boundary")
    _require(
        protocol["registration_boundary"]["new_v2_numeric_outcomes"] == "prospective",
        "V2 prospective boundary",
    )
    _require(not protocol["registration_boundary"]["matr_and_isu_can_be_confirmation"], "seen sources")

    source_gate = protocol["source_gate"]
    _require(source_gate["minimum_evaluable_development_families"] >= 4, "development gate")
    _require(source_gate["minimum_untouched_holdout_families"] >= 2, "holdout gate")
    _require(source_gate["minimum_observed_post_p100_events_per_primary_family"] >= 25, "event gate")
    _require(not source_gate["seeds_are_source_replicates"], "seed independence")

    primary = protocol["primary_outcome"]
    _require(primary["landmark"] == 100, "primary landmark")
    _require(primary["coverage"] == 0.80, "primary coverage")
    _require(primary["independent_unit"] == "source_family", "primary unit")
    _require(
        primary["loss"] == "right_censored_discrete_time_log_loss",
        "primary censoring-aware loss",
    )

    estimands = {row["name"] for row in protocol["source_level_estimands"]}
    required_estimands = {
        "mean_family_effect",
        "probability_of_benefit",
        "probability_of_harmful_family",
        "upper_tail_family_effect",
        "worst_observed_family",
        "new_family_prediction_interval",
    }
    _require(required_estimands <= estimands, "source distribution estimands")

    tongji = protocol["tongji"]
    _require(not tongji["model_input_opened"], "Tongji input must remain closed")
    _require(not tongji["individual_truth_opened"], "Tongji truth must remain closed")
    _require(not tongji["scored"], "Tongji must remain unscored")
    _require(not tongji["externally_blinded"], "Tongji evidence grade")

    with (protocol_dir / "SOURCE_ROLE_LOCK_V2_0_20260823.csv").open(
        encoding="utf-8", newline=""
    ) as stream:
        rows = list(csv.DictReader(stream))
    family_ids = [row["source_family_id"] for row in rows]
    _require(len(family_ids) == len(set(family_ids)), "duplicate source family id")
    by_family = {row["source_family_id"]: row for row in rows}
    for family in ("MATR_A123_FASTCHARGE", "UCONN_ISU_ILCC_AGING"):
        _require(by_family[family]["v2_role"] == "development_seen", f"{family} role")
    tongji_row = by_family["TONGJI_COMMERCIAL_18650"]
    _require(tongji_row["v2_role"] == "untouched_holdout_1", "Tongji role")
    _require(tongji_row["model_input_opened_as_holdout"] == "false", "Tongji input row")
    _require(tongji_row["individual_truth_opened_as_holdout"] == "false", "Tongji truth row")

    qualified_development = sum(
        row["v2_role"].startswith("development")
        and row["counts_toward_primary_gate_now"] == "true"
        for row in rows
    )
    qualified_holdout = sum(
        row["v2_role"].startswith("untouched_holdout")
        and row["counts_toward_primary_gate_now"] == "true"
        for row in rows
    )
    source_gate_passed = (
        qualified_development >= source_gate["minimum_evaluable_development_families"]
        and qualified_holdout >= source_gate["minimum_untouched_holdout_families"]
    )
    _require(not source_gate_passed, "receipt must not falsely claim current source readiness")

    hashes = {name: _sha256(protocol_dir / name) for name in CANONICAL_FILES}
    bundle_material = "".join(f"{name}\0{hashes[name]}\n" for name in sorted(hashes))
    bundle_sha256 = hashlib.sha256(bundle_material.encode("utf-8")).hexdigest()

    return {
        "protocol_id": protocol["protocol_id"],
        "freeze_time": protocol["freeze_time"],
        "bundle_sha256": bundle_sha256,
        "files": hashes,
        "assertions": {
            "json_valid": True,
            "p100_primary_p50_secondary": True,
            "right_censoring_primary": True,
            "source_distribution_estimands_present": True,
            "matr_isu_development_only": True,
            "tongji_input_closed": True,
            "tongji_truth_closed": True,
            "tongji_unscored": True,
            "seeds_not_source_replicates": True,
            "current_source_gate_passed": source_gate_passed,
        },
        "current_counts": {
            "qualified_evaluable_development_families": qualified_development,
            "qualified_untouched_holdout_families": qualified_holdout,
        },
        "decision": "protocol_frozen_source_qualification_may_continue_formal_training_and_holdout_scoring_no_go",
    }


def write_protocol_receipt(protocol_dir: Path, output_path: Path) -> dict[str, Any]:
    receipt = validate_protocol_bundle(protocol_dir)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return receipt


def validate_amendment_a1(protocol_dir: Path) -> dict[str, Any]:
    """Validate the forward-only NASA prior-exposure correction."""

    protocol_dir = protocol_dir.resolve()
    base_receipt_path = protocol_dir / "PROTOCOL_V2_0_FREEZE_RECEIPT.json"
    _require(base_receipt_path.is_file(), "base receipt missing")
    base_receipt = json.loads(base_receipt_path.read_text(encoding="utf-8"))
    live_base = validate_protocol_bundle(protocol_dir)
    _require(
        live_base["bundle_sha256"] == base_receipt["bundle_sha256"],
        "base protocol changed after freeze",
    )

    missing = [name for name in AMENDMENT_A1_FILES if not (protocol_dir / name).is_file()]
    _require(not missing, f"missing amendment files: {missing}")
    amendment = json.loads(
        (protocol_dir / "PROTOCOL_V2_0_AMENDMENT_A1_20260823.json").read_text(
            encoding="utf-8"
        )
    )
    _require(
        amendment["base_bundle_sha256"] == base_receipt["bundle_sha256"],
        "amendment base hash",
    )
    correction = amendment["correction"]
    _require(correction["source_family_id"] == "NASA_AMES_18650", "amended family")
    _require(correction["old_value"] == "false", "amendment old value")
    _require("partial_four_cell" in correction["new_value"], "prior exposure scope")
    _require(
        not correction["new_large_mat_numeric_values_opened_before_amendment"],
        "new MAT access timing",
    )
    effects = amendment["effects"]
    for key in (
        "nasa_role_change",
        "nasa_can_be_holdout",
        "source_gate_change",
        "endpoint_change",
        "metric_change",
        "success_rule_change",
        "tongji_input_change",
        "tongji_truth_change",
        "tongji_scoring_change",
    ):
        _require(effects[key] is False, f"amendment cannot change {key}")

    with (protocol_dir / "SOURCE_ROLE_LOCK_V2_0A1_OVERLAY_20260823.csv").open(
        encoding="utf-8", newline=""
    ) as stream:
        overlay = list(csv.DictReader(stream))
    _require(len(overlay) == 1, "amendment overlay row count")
    _require(overlay[0]["source_family_id"] == "NASA_AMES_18650", "overlay family")
    _require(overlay[0]["role_change"] == "false", "overlay role change")
    _require(overlay[0]["source_gate_change"] == "false", "overlay gate change")

    hashes = {name: _sha256(protocol_dir / name) for name in AMENDMENT_A1_FILES}
    material = base_receipt["bundle_sha256"] + "\n" + "".join(
        f"{name}\0{hashes[name]}\n" for name in sorted(hashes)
    )
    return {
        "amendment_id": amendment["amendment_id"],
        "base_bundle_sha256": base_receipt["bundle_sha256"],
        "amendment_bundle_sha256": hashlib.sha256(material.encode("utf-8")).hexdigest(),
        "files": hashes,
        "assertions": {
            "base_bundle_unchanged": True,
            "nasa_prior_exposure_corrected": True,
            "nasa_still_development_only": True,
            "source_gate_unchanged": True,
            "tongji_boundary_unchanged": True,
        },
        "decision": "forward_correction_valid_nasa_qualification_may_continue_as_prior_exposed_development",
    }


def write_amendment_a1_receipt(protocol_dir: Path, output_path: Path) -> dict[str, Any]:
    receipt = validate_amendment_a1(protocol_dir)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return receipt


def validate_amendment_a2(protocol_dir: Path) -> dict[str, Any]:
    """Validate the post-NASA, pre-new-source expansion amendment."""

    protocol_dir = protocol_dir.resolve()
    base_receipt = json.loads(
        (protocol_dir / "PROTOCOL_V2_0_FREEZE_RECEIPT.json").read_text(
            encoding="utf-8"
        )
    )
    live_base = validate_protocol_bundle(protocol_dir)
    _require(
        live_base["bundle_sha256"] == base_receipt["bundle_sha256"],
        "base protocol changed before A2",
    )
    a1_receipt = json.loads(
        (protocol_dir / "PROTOCOL_V2_0_AMENDMENT_A1_RECEIPT.json").read_text(
            encoding="utf-8"
        )
    )
    live_a1 = validate_amendment_a1(protocol_dir)
    _require(
        live_a1["amendment_bundle_sha256"]
        == a1_receipt["amendment_bundle_sha256"],
        "A1 changed before A2",
    )

    missing = [name for name in AMENDMENT_A2_FILES if not (protocol_dir / name).is_file()]
    _require(not missing, f"missing A2 files: {missing}")
    amendment = json.loads(
        (protocol_dir / "PROTOCOL_V2_0_AMENDMENT_A2_20260823.json").read_text(
            encoding="utf-8"
        )
    )
    _require(amendment["amendment_id"] == "LIFETWIN_Q1_V2_0_A2_20260823", "A2 id")
    _require(
        amendment["timing_class"]
        == "post_qualification_result_amendment_before_new_source_numeric_outcomes",
        "A2 timing class",
    )
    _require(
        amendment["base_protocol_bundle_sha256"] == base_receipt["bundle_sha256"],
        "A2 base hash",
    )
    _require(
        amendment["amendment_a1_bundle_sha256"]
        == a1_receipt["amendment_bundle_sha256"],
        "A2 A1 hash",
    )

    trigger = amendment["trigger"]
    project_root = protocol_dir.parents[2]
    trigger_path = project_root / trigger["qualification_output"]
    _require(trigger_path.is_file(), "NASA A2 trigger output missing")
    _require(_sha256(trigger_path) == trigger["qualification_output_sha256"], "NASA trigger hash")
    trigger_payload = json.loads(trigger_path.read_text(encoding="utf-8"))
    _require(trigger_payload["counts"]["p100_at_risk_cells"] == 7, "NASA at-risk count")
    _require(trigger_payload["counts"]["p100_observed_events"] == 3, "NASA event count")
    _require(not trigger_payload["gate"]["nasa_family_qualified"], "NASA gate failure")
    _require(not trigger["gate_passed"], "A2 trigger gate status")

    families = {row["source_family_id"]: row for row in amendment["new_source_families"]}
    _require(
        set(families)
        == {
            "MICHIGAN_BATTERY_LAB_NMC",
            "SDU_MULTI_STAGE_NMC",
            "FARASIS_COMMERCIAL_NMC",
        },
        "A2 new family set",
    )
    michigan = families["MICHIGAN_BATTERY_LAB_NMC"]
    _require(len(michigan["campaign_ids"]) == 2, "Michigan campaign count")
    _require(michigan["all_campaigns_joint_outer_holdout"], "Michigan joint fold")
    _require(michigan["counts_as_one_source_family"], "Michigan family count")
    for row in families.values():
        _require(
            not row["numeric_cycle_or_capacity_outcomes_opened_locally_before_amendment"],
            f"{row['source_family_id']} numeric timing",
        )
        _require(not row["imported_life_labels_allowed"], "imported labels forbidden")

    effects = amendment["effects"]
    _require(effects["source_registry_change"], "A2 registry change")
    _require(effects["acquisition_order_change"], "A2 order change")
    for key in (
        "source_family_definition_change_for_existing_sources",
        "minimum_development_family_gate_change",
        "minimum_holdout_family_gate_change",
        "minimum_event_gate_change",
        "endpoint_change",
        "landmark_change",
        "metric_change",
        "estimand_change",
        "success_rule_change",
        "tongji_input_change",
        "tongji_truth_change",
        "tongji_scoring_change",
        "training_authorized_now",
    ):
        _require(effects[key] is False, f"A2 cannot change {key}")

    stanford = amendment["stanford_download_state_at_amendment"]
    _require(stanford["partial_bytes_downloaded"] == 18_079_744, "Stanford partial bytes")
    _require(not stanford["archive_members_listed_or_opened"], "Stanford member timing")
    _require(not stanford["numeric_outcomes_opened"], "Stanford outcome timing")

    with (protocol_dir / "SOURCE_ROLE_LOCK_V2_0A2_OVERLAY_20260823.csv").open(
        encoding="utf-8", newline=""
    ) as stream:
        overlay = list(csv.DictReader(stream))
    _require(len(overlay) == 4, "A2 overlay row count")
    by_family = {row["source_family_id"]: row for row in overlay}
    _require(by_family["NASA_AMES_18650"]["counts_toward_primary_gate_now"] == "false", "NASA failed overlay")
    _require(
        by_family["MICHIGAN_BATTERY_LAB_NMC"]["requires_joint_family_holdout"]
        == "true",
        "Michigan joint overlay",
    )
    _require(
        all(row["imported_life_labels_allowed"] == "false" for row in overlay),
        "A2 overlay imported labels",
    )

    hashes = {name: _sha256(protocol_dir / name) for name in AMENDMENT_A2_FILES}
    material = a1_receipt["amendment_bundle_sha256"] + "\n" + "".join(
        f"{name}\0{hashes[name]}\n" for name in sorted(hashes)
    )
    return {
        "amendment_id": amendment["amendment_id"],
        "base_protocol_bundle_sha256": base_receipt["bundle_sha256"],
        "amendment_a1_bundle_sha256": a1_receipt["amendment_bundle_sha256"],
        "amendment_a2_bundle_sha256": hashlib.sha256(material.encode("utf-8")).hexdigest(),
        "files": hashes,
        "assertions": {
            "post_qualification_timing_disclosed": True,
            "nasa_failed_gate_preserved": True,
            "michigan_two_campaigns_one_family": True,
            "new_source_outcomes_unopened": True,
            "imported_life_labels_forbidden": True,
            "endpoint_and_gates_unchanged": True,
            "tongji_boundary_unchanged": True,
            "training_still_no_go": True,
        },
        "decision": "a2_valid_new_source_qualification_may_continue_training_and_holdout_scoring_no_go",
    }


def write_amendment_a2_receipt(protocol_dir: Path, output_path: Path) -> dict[str, Any]:
    receipt = validate_amendment_a2(protocol_dir)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return receipt


def validate_amendment_a3(protocol_dir: Path) -> dict[str, Any]:
    """Validate the README-only Michigan representation correction."""

    protocol_dir = protocol_dir.resolve()
    a2_receipt_path = protocol_dir / "PROTOCOL_V2_0_AMENDMENT_A2_RECEIPT.json"
    _require(a2_receipt_path.is_file(), "A2 receipt missing before A3")
    a2_receipt = json.loads(a2_receipt_path.read_text(encoding="utf-8"))
    live_a2 = validate_amendment_a2(protocol_dir)
    _require(
        live_a2["amendment_a2_bundle_sha256"]
        == a2_receipt["amendment_a2_bundle_sha256"],
        "A2 changed before A3",
    )
    missing = [name for name in AMENDMENT_A3_FILES if not (protocol_dir / name).is_file()]
    _require(not missing, f"missing A3 files: {missing}")
    amendment = json.loads(
        (protocol_dir / "PROTOCOL_V2_0_AMENDMENT_A3_20260823.json").read_text(
            encoding="utf-8"
        )
    )
    _require(amendment["amendment_id"] == "LIFETWIN_Q1_V2_0_A3_20260823", "A3 id")
    _require(
        amendment["timing_class"]
        == "readme_only_crosswalk_correction_before_michigan_archive_member_or_numeric_access",
        "A3 timing",
    )
    _require(
        amendment["amendment_a2_bundle_sha256"]
        == a2_receipt["amendment_a2_bundle_sha256"],
        "A3 A2 hash",
    )
    readme = amendment["readme_snapshot"]
    _require(readme["size_bytes"] == 17_166, "A3 README size")
    _require(readme["md5"] == "f1b28ff26d2cbb1e81455518be9b0e23", "A3 README md5")
    _require(
        readme["sha256"]
        == "eb2eef9aa5bea0af47874afb73ba64243488fe364fd8e4d70d464b16c8310840",
        "A3 README sha256",
    )
    _require(not readme["numeric_outcomes_contained"], "A3 README numeric boundary")
    known = amendment["known_at_correction"]
    for key in (
        "mich_or_mich_exp_archive_members_listed",
        "mich_or_mich_exp_members_extracted",
        "mich_or_mich_exp_objects_deserialized",
        "michigan_cycle_or_capacity_values_read",
        "michigan_imported_life_labels_read",
    ):
        _require(known[key] is False, f"A3 timing field {key}")
    _require(known["batterylife_mich_readme_count"] == 40, "MICH README count")
    _require(known["batterylife_mich_exp_readme_count"] == 12, "MICH_EXP README count")

    roles = {row["archive"]: row for row in amendment["corrected_representation_roles"]}
    _require(set(roles) == {"MICH.zip", "MICH_EXP.zip"}, "A3 archive set")
    _require(roles["MICH.zip"]["expected_processed_cell_count"] == 40, "MICH count")
    _require(
        roles["MICH.zip"]["qualification_role"]
        == "prospective_development_candidate",
        "MICH role",
    )
    _require(roles["MICH_EXP.zip"]["expected_processed_cell_count"] == 12, "MICH_EXP count")
    _require(
        roles["MICH_EXP.zip"]["qualification_role"]
        == "excluded_pending_authoritative_crosswalk",
        "MICH_EXP exclusion",
    )
    _require(amendment["source_family_count"] == 1, "Michigan source family count")
    _require(not amendment["imported_life_labels_allowed"], "Michigan imported labels")
    effects = amendment["effects"]
    _require(effects["representation_crosswalk_correction"], "A3 correction class")
    for key, value in effects.items():
        if key != "representation_crosswalk_correction":
            _require(value is False, f"A3 cannot change {key}")

    with (protocol_dir / "SOURCE_ROLE_LOCK_V2_0A3_OVERLAY_20260823.csv").open(
        encoding="utf-8", newline=""
    ) as stream:
        overlay = list(csv.DictReader(stream))
    _require(len(overlay) == 2, "A3 overlay row count")
    _require({row["archive"] for row in overlay} == {"MICH.zip", "MICH_EXP.zip"}, "A3 overlay archives")
    _require(all(row["source_family_id"] == "MICHIGAN_BATTERY_LAB_NMC" for row in overlay), "A3 one family")
    _require(all(row["counts_toward_primary_gate_now"] == "false" for row in overlay), "A3 current gate")
    _require(all(row["imported_life_labels_allowed"] == "false" for row in overlay), "A3 label boundary")

    hashes = {name: _sha256(protocol_dir / name) for name in AMENDMENT_A3_FILES}
    material = a2_receipt["amendment_a2_bundle_sha256"] + "\n" + "".join(
        f"{name}\0{hashes[name]}\n" for name in sorted(hashes)
    )
    return {
        "amendment_id": amendment["amendment_id"],
        "amendment_a2_bundle_sha256": a2_receipt["amendment_a2_bundle_sha256"],
        "amendment_a3_bundle_sha256": hashlib.sha256(material.encode("utf-8")).hexdigest(),
        "files": hashes,
        "assertions": {
            "readme_only_timing": True,
            "mich_40_candidate": True,
            "mich_exp_12_excluded_pending_crosswalk": True,
            "michigan_one_source_family": True,
            "imported_life_labels_forbidden": True,
            "scientific_gates_unchanged": True,
            "training_still_no_go": True,
        },
        "decision": "a3_valid_mich_zip_metadata_audit_may_continue_no_numeric_until_source_rule_freeze",
    }


def write_amendment_a3_receipt(protocol_dir: Path, output_path: Path) -> dict[str, Any]:
    receipt = validate_amendment_a3(protocol_dir)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return receipt
