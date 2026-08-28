from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from lifetwin.data.integrity import canonical_json_sha256
from scripts.validate_early_cycle_qualification import EXPECTED_COLUMNS


ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "research" / "early_cycle_shift"


def _rows(filename: str) -> list[dict[str, str]]:
    with (RESEARCH / filename).open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def test_registry_current_gate_counts_are_fail_closed() -> None:
    registry = _rows("DATASET_ELIGIBILITY_REGISTRY_V0.csv")

    assert len(registry) == 15
    assert len({row["campaign_id"] for row in registry}) == 15
    assert {
        row["campaign_id"]
        for row in registry
        if row["qualified_as_lodo_fold_now"] == "true"
    } == {
        "MATR_SEVERSON_FASTCHARGE_2019",
        "ISU_ILCC_2024",
        "TONGJI_MULTI_CHEM_2022",
    }
    assert not any(row["confirmation_eligible_now"] == "true" for row in registry)

    conditional_lfp_families = {
        row["source_family_id"]
        for row in registry
        if row["chemistry"].startswith("LFP")
        and row["gate_status"].startswith("conditional")
    }
    assert conditional_lfp_families == {"UCONN_ISU_ILCC_AGING"}


def test_interim_data_gate_status_matches_registry_and_stays_no_go() -> None:
    status_path = RESEARCH / "INTERIM_DATA_GATE_STATUS_20260823_A2.json"
    status = json.loads(status_path.read_text(encoding="utf-8"))
    payload = dict(status)
    expected_content_hash = payload.pop("status_content_sha256")

    assert canonical_json_sha256(payload) == expected_content_hash
    assert status["fully_qualified_original_campaigns"] == 3
    assert status["qualified_development_source_families"] == 3
    assert status["qualified_lfp_source_families"] == 1
    assert status["additional_qualified_independent_families_required"] == 0
    assert status["source_count_gate_passed"] is True
    assert status["multi_chemistry_protocol_revision_frozen"] is False
    assert status["family_lodo_split_frozen"] is False
    assert status["process_sealed_holdout_ready"] is False
    assert status["development_label_release_ready"] is False
    assert status["locked_confirmation_ready"] == 0
    assert status["training_authorized"] is False
    assert status["formal_lodo_authorized"] is False
    assert status["confirmation_scoring_authorized"] is False
    assert {
        item["campaign_id"] for item in status["qualified_campaigns"]
    } == {
        "MATR_SEVERSON_FASTCHARGE_2019",
        "ISU_ILCC_2024",
        "TONGJI_MULTI_CHEM_2022",
    }


def test_every_candidate_original_campaign_has_a_lineage_mapping() -> None:
    registry = _rows("DATASET_ELIGIBILITY_REGISTRY_V0.csv")
    crosswalk = _rows("SOURCE_LINEAGE_CROSSWALK_V0.csv")

    candidate_campaigns = {
        row["campaign_id"]
        for row in registry
        if row["provisionally_distinct_original_source"] == "true"
    }
    mapped_campaigns = {
        row["campaign_id"]
        for row in crosswalk
        if row["campaign_id"]
        not in {"unresolved_to_matr_campaign", "not_an_original_campaign"}
    }
    assert len(candidate_campaigns) == 12
    assert candidate_campaigns <= mapped_campaigns
    assert len({row["alias_name"] for row in crosswalk}) == len(crosswalk)


def test_uconn_related_campaigns_remain_joint_family_holdout() -> None:
    registry = _rows("DATASET_ELIGIBILITY_REGISTRY_V0.csv")
    related = [
        row for row in registry if row["source_family_id"] == "UCONN_ISU_ILCC_AGING"
    ]

    assert {row["campaign_id"] for row in related} == {
        "UCONN_ISU_ILCC_LFP_2025",
        "UCONN_MATHWORKS_LFP_SECOND_LIFE_2025",
        "ISU_ILCC_2024",
    }
    assert all(row["requires_joint_family_holdout"] == "true" for row in related)
    qualification_by_campaign = {
        row["campaign_id"]: row["qualified_as_lodo_fold_now"] for row in related
    }
    assert qualification_by_campaign == {
        "UCONN_ISU_ILCC_LFP_2025": "false",
        "UCONN_MATHWORKS_LFP_SECOND_LIFE_2025": "false",
        "ISU_ILCC_2024": "true",
    }


def test_uconn_public_inventory_is_not_misrepresented_as_snapshot() -> None:
    inventory = _rows("UCONN_PUBLIC_FILE_INVENTORY_20260822.csv")
    counts: dict[str, int] = {}
    for row in inventory:
        counts[row["campaign_id"]] = counts.get(row["campaign_id"], 0) + 1

    assert counts == {
        "UCONN_ISU_ILCC_LFP_2025": 7,
        "UCONN_MATHWORKS_LFP_SECOND_LIFE_2025": 9,
    }
    assert all(row["exact_bytes_verified"] == "false" for row in inventory)
    assert all(row["content_hash_status"] == "missing" for row in inventory)
    assert all(row["individual_outcomes_accessed"] == "false" for row in inventory)
    assert all(
        row["content_access_status"] in {"not_attempted", "http_403_no_content"}
        for row in inventory
    )


def test_qualification_template_header_matches_validator() -> None:
    header = (RESEARCH / "QUALIFICATION_SUMMARY_TEMPLATE.csv").read_text(
        encoding="utf-8-sig"
    ).splitlines()[0]
    assert tuple(next(csv.reader([header]))) == EXPECTED_COLUMNS


def test_access_log_event_ids_are_unique_and_disclose_uconn_metadata() -> None:
    access_log = _rows("DATA_ACCESS_LOG_20260822.csv")

    assert len(access_log) >= 9
    assert len({row["event_id"] for row in access_log}) == len(access_log)
    assert any(
        "UCONN_ISU_ILCC_LFP_2025" in row["campaign_id"]
        and row["outcome_exposure_level"].startswith("public_aggregate")
        for row in access_log
    )


def test_multi_chem_metadata_audits_do_not_overstate_qualification() -> None:
    isu_rule_path = RESEARCH / "ISU_ILCC_QUALIFICATION_RULE_V0.json"
    isu_rule = json.loads(isu_rule_path.read_text(encoding="utf-8"))
    identity_commitment_path = RESEARCH / "ISU_ILCC_IDENTITY_COMMITMENT_V0.json"
    identity_commitment = json.loads(
        identity_commitment_path.read_text(encoding="utf-8")
    )
    tongji = json.loads(
        (RESEARCH / "TONGJI_ZENODO_6405084_METADATA_AUDIT_V0.json").read_text(
            encoding="utf-8"
        )
    )
    rwth = json.loads(
        (RESEARCH / "RWTH_818642_METADATA_AUDIT_V0.json").read_text(
            encoding="utf-8"
        )
    )
    stanford = json.loads(
        (RESEARCH / "STANFORD_FORMATION_METADATA_AUDIT_V0.json").read_text(
            encoding="utf-8"
        )
    )

    assert hashlib.sha256(isu_rule_path.read_bytes()).hexdigest() == (
        "7810cb6377f5f3970bc69ab74d3d4c89d0dac237502d978a9a8984d6e0b127a8"
    )
    assert isu_rule["rule_frozen_before_raw_member_payload_access"] is True
    assert isu_rule["qualification_gates"][
        "minimum_observed_l80_after_landmark_per_prefix"
    ] == 25
    assert isu_rule["custody"]["counts_as_lfp_source_family"] is False
    assert isu_rule["pre_rule_outcome_access_assertions"][
        "raw_rpt_member_payload_open_count"
    ] == 0
    commitment_payload = dict(identity_commitment)
    commitment_hash = commitment_payload.pop("commitment_content_sha256")
    assert canonical_json_sha256(commitment_payload) == commitment_hash
    assert identity_commitment["identity_count"] == 251
    assert identity_commitment["individual_identifiers_exported"] is False
    assert identity_commitment["raw_archive_member_open_count_at_freeze"] == 0

    assert tongji["official_record"]["license_id"] == "cc-by-4.0"
    assert tongji["primary_paper"]["published_total_cell_count"] == 130
    assert tongji["lineage_and_role"]["conservative_source_family_count"] == 1
    assert tongji["access_assertions"]["large_archive_downloaded"] is False
    assert tongji["lineage_and_role"]["qualified_as_lodo_fold_now"] is False

    assert rwth["protocol"]["physical_cell_count"] == 48
    assert "must not be used" in rwth["protocol"]["capacity_semantics_warning"]
    assert rwth["access_assertions"]["raw_zip_downloaded"] is False
    assert rwth["qualification_state"]["qualified_as_lodo_fold_now"] is False

    assert stanford["official_page"]["license_id"] == "CC-BY-NC-4.0"
    assert stanford["primary_paper"]["physical_cells_reported"] == 186
    assert all(
        item["etag_is_cryptographic_file_md5"] is False
        for item in stanford["official_archives"]
    )
    assert stanford["access_assertions"]["archive_downloaded"] is False
    assert stanford["qualification_state"]["qualified_as_lodo_fold_now"] is False


def test_isu_ilcc_passes_source_count_gate_but_not_project_training() -> None:
    snapshot_path = RESEARCH / "ISU_ILCC_RAW_ARCHIVE_SNAPSHOT_V0.json"
    inventory_path = RESEARCH / "ISU_ILCC_RAW_ARCHIVE_INVENTORY_V1.json"
    probe_path = RESEARCH / "ISU_ILCC_STREAMING_MEMBER_PROBE_V0.json"
    summary_path = RESEARCH / "ISU_ILCC_QUALIFICATION_SUMMARY_V0.csv"
    audit_path = RESEARCH / "ISU_ILCC_QUALIFICATION_AUDIT_V0.json"
    validation_path = RESEARCH / "ISU_ILCC_QUALIFICATION_VALIDATION_V0.json"

    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
    probe = json.loads(probe_path.read_text(encoding="utf-8"))
    rows = _rows("ISU_ILCC_QUALIFICATION_SUMMARY_V0.csv")
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    validation = json.loads(validation_path.read_text(encoding="utf-8"))

    assert snapshot["transport_status"] == "complete_verified"
    assert snapshot["assertions"]["zip_member_payload_opened"] is False
    assert snapshot["assertions"]["training_authorized"] is False
    assert inventory["pair_conservation"]["identity_gate_passed"] is True
    assert inventory["pair_conservation"][
        "exact_official_valid_cells_identity_set_match"
    ] is True
    assert inventory["assertions"]["member_payload_opened"] is False
    assert probe["status"] == "streaming_probe_passed_not_a_qualification_result"
    assert probe["assertions"]["all_opened_members_drained_to_eof"] is True
    assert probe["assertions"]["individual_identity_exported"] is False

    assert len(rows) == 2
    assert {row["prefix_p"] for row in rows} == {"50", "100"}
    by_prefix = {row["prefix_p"]: row for row in rows}
    assert int(by_prefix["50"]["physical_cells_total"]) == 251
    assert int(by_prefix["50"]["prefix_complete_count"]) == 251
    assert int(by_prefix["50"]["observed_l80_after_landmark_count"]) == 203
    assert int(by_prefix["50"]["right_censored_count"]) == 46
    assert int(by_prefix["50"]["outcome_missing_count"]) == 2
    assert int(by_prefix["100"]["physical_cells_total"]) == 251
    assert int(by_prefix["100"]["prefix_complete_count"]) == 247
    assert int(by_prefix["100"]["prefix_incomplete_count"]) == 4
    assert int(by_prefix["100"]["observed_l80_after_landmark_count"]) == 203
    assert int(by_prefix["100"]["right_censored_count"]) == 40
    assert int(by_prefix["100"]["outcome_missing_count"]) == 4
    assert all(
        int(row["common_p50_p100_observed_l80_count"]) == 203 for row in rows
    )
    assert all(row["qualification_pass"] == "true" for row in rows)

    assert audit["status"] == "count_gate_passed_pending_project_training_policy"
    assert audit["execution"]["full_snapshot_hash_verification_passes"] == 2
    assert audit["execution"]["independent_landmark_archive_rereads"] == 2
    assert all(
        item["cycling_stream"]["member_count"] == 251
        and item["rpt_stream"]["member_count"] == 251
        for item in audit["execution"]["landmark_passes"]
    )
    assert audit["access_assertions"]["all_opened_members_drained_to_eof"] is True
    assert audit["access_assertions"]["individual_l80_or_followup_exported"] is False
    assert audit["training_authorized"] is False
    assert validation["status"] == "declared_qualified_pending_train_policy_gate"
    assert validation["all_count_gates_pass"] is True
    assert validation["issues"] == []
    assert validation["training_authorized"] is False
    assert validation["formal_lodo_authorized"] is False
    assert validation["confirmation_scoring_authorized"] is False

    expected_hashes = {
        snapshot_path: "387931be96ac4835d12990284a507c57c5a501dd7539453101c137ec11b4b265",
        inventory_path: "7d4ad57923a5099ab5176f16d0c53df4a713bcf405f1764972630c0f8d84352c",
        probe_path: "845d6a3990ac04a2335cba6a2785a6e931095c58efafb479c5fadf778e274099",
        summary_path: "4754305ebf79dbff9d89656a73ab1a08630bf9550fb4b3681c8b9ca25f55b513",
        audit_path: "2834f0b1543bb1771120535cd1c5ba49477f4b760f265fa48bc1a547c3b63d2a",
        validation_path: "2c954dd2e2b7af946a972a808ec0b81d49f28f9d4134bcbc4064c27425527cfa",
    }
    for path, expected_hash in expected_hashes.items():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected_hash


def test_tongji_passes_source_count_gate_but_not_project_training() -> None:
    snapshot_path = RESEARCH / "TONGJI_RAW_ARCHIVE_SNAPSHOT_V0.json"
    inventory_path = RESEARCH / "TONGJI_RAW_ARCHIVE_INVENTORY_V0.json"
    header_path = RESEARCH / "TONGJI_HEADER_SCHEMA_PROBE_V0.json"
    rule_path = RESEARCH / "TONGJI_QUALIFICATION_RULE_V0.json"
    run_plan_path = RESEARCH / "TONGJI_QUALIFICATION_RUN_PLAN_V0.json"
    summary_path = RESEARCH / "TONGJI_QUALIFICATION_SUMMARY_V0.csv"
    audit_path = RESEARCH / "TONGJI_QUALIFICATION_AUDIT_V0.json"
    validation_path = RESEARCH / "TONGJI_QUALIFICATION_VALIDATION_V0.json"
    checkpoint_path = RESEARCH / "TONGJI_P50_QUALIFICATION_CHECKPOINT_V0.json"

    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
    header = json.loads(header_path.read_text(encoding="utf-8"))
    rule = json.loads(rule_path.read_text(encoding="utf-8"))
    run_plan = json.loads(run_plan_path.read_text(encoding="utf-8"))
    rows = _rows("TONGJI_QUALIFICATION_SUMMARY_V0.csv")
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    validation = json.loads(validation_path.read_text(encoding="utf-8"))

    assert snapshot["transport_status"] == "complete_verified"
    assert snapshot["assertions"]["zip_central_directory_opened"] is False
    assert inventory["identity_conservation"]["identity_gate_passed"] is True
    assert inventory["identity_conservation"][
        "total_composite_identity_count"
    ] == 130
    assert header["schema_gate_passed"] is True
    assert header["assertions"]["data_row_read"] is False
    assert rule["rule_frozen_before_first_numeric_csv_data_row_access"] is True
    assert rule["qualification_gates"][
        "minimum_observed_l80_after_landmark_per_prefix"
    ] == 25
    assert rule["qualification_gates"]["three_archives_count_as_one_source_family"]

    run_plan_payload = dict(run_plan)
    run_plan_hash = run_plan_payload.pop("run_plan_content_sha256")
    assert canonical_json_sha256(run_plan_payload) == run_plan_hash
    assert run_plan["policy"]["counts_as_lfp_source_family"] is False
    assert run_plan["policy"]["training_authorized"] is False

    assert len(rows) == 2
    by_prefix = {row["prefix_p"]: row for row in rows}
    assert int(by_prefix["50"]["physical_cells_total"]) == 130
    assert int(by_prefix["50"]["prefix_complete_count"]) == 118
    assert int(by_prefix["50"]["prefix_incomplete_count"]) == 12
    assert int(by_prefix["50"]["at_risk_at_landmark_count"]) == 100
    assert int(by_prefix["50"]["not_at_risk_at_landmark_count"]) == 18
    assert int(by_prefix["50"]["observed_l80_after_landmark_count"]) == 85
    assert int(by_prefix["50"]["right_censored_count"]) == 15
    assert int(by_prefix["100"]["prefix_complete_count"]) == 117
    assert int(by_prefix["100"]["prefix_incomplete_count"]) == 13
    assert int(by_prefix["100"]["at_risk_at_landmark_count"]) == 78
    assert int(by_prefix["100"]["not_at_risk_at_landmark_count"]) == 39
    assert int(by_prefix["100"]["observed_l80_after_landmark_count"]) == 63
    assert int(by_prefix["100"]["right_censored_count"]) == 15
    assert all(
        int(row["common_p50_p100_observed_l80_count"]) == 63 for row in rows
    )
    assert all(row["qualification_pass"] == "true" for row in rows)

    assert audit["status"] == "count_gate_passed_pending_project_training_policy"
    assert audit["execution"]["full_snapshot_hash_verification_passes"] == 2
    assert audit["execution"]["independent_landmark_archive_rereads"] == 2
    assert all(
        item["stream_audit"]["member_count"] == 130
        and item["stream_audit"]["all_members_drained_to_eof"] is True
        for item in audit["execution"]["landmark_passes"]
    )
    assert audit["access_assertions"]["individual_identity_exported"] is False
    assert audit["access_assertions"][
        "individual_l80_or_followup_exported"
    ] is False
    assert audit["training_authorized"] is False
    assert validation["status"] == "declared_qualified_pending_train_policy_gate"
    assert validation["all_count_gates_pass"] is True
    assert validation["issues"] == []
    assert validation["training_authorized"] is False
    assert validation["formal_lodo_authorized"] is False
    assert validation["confirmation_scoring_authorized"] is False

    expected_hashes = {
        snapshot_path: "0cb2f49b522109fd1dd6d9be7c1f5d5054fab17142fb14b0ec0d0e62d2f581d8",
        inventory_path: "ef3ea0212ee0fb3ac73aac6e859aec4b153765111b432741b7cdd480959ebe0d",
        header_path: "60fddd3706c7bdfe68d4f9f21cfdfab5ead5f14488429e1f7aeece1a2b25e29c",
        rule_path: "6ad3ac6d7ffdc5cb7e57f51d3ac7c85547b1b64fda594e7cce1c21a291418636",
        run_plan_path: "1ba0968d18dc643f064323d15de01015d24193d852783ae31c495f5b40ce7284",
        summary_path: "3b3db1d0d1f2bb92d98a76dee3b1810121d244e51c97e05000571213eee573d9",
        audit_path: "40e7ab0e61c8ada5b32a59f667fd2dc80f213d61c68e47bc254aa398358c005b",
        validation_path: "5f6e0e43d33f4d857c872cd56aa97aecd9b4eb5197954997525b6507ec76406d",
        checkpoint_path: "992b108d22e191abb7a952054b7ba07c1481fe7b13b0fa7e7f374708ccb3dc72",
    }
    for path, expected_hash in expected_hashes.items():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected_hash


def test_multi_chemistry_route_and_source_roles_are_frozen_no_go() -> None:
    amendment_path = RESEARCH / "MULTI_CHEMISTRY_ROUTE_AMENDMENT_V0.json"
    role_lock_path = RESEARCH / "SOURCE_FAMILY_ROLE_LOCK_V0.csv"
    amendment = json.loads(amendment_path.read_text(encoding="utf-8"))
    roles = _rows("SOURCE_FAMILY_ROLE_LOCK_V0.csv")

    amendment_payload = dict(amendment)
    amendment_hash = amendment_payload.pop("amendment_content_sha256")
    assert canonical_json_sha256(amendment_payload) == amendment_hash
    assert amendment_hash == (
        "e1ed489608ffadaf8a73f2a0fbaa913ab148b9f786f0c1fc1922e18b53c08582"
    )
    assert hashlib.sha256(amendment_path.read_bytes()).hexdigest() == (
        "f2e1885f2a341a2f6a950182da7688baf2a77927f2bdd19ab1fd6e58d7f0a9e5"
    )
    assert hashlib.sha256(role_lock_path.read_bytes()).hexdigest() == (
        "1d8ced2759caffa3081299f69ec537839fb9e652a6b0ec3d647ea3e9e9a9f26f"
    )

    assert len(roles) == 3
    by_campaign = {row["campaign_id"]: row for row in roles}
    assert set(by_campaign) == {
        "MATR_SEVERSON_FASTCHARGE_2019",
        "ISU_ILCC_2024",
        "TONGJI_MULTI_CHEM_2022",
    }
    assert {
        row["source_family_id"]
        for row in roles
        if row["project_role"] == "development"
    } == {"MATR_A123_FASTCHARGE", "UCONN_ISU_ILCC_AGING"}
    tongji = by_campaign["TONGJI_MULTI_CHEM_2022"]
    assert tongji["project_role"] == "process_sealed_same_path_holdout"
    assert tongji["development_input_eligible_after_train_authorization"] == "false"
    assert tongji["model_fit_or_selection_use"] == "prohibited"
    assert tongji["target_outcome_release_policy"] == (
        "one_time_truth_later_after_prediction_commitment"
    )
    assert json.loads(tongji["chemistry_domain_ids_json"]) == [
        "nca",
        "ncm",
        "ncm_nca_blend",
    ]
    assert all(row["training_authorized_now"] == "false" for row in roles)

    assert amendment["scope_revision"]["lfp_specific_primary_claim_allowed"] is False
    assert len(amendment["development_lodo_design"]["development_folds"]) == 2
    sealed = amendment["process_sealed_holdout_design"]
    assert sealed["target_campaign_id"] == "TONGJI_MULTI_CHEM_2022"
    assert sealed["target_may_fit_representation_scaler_model_threshold_or_selector"] is False
    assert sealed["one_time_scoring_only"] is True
    assert sealed["few_shot_target_calibration_allowed_in_this_holdout"] is False
    assert amendment["chemistry_stress_test"]["minimum_source_training_families"] == 2
    assert amendment["chemistry_stress_test"][
        "minimum_observed_target_events_per_landmark"
    ] == 25
    assert amendment["holdout_failure_policy"][
        "failure_after_prediction_commitment_or_scoring_start"
    ].startswith("terminal_holdout_attempt")
    assert not any(amendment["authorization"].values())

    expected_summary_hashes = {
        "MATR_SEVERSON_FASTCHARGE_2019": (
            "0b308f59ad5fa00df84a20bc63251a9b251a5966bc948e5bb25abad61a95a259"
        ),
        "ISU_ILCC_2024": (
            "4754305ebf79dbff9d89656a73ab1a08630bf9550fb4b3681c8b9ca25f55b513"
        ),
        "TONGJI_MULTI_CHEM_2022": (
            "3b3db1d0d1f2bb92d98a76dee3b1810121d244e51c97e05000571213eee573d9"
        ),
    }
    assert {
        item["campaign_id"]: item["qualification_summary_sha256"]
        for item in amendment["qualification_evidence"]
    } == expected_summary_hashes


def test_a3_gate_records_route_freeze_but_keeps_training_blocked() -> None:
    status_path = RESEARCH / "INTERIM_DATA_GATE_STATUS_20260823_A3.json"
    status = json.loads(status_path.read_text(encoding="utf-8"))
    payload = dict(status)
    expected_content_hash = payload.pop("status_content_sha256")

    assert canonical_json_sha256(payload) == expected_content_hash
    assert status["fully_qualified_original_campaigns"] == 3
    assert status["qualified_development_source_families"] == 3
    assert status["source_count_gate_passed"] is True
    assert status["multi_chemistry_protocol_revision_frozen"] is True
    assert status["family_lodo_split_frozen"] is True
    assert status["process_sealed_holdout_role_locked"] is True
    assert status["process_sealed_holdout_ready"] is False
    assert status["development_label_release_plan_frozen"] is True
    assert status["development_label_release_ready"] is False
    assert status["metrics_seeds_model_grid_frozen"] is False
    assert status["protocol_freeze_record_issued"] is False
    assert status["training_authorized"] is False
    assert status["formal_lodo_authorized"] is False
    assert status["confirmation_scoring_authorized"] is False

    frozen = status["frozen_route_artifacts"]
    assert frozen["amendment_content_sha256"] == (
        "e1ed489608ffadaf8a73f2a0fbaa913ab148b9f786f0c1fc1922e18b53c08582"
    )
    assert frozen["source_family_role_lock_file_sha256"] == (
        "1d8ced2759caffa3081299f69ec537839fb9e652a6b0ec3d647ea3e9e9a9f26f"
    )
    assert status["role_lock"]["process_sealed_holdout_campaign_id"] == (
        "TONGJI_MULTI_CHEM_2022"
    )
    assert status["role_lock"]["holdout_target_model_use_prohibited"] is True
    assert status["role_lock"]["holdout_few_shot_calibration_prohibited"] is True
    assert status["role_lock"]["holdout_one_time_truth_later"] is True


def test_tongji_prefix_package_run_plan_is_frozen_before_real_release() -> None:
    plan_path = RESEARCH / "TONGJI_PREFIX_PACKAGE_RUN_PLAN_V0.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    payload = dict(plan)
    expected_content_hash = payload.pop("run_plan_content_sha256")

    assert canonical_json_sha256(payload) == expected_content_hash
    assert expected_content_hash == (
        "06b37c98b21b265c77dadb709757a2c9d1c09143167475b06ab9db91e54e6ef8"
    )
    assert hashlib.sha256(plan_path.read_bytes()).hexdigest() == (
        "2315d9e644b4462e8c5d4d61890f561e51653bc74a3065287372e40fcfc1d0bf"
    )
    assert plan["role"] == "process_sealed_same_path_holdout"
    assert plan["freeze_timing"][
        "frozen_before_first_real_prefix_package_member_read"
    ] is True
    assert plan["freeze_timing"]["prior_full_qualification_passes_completed"]
    assert plan["freeze_timing"]["prior_individual_identity_or_outcome_exported"] is False
    assert plan["expected_identity_count_by_archive"] == {
        "Dataset_1_NCA_battery.zip": 66,
        "Dataset_2_NCM_battery.zip": 55,
        "Dataset_3_NCM_NCA_battery.zip": 9,
    }
    assert plan["expected_prefix_only_at_risk_count_by_landmark"] == {
        "50": 100,
        "100": 78,
    }
    assert plan["direct_read_rules"]["independent_source_pass_per_landmark"]
    assert plan["direct_read_rules"][
        "stop_sentinel_capacity_or_other_field_parsed"
    ] is False
    assert plan["direct_read_rules"]["missing_cycle_imputation"] is False
    assert plan["custody"]["key_and_map_outside_modeling_workspace"] is True
    assert plan["custody"]["mapping_contains_outcomes"] is False
    assert plan["custody"]["independent_external_custodian"] is False
    assert not any(plan["authorization"].values())

    assert plan["frozen_artifacts"][
        "src/lifetwin/data/tongji_prefix_package.py"
    ] == "f9e5904afeccbde480f0356589237dd8869b626d3e39f4741be58609597bcc95"
    assert plan["frozen_artifacts"][
        "scripts/validate_confirmation_prefix_package.py"
    ] == "db23ff2df93e7d33dfa1eb5db0f5347b76083ceea24ebfd8ef5a243c3eb2515f"

    attempt_path = RESEARCH / "TONGJI_PREFIX_PACKAGE_ATTEMPT_V0.json"
    attempt = json.loads(attempt_path.read_text(encoding="utf-8"))
    attempt_payload = dict(attempt)
    attempt_hash = attempt_payload.pop("attempt_content_sha256")
    assert canonical_json_sha256(attempt_payload) == attempt_hash
    assert attempt["status"] == "failed_closed_before_package_creation"
    assert attempt["deterministic_failure_ordinal"] == 15
    assert attempt["restricted_diagnostic"]["individual_identity_exported"] is False
    assert attempt["access_accounting"]["package_directory_created"] is False
    assert attempt["access_accounting"]["opaque_identity_map_persisted"] is False
    assert attempt["decision"]["retry_same_package_id"] is False
    assert not any(attempt["authorization"].values())


def test_tongji_v1_prefix_projection_plan_is_frozen_and_current() -> None:
    amendment_path = RESEARCH / "TONGJI_PREFIX_ACCESS_RULE_AMENDMENT_V1.json"
    role_lock_path = RESEARCH / "SOURCE_FAMILY_ROLE_LOCK_V1.csv"
    plan_path = RESEARCH / "TONGJI_PREFIX_PACKAGE_RUN_PLAN_V1.json"
    amendment = json.loads(amendment_path.read_text(encoding="utf-8"))
    plan = json.loads(plan_path.read_text(encoding="utf-8"))

    amendment_payload = dict(amendment)
    amendment_hash = amendment_payload.pop("amendment_content_sha256")
    assert canonical_json_sha256(amendment_payload) == amendment_hash
    assert amendment["basis"]["failure_was_before_prediction_commitment"]
    assert amendment["source_role_revision"]["only_target_prefix_release_policy_version_changed"]
    assert amendment["v1_access_rule"]["each_member_drained_to_eof_and_crc"]
    assert amendment["v1_access_rule"]["post_prefix_capacity_or_other_numeric_field_parsed"] is False
    assert amendment["v1_access_rule"]["full_target_capacity_trajectory_materialized"] is False
    assert not any(amendment["authorization"].values())

    roles = _rows("SOURCE_FAMILY_ROLE_LOCK_V1.csv")
    assert len(roles) == 3
    tongji = next(
        row for row in roles if row["campaign_id"] == "TONGJI_MULTI_CHEM_2022"
    )
    assert tongji["project_role"] == "process_sealed_same_path_holdout"
    assert tongji["model_fit_or_selection_use"] == "prohibited"
    assert tongji["target_prefix_release_policy"] == (
        "allowed_only_after_v1_full_control_scan_prefix_package_gate"
    )
    assert hashlib.sha256(role_lock_path.read_bytes()).hexdigest() == (
        "abfbbc2dab9c166f7ce3d7b99cbaee1a4f32a5ccbe7de96a25d15a1aebae2310"
    )

    plan_payload = dict(plan)
    plan_hash = plan_payload.pop("run_plan_content_sha256")
    assert canonical_json_sha256(plan_payload) == plan_hash
    assert plan_hash == (
        "cd345dbe9391dd598912d42b016f3c67282d9f95054cf58aa4a907617588881b"
    )
    assert hashlib.sha256(plan_path.read_bytes()).hexdigest() == (
        "aa14123782802b809f97f10706b394605f245fc9d48199d4795ed41e4be881a2"
    )
    assert plan["package_metadata"]["package_schema_version"] == (
        "confirmation-prefix-v0.4"
    )
    assert plan["direct_read_rules"][
        "full_member_byte_stream_scanned_for_cycle_control_only"
    ]
    assert plan["direct_read_rules"]["each_member_drained_to_eof_and_crc"]
    assert plan["direct_read_rules"][
        "post_prefix_capacity_or_other_numeric_field_parsed"
    ] is False
    assert not any(plan["authorization"].values())

    root = RESEARCH.parents[1]
    for relative_path, expected_sha256 in plan["frozen_artifacts"].items():
        if relative_path == "research/early_cycle_shift/DATA_ACCESS_LOG_20260822.csv":
            assert expected_sha256 == (
                "60d692a1221d444df443d5674ffe5a0569c64c47f8d7617999fb38026ce6da4d"
            )
            continue
        path = root / relative_path
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected_sha256

    access_rows = _rows("DATA_ACCESS_LOG_20260822.csv")
    assert access_rows[-1]["event_id"] == "ACCESS-20260823-060"
    assert hashlib.sha256(
        (RESEARCH / "DATA_ACCESS_LOG_20260822.csv").read_bytes()
    ).hexdigest() == "12c7724e7306d78469bb2015c7549adf83b76237bfe907f7b4cce7c71ff841e7"


def test_tongji_v1_process_sealed_package_and_a4_gate_are_no_go() -> None:
    package = RESEARCH / (
        "confirmation_prefix_tongji_2022_process_sealed_v1_20260823"
    )
    audit_path = RESEARCH / "TONGJI_PREFIX_PACKAGE_AUDIT_V1.json"
    validation_path = RESEARCH / "TONGJI_PREFIX_PACKAGE_VALIDATION_V1.json"
    policy_path = RESEARCH / "TONGJI_PREFIX_RELEASE_POLICY_RECORD_V1.json"
    status_path = RESEARCH / "INTERIM_DATA_GATE_STATUS_20260823_A4.json"

    expected_package_hashes = {
        "feature_schema.json": (
            "b0bf507c397b2adff42fc329ada94cc1f816b3ea88aac994dc613692f7a0521c"
        ),
        "hashes.sha256": (
            "43574072a92bbe235d06ff5d7497768ac5cff6359beee37381561ca4e26f8a57"
        ),
        "package_manifest.json": (
            "0db51c07887a51497a914dfbfdcf553c216a8ecae089ee62f390adf04d7bb0bf"
        ),
        "prefix_p050.csv": (
            "8a9ee2cd0bc6cc65a594f079ab2d4fcd01cdc44c63e0bfe323a9df160e92599a"
        ),
        "prefix_p100.csv": (
            "c1937b18a7596b95e63d69d75ab9e8b2e9ac5c2494511fa36d370f4c610624c2"
        ),
    }
    assert {path.name for path in package.iterdir()} == set(expected_package_hashes)
    for filename, expected_sha256 in expected_package_hashes.items():
        assert hashlib.sha256((package / filename).read_bytes()).hexdigest() == (
            expected_sha256
        )

    manifest = json.loads((package / "package_manifest.json").read_text())
    assert manifest["package_schema_version"] == "confirmation-prefix-v0.4"
    assert manifest["prefix_p50_cell_count"] == 100
    assert manifest["prefix_p50_row_count"] == 5_000
    assert manifest["prefix_p100_cell_count"] == 78
    assert manifest["prefix_p100_row_count"] == 7_800
    assert manifest["common_opaque_cell_count"] == 78
    assert manifest["custody_mode"] == "process_sealed_same_path"
    assert manifest["release_gate_assertions"]["no_individual_outcomes_in_package"]

    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    audit_payload = dict(audit)
    audit_hash = audit_payload.pop("audit_content_sha256")
    assert canonical_json_sha256(audit_payload) == audit_hash
    assert audit["prefix_passes"]["50"]["audit"]["all_members_drained_to_eof"]
    assert audit["prefix_passes"]["100"]["audit"]["all_members_drained_to_eof"]
    assert audit["assertions"]["post_prefix_capacity_or_other_numeric_value_parsed"] is False
    assert audit["assertions"]["individual_outcome_in_package"] is False
    assert audit["assertions"]["training_authorized"] is False

    validation = json.loads(validation_path.read_text(encoding="utf-8"))
    assert validation["status"] == "valid_pending_release_policy_gate"
    assert validation["machine_package_valid"] is True
    assert validation["issues"] == []
    assert validation["training_authorized"] is False
    assert validation["confirmation_scoring_authorized"] is False

    policy = json.loads(policy_path.read_text(encoding="utf-8"))
    policy_payload = dict(policy)
    policy_hash = policy_payload.pop("record_content_sha256")
    assert canonical_json_sha256(policy_payload) == policy_hash
    assert policy["policy_gate"][
        "process_sealed_holdout_package_and_custody_ready"
    ]
    assert policy["policy_gate"]["authorized_for_model_development"] is False
    assert policy["policy_gate"]["authorized_to_open_as_model_input_now"] is False
    assert not any(policy["authorization"].values())

    status = json.loads(status_path.read_text(encoding="utf-8"))
    status_payload = dict(status)
    status_hash = status_payload.pop("status_content_sha256")
    assert canonical_json_sha256(status_payload) == status_hash
    assert status["source_count_gate_passed"] is True
    assert status["process_sealed_holdout_ready"] is True
    assert status["process_sealed_prediction_input_open_authorized"] is False
    assert status["development_label_release_ready"] is False
    assert status["training_authorized"] is False
    assert status["holdout_truth_release_authorized"] is False
    assert status["holdout_scoring_authorized"] is False

    expected_artifact_hashes = {
        audit_path: "b342d0d1e852c2847dbad8e4b328b0fa9cc29dee913899236b83f182b0bbd8c5",
        validation_path: "3dc86a9aa94f8f8c429c40f8899737b46e8df27c290f1532614955692292d261",
        policy_path: "0411dabddfa36ce0845f968fba38837315492dab7197aad46d6ae727fc8085b9",
        status_path: "e02057692444a98ccf7cb117e390874a39b9a46cc1283e175fe1e86e5ebabae5",
    }
    for path, expected_sha256 in expected_artifact_hashes.items():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected_sha256


def test_local_matr_snapshot_freeze_does_not_authorize_training() -> None:
    audit = json.loads(
        (RESEARCH / "LOCAL_LFP_ASSET_AUDIT_20260822.json").read_text(
            encoding="utf-8"
        )
    )
    manifest = json.loads(
        (RESEARCH / "MATR_FASTCHARGE_SNAPSHOT_MANIFEST_V0.json").read_text(
            encoding="utf-8"
        )
    )

    matr = audit["lfp_assets"]["matr_fastcharge_json"]
    assert audit["training_authorized"] is False
    assert audit["access_assertions"]["matr_summary_parser_call_count"] == 0
    assert audit["access_assertions"]["assertion_scope"].endswith(
        "before_matr_summary_guardian"
    )
    assert audit["access_assertions"]["snl_content_open_count"] == 0
    assert manifest["campaign_id"] == "MATR_FASTCHARGE_UNRESOLVED_CAMPAIGN_MIXTURE"
    assert manifest["file_count"] == matr["file_count"] == 140
    assert manifest["total_bytes"] == matr["total_bytes"] == 27_946_112_408
    assert manifest["manifest_content_sha256"] == matr["content_manifest_sha256"]
    assert manifest["assertions"]["semantic_content_parse_performed"] is False
    assert manifest["assertions"]["training_authorized_by_manifest"] is False
    subsequent = audit["subsequent_matr_qualification"]
    assert subsequent["summary_file_parse_count"] == 280
    assert subsequent["individual_l80_materialized_inside_guardian"] is True
    assert subsequent["individual_l80_or_followup_exported"] is False
    assert subsequent["cycles_interpolated_json_parsed"] is False
    assert subsequent["qualification_count_gate_pass"] is True
    assert subsequent["training_authorized"] is False


def test_local_matr_campaign_assignment_is_identity_only_and_conservative() -> None:
    rows = _rows("MATR_CAMPAIGN_ASSIGNMENT_V0.csv")
    manifest_path = RESEARCH / "MATR_CAMPAIGN_ASSIGNMENT_MANIFEST_V0.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    audit = json.loads(
        (RESEARCH / "LOCAL_LFP_ASSET_AUDIT_20260822.json").read_text(
            encoding="utf-8"
        )
    )

    batch_counts: dict[str, int] = {}
    for row in rows:
        batch = row["transport_batch_id"]
        batch_counts[batch] = batch_counts.get(batch, 0) + 1

    assert len(rows) == 135
    assert len({row["physical_cell_id"] for row in rows}) == 135
    assert sum(int(row["segment_count"]) for row in rows) == 140
    assert batch_counts == {
        "MATR_RAW_2017_05_12": 45,
        "MATR_RAW_2017_06_30": 43,
        "MATR_RAW_2018_04_12": 47,
    }
    assert {row["campaign_id"] for row in rows} == {
        "MATR_SEVERSON_FASTCHARGE_2019"
    }
    assert {row["attia_clo_membership"] for row in rows} == {"false"}
    assert {row["paper_analysis_cohort_membership"] for row in rows} == {
        "pending_11_exclusion_barcode_join"
    }
    assert manifest["assignment"]["assigned_to_severson_campaign"] == 135
    assert manifest["assignment"]["assigned_to_attia_clo_campaign"] == 0
    assert manifest["assertions"]["summary_parser_called"] is False
    assert manifest["assertions"]["capacity_or_curve_values_materialized"] is False
    assert manifest["assertions"]["training_authorized_by_assignment"] is False
    payload = dict(manifest)
    expected_content_hash = payload.pop("manifest_content_sha256")
    assert canonical_json_sha256(payload) == expected_content_hash
    crosswalk_path = RESEARCH / "MATR_CAMPAIGN_ASSIGNMENT_V0.csv"
    assert hashlib.sha256(crosswalk_path.read_bytes()).hexdigest() == manifest[
        "crosswalk_file_sha256"
    ]
    matr = audit["lfp_assets"]["matr_fastcharge_json"]
    assert matr["campaign_assignment_file_sha256"] == manifest[
        "crosswalk_file_sha256"
    ]
    assert hashlib.sha256(manifest_path.read_bytes()).hexdigest() == matr[
        "campaign_assignment_manifest_file_sha256"
    ]


def test_matr_qualification_passes_source_gate_but_not_project_training() -> None:
    rows = _rows("MATR_QUALIFICATION_SUMMARY_V0.csv")
    audit_path = RESEARCH / "MATR_PREFIX_RELEASE_AUDIT_V0.json"
    validation_path = RESEARCH / "MATR_QUALIFICATION_VALIDATION_V0.json"
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    validation = json.loads(validation_path.read_text(encoding="utf-8"))

    assert len(rows) == 2
    assert {row["prefix_p"] for row in rows} == {"50", "100"}
    for row in rows:
        assert int(row["physical_cells_total"]) == 135
        assert int(row["prefix_complete_count"]) == 134
        assert int(row["prefix_incomplete_count"]) == 1
        assert int(row["at_risk_at_landmark_count"]) == 134
        assert int(row["not_at_risk_at_landmark_count"]) == 0
        assert int(row["observed_l80_after_landmark_count"]) == 83
        assert int(row["right_censored_count"]) == 51
        assert int(row["outcome_missing_count"]) == 0
        assert int(row["common_p50_p100_observed_l80_count"]) == 83
        assert row["qualification_pass"] == "true"

    assert audit["status"] == "count_gate_passed_pending_project_training_policy"
    assert audit["qualification_bundle"]["count_gate_pass"] is True
    assert audit["qualification_bundle"]["training_authorized"] is False
    assert audit["release_location_exported"] is False
    assert audit["individual_cell_ids_exported"] is False
    assert audit["individual_outcomes_exported"] is False
    assert audit["access_assertions"]["cycles_interpolated_json_parsed"] is False
    assert audit["access_assertions"]["cycles_interpolated_materialized"] is False
    assert audit["access_assertions"]["source_summary_file_parse_count"] == 280
    assert audit["prefix_read_receipts"]["50"]["row_count"] == 6_700
    assert audit["prefix_read_receipts"]["100"]["row_count"] == 13_400
    assert audit["prefix_read_receipts"]["50"]["complete_grid"] is True
    assert audit["prefix_read_receipts"]["100"]["complete_grid"] is True

    assert validation["status"] == (
        "declared_qualified_pending_train_policy_gate"
    )
    assert validation["all_count_gates_pass"] is True
    assert validation["training_authorized"] is False
    assert validation["formal_lodo_authorized"] is False
    assert validation["confirmation_scoring_authorized"] is False
    assert validation["issues"] == []
    assert hashlib.sha256(audit_path.read_bytes()).hexdigest() == (
        "148ffba350dedbd776f4fa0e44b3c1071d92cc722c635857ba51b27460c978a9"
    )
    assert hashlib.sha256(validation_path.read_bytes()).hexdigest() == (
        "4886d83562403aca810d824390b02e7b633357e96afabcef65772ff8dd3c4151"
    )


def test_hust_full_snapshot_freeze_keeps_pickle_and_training_gates_closed() -> None:
    audit = json.loads(
        (RESEARCH / "HUST_SNAPSHOT_AUDIT_V0.json").read_text(encoding="utf-8")
    )
    probe = json.loads(
        (RESEARCH / "HUST_RESTRICTED_SCHEMA_PROBE_V0.json").read_text(
            encoding="utf-8"
        )
    )

    transport = audit["transport"]
    access = audit["access_assertions"]
    assert transport["status"] == "completed_verified_hash_and_central_directory_only"
    assert transport["archive_size_bytes"] == 1_393_245_274
    assert transport["full_archive_md5_verified"] is True
    assert transport["full_archive_central_directory_verified"] is True
    assert transport["full_archive_sha256"] == (
        "d6e0be705b3d74bbac2034feb267a0e50ef28c7ae08392ef4c1d847bd633a73c"
    )
    assert access["pkl_entry_open_count"] == 0
    assert access["pickle_deserialization_count"] == 0
    assert access["training_authorized"] is False
    assert access["assertion_scope"].endswith("before_schema_probe")
    subsequent = audit["subsequent_restricted_schema_probe"]
    assert subsequent["pkl_entry_open_count"] == 77
    assert subsequent["filename_internal_id_match_count"] == 77
    assert subsequent["individual_curve_or_l80_exported"] is False
    assert subsequent["artifact_sha256"] == (
        "ee82b784c6500209d183514065b3d6ff2fac231fde198bd792ffc3f6f90216f7"
    )
    assert probe["physical_cell_count"] == 77
    assert probe["identity"]["filename_internal_id_mismatch_count"] == 0
    assert probe["prefix_presence_before_soh_and_l80_screen"] == {
        "observed_l80_checked": False,
        "p100_sequence_available_count": 77,
        "p50_sequence_available_count": 77,
        "soh_at_landmark_checked": False,
    }
    assert probe["access_assertions"]["training_authorized"] is False
    qualification = audit["subsequent_prefix_and_qualification"]
    assert qualification["status"] == "blocked_by_frozen_observed_event_gate"
    assert qualification["source_full_object_passes"] == 2
    assert qualification["primitive_deserialization_count"] == 154
    assert qualification["p50"] == {
        "physical_cells_total": 77,
        "prefix_complete_count": 77,
        "at_risk_at_landmark_count": 77,
        "observed_l80_after_landmark_count": 0,
        "right_censored_count": 77,
        "direct_prefix_receipt_complete": True,
    }
    assert qualification["p100"] == qualification["p50"]
    assert qualification["common_p50_p100_observed_l80_count"] == 0
    assert qualification["individual_l80_or_followup_exported"] is False
    assert qualification["training_authorized"] is False
    assert audit["gate_status"] == (
        "conditional_alternate_snapshot_required_current_processed_snapshot_"
        "failed_observed_event_gate"
    )


def test_hust_mendeley_original_snapshot_also_fails_closed() -> None:
    snapshot_path = RESEARCH / "HUST_MENDELEY_ORIGINAL_SNAPSHOT_AUDIT_V0.json"
    static_path = RESEARCH / "HUST_MENDELEY_ORIGINAL_STATIC_PICKLE_PROBE_V0.json"
    schema_path = RESEARCH / "HUST_MENDELEY_ORIGINAL_OBJECT_SCHEMA_PROBE_V0.json"
    rule_path = RESEARCH / "HUST_MENDELEY_ORIGINAL_QUALIFICATION_RULE_V0.json"
    summary_path = RESEARCH / "HUST_MENDELEY_ORIGINAL_QUALIFICATION_SUMMARY_V0.csv"
    audit_path = RESEARCH / "HUST_MENDELEY_ORIGINAL_PREFIX_RELEASE_AUDIT_V0.json"
    validation_path = (
        RESEARCH / "HUST_MENDELEY_ORIGINAL_QUALIFICATION_VALIDATION_V0.json"
    )

    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    static = json.loads(static_path.read_text(encoding="utf-8"))
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    rule = json.loads(rule_path.read_text(encoding="utf-8"))
    rows = _rows("HUST_MENDELEY_ORIGINAL_QUALIFICATION_SUMMARY_V0.csv")
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    validation = json.loads(validation_path.read_text(encoding="utf-8"))

    expected_archive_sha256 = (
        "071d24617153693b0d29059568525e620f6af6512acc9d00c98c7adcf15125db"
    )
    assert snapshot["archive_size_bytes"] == 1_188_136_932
    assert snapshot["archive_md5"] == "96d8b45936ae29b6bb94b79dea987f36"
    assert snapshot["archive_sha256"] == expected_archive_sha256
    assert snapshot["inventory"]["physical_cell_count"] == 77
    assert snapshot["assertions"]["pkl_entry_open_count"] == 0
    assert snapshot["assertions"]["training_authorized"] is False

    assert static["status"] == "passed_static_opcode_inventory"
    assert static["coverage"]["pkl_entry_count"] == 77
    assert static["risk_opcodes"]["persistent_reference_count"] == 0
    assert static["risk_opcodes"]["extension_count"] == 0
    assert static["risk_opcodes"]["out_of_band_buffer_count"] == 0
    assert len(static["static_global_inventory"]) == 10

    assert schema["status"] == "passed_allowlisted_schema_and_key_probe"
    assert schema["identity"]["filename_outer_key_match_count"] == 77
    assert schema["schema"]["cycle_keys_start_at_one_count"] == 77
    assert schema["schema"]["cycle_keys_consecutive_count"] == 77
    assert schema["prefix_presence_before_capacity_screen"][
        "p50_exact_key_prefix_available_count"
    ] == 77
    assert schema["prefix_presence_before_capacity_screen"][
        "p100_exact_key_prefix_available_count"
    ] == 77
    assert schema["access_assertions"]["confirmation_eligible"] is False

    assert rule["source_archive_sha256"] == expected_archive_sha256
    assert rule["rules"]["q_ref_mah"] == 1100.0
    assert rule["rules"]["interpolation"] is False
    assert rule["rules"]["extrapolation"] is False
    assert rule["rules"]["minimum_observed_l80_after_landmark_per_prefix"] == 25
    assert rule["custody"]["training_authorized_by_rule"] is False

    assert len(rows) == 2
    assert {row["prefix_p"] for row in rows} == {"50", "100"}
    for row in rows:
        assert int(row["physical_cells_total"]) == 77
        assert int(row["prefix_complete_count"]) == 77
        assert int(row["at_risk_at_landmark_count"]) == 77
        assert int(row["observed_l80_after_landmark_count"]) == 0
        assert int(row["right_censored_count"]) == 77
        assert int(row["common_p50_p100_observed_l80_count"]) == 0
        assert row["qualification_pass"] == "false"

    assert audit["status"] == "blocked_by_frozen_count_gate"
    assert audit["qualification_bundle"]["count_gate_pass"] is False
    assert audit["access_assertions"]["source_archive_full_object_passes"] == 2
    assert audit["access_assertions"]["rul_values_materialized_but_not_inspected"]
    assert audit["access_assertions"]["individual_l80_or_followup_exported"] is False
    assert audit["prefix_read_receipts"]["50"]["complete_grid"] is True
    assert audit["prefix_read_receipts"]["100"]["complete_grid"] is True
    assert audit["prefix_read_receipts"]["50"]["row_count"] == 3_850
    assert audit["prefix_read_receipts"]["100"]["row_count"] == 7_700

    assert validation["status"] == "blocked_as_designed"
    assert validation["all_count_gates_pass"] is False
    assert validation["issues"] == []
    assert validation["training_authorized"] is False
    assert validation["formal_lodo_authorized"] is False
    assert validation["confirmation_scoring_authorized"] is False

    expected_hashes = {
        snapshot_path: "6b1263e32566545a0b19431a044042a23f8a692f2f549efc9213f2476632c807",
        static_path: "7a9def934b4b2781e853d1c5f5ab48c4155d27d4767d9965d787ff9a8ad76f5b",
        schema_path: "3dfd3ec6ecb7b9cc0d750d3e2b754c3de19dd8c06b7b9b9139512d3284f69e91",
        rule_path: "9407fdb09106c7c7b00d7f5f21bb464858f9cb3368c2b965d4db8db3a377f240",
        summary_path: "85e4281f3cd1955ffd032d301d7b9747282c742a9171429573be8a3b9764faec",
        audit_path: "c78b928d36793c1f341fcfb4b0ac364fafe6431b3953f73ae7c68fd7c862e30f",
        validation_path: "14c4d0f98abf530bbc6e9180b912490b7ad426cd0393f9022f2d5ffd10134afb",
    }
    for path, expected_hash in expected_hashes.items():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected_hash


def test_snl_raw_v1r1_fails_event_gate_without_imputation() -> None:
    attempt_path = RESEARCH / "SNL_LFP_LOCAL_QUALIFICATION_ATTEMPT_V0.json"
    rule_path = RESEARCH / "SNL_LFP_LOCAL_QUALIFICATION_RULE_V1.json"
    pair_probe_path = RESEARCH / "SNL_LFP_LOCAL_CYCLE_INDEX_PAIR_PROBE_V0.json"
    summary_path = RESEARCH / "SNL_LFP_LOCAL_QUALIFICATION_SUMMARY_V1R1.csv"
    audit_path = RESEARCH / "SNL_LFP_LOCAL_PREFIX_RELEASE_AUDIT_V1R1.json"
    validation_path = (
        RESEARCH / "SNL_LFP_LOCAL_QUALIFICATION_VALIDATION_V1R1.json"
    )

    attempt = json.loads(attempt_path.read_text(encoding="utf-8"))
    rule = json.loads(rule_path.read_text(encoding="utf-8"))
    pair_probe = json.loads(pair_probe_path.read_text(encoding="utf-8"))
    rows = _rows("SNL_LFP_LOCAL_QUALIFICATION_SUMMARY_V1R1.csv")
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    validation = json.loads(validation_path.read_text(encoding="utf-8"))

    assert attempt["status"] == "failed_closed_pre_aggregate"
    assert attempt["access_accounting"][
        "capacity_threshold_or_l80_computation_reached"
    ] is False
    assert attempt["access_accounting"]["timeseries_numeric_file_parse_count"] == 0
    assert attempt["followup_policy"]["v0_result_is_permanent"] is True

    assert rule["rules"]["cycle_index_rule_id"] == (
        "SNL_RAW_CYCLE_INDEX_GAPS_NO_IMPUTE_EXACT_DUPLICATES_V1"
    )
    assert rule["rules"]["missing_cycle_imputation"] is False
    assert rule["rules"]["q_ref_ah"] == 1.1
    assert rule["rules"]["minimum_observed_l80_after_landmark_per_prefix"] == 25
    assert rule["custody"]["confirmation_eligible"] is False
    assert rule["custody"]["training_authorized_by_rule"] is False

    assert pair_probe["physical_cell_count"] == 30
    assert pair_probe["exact_ordered_sequence_match_count"] == 10
    assert pair_probe["exact_unique_index_set_match_count"] == 30
    assert pair_probe["total_cycle_data_rows"] == 168_678
    assert pair_probe["total_timeseries_rows"] == 12_242_292
    assert pair_probe["assertions"]["only_cycle_index_column_parsed"] is True

    assert len(rows) == 2
    assert {row["prefix_p"] for row in rows} == {"50", "100"}
    for row in rows:
        assert int(row["physical_cells_total"]) == 30
        assert int(row["prefix_complete_count"]) == 28
        assert int(row["prefix_incomplete_count"]) == 2
        assert int(row["at_risk_at_landmark_count"]) == 28
        assert int(row["observed_l80_after_landmark_count"]) == 7
        assert int(row["right_censored_count"]) == 21
        assert int(row["common_p50_p100_observed_l80_count"]) == 7
        assert row["qualification_pass"] == "false"
        assert json.loads(row["excluded_count_by_reason_json"]) == {
            "nonpositive_full_window_capacity": 2
        }

    assert audit["status"] == "blocked_by_frozen_count_gate"
    assert audit["qualification_bundle"]["count_gate_pass"] is False
    assert audit["access_assertions"]["source_cycle_data_file_parse_count"] == 60
    assert audit["access_assertions"][
        "source_timeseries_numeric_file_parse_count"
    ] == 0
    assert audit["access_assertions"]["missing_cycle_imputation_performed"] is False
    assert audit["access_assertions"]["individual_l80_or_followup_exported"] is False
    assert audit["prefix_read_receipts"]["50"]["row_count"] == 1_400
    assert audit["prefix_read_receipts"]["100"]["row_count"] == 2_800
    assert audit["prefix_read_receipts"]["50"]["complete_grid"] is True
    assert audit["prefix_read_receipts"]["100"]["complete_grid"] is True

    assert validation["status"] == "blocked_as_designed"
    assert validation["all_count_gates_pass"] is False
    assert validation["issues"] == []
    assert validation["training_authorized"] is False
    assert validation["formal_lodo_authorized"] is False
    assert validation["confirmation_scoring_authorized"] is False

    expected_hashes = {
        attempt_path: "b82b82b931db46981856c08dd2470ed26963de95912dbd00c43114274aa94145",
        rule_path: "75a8949ae55751fcce0c848fc682d9d092f6e00b49015c943a18a089e6789129",
        pair_probe_path: "955a280de36efd7d2408616df778a29bd4d90c089a96ec7308adbd04356e344a",
        summary_path: "ec449b6e8d6bbe5746763974a4750f9a01632f8de2585b22d7cd9f98d0b5236e",
        audit_path: "29fcc5e2f69f0ee0bc3021027579f3ebddb4ea0b21bd5279f0807edc5648c949",
        validation_path: "b65b2598cd38b830568405d7d1b4a20c0cb0f607e77acd7860d4b837cf579a4a",
    }
    for path, expected_hash in expected_hashes.items():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected_hash
