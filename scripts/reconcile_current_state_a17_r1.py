from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_POINTER = ROOT / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json"
OUTPUTS = ROOT / "research/early_cycle_shift/q1_v2_outputs"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_new(path: Path, value: str) -> None:
    if path.exists():
        raise FileExistsError(path)
    path.write_text(value, encoding="utf-8")


def _replace_json(path: Path, value: object) -> None:
    temporary = path.with_name(f"{path.name}.tmp-{os.getpid()}")
    temporary.write_text(
        json.dumps(value, indent=2, sort_keys=False) + "\n", encoding="utf-8"
    )
    temporary.replace(path)


def main() -> int:
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    protocol_pointer_hash = _sha256(PROTOCOL_POINTER)
    execution_json_name = "CURRENT_EXECUTION_STATUS_V2_1_A17_R1_20260824.json"
    execution_md_name = "CURRENT_EXECUTION_STATUS_V2_1_A17_R1_20260824.md"
    execution = {
        "schema_version": "lifetwin.current_execution_status.v2.1.a17.r1",
        "status_time": now,
        "reporting_erratum": {
            "supersedes": "CURRENT_EXECUTION_STATUS_V2_1_A17_COMPLETE_20260824.json",
            "reason": "replace future-prefilled status time and restrict official wording to pinned third-party BatteryLife processed metadata",
            "execution_rerun": False,
            "A17_result_rewritten": False,
        },
        "effective_protocol_id": "LIFETWIN_Q1_V2_1_A17_20260824",
        "effective_protocol_chain_sha256": "d9663c1eda7c139d63b59b6a2f0e9a9c19c126e6a7a7bb66e428cc2942488d97",
        "source_gate_snapshot": {
            "path": "CURRENT_SOURCE_GATE_STATUS_V2_1_A8_R2_20260824.json",
            "sha256": "758f5bd87fe10a3372280348d4681765ac0435f8b9294906357250195ecc0298",
            "counts": {
                "support_qualified_development": 4,
                "analysis_eligible_comparable_development": 3,
                "interval_internal_holdout": 0,
            },
        },
        "A17": {
            "run_id": "STANFORD_PUBLIC_IDENTITY_CROSSWALK_V2_1_A17_A1",
            "execution_status": "completed",
            "result_sha256": "dea6ca24ab3ae008ee9185e8a8c21c9378c32454959060b0401f3e04922191c2",
            "manifest_sha256": "e8d1a15d942ccefc32014b4f9cf1853b1114907514a7a4cf9e25859a82bf899d",
            "completion_marker_sha256": "f8e631108b0dabee160688822bc2aff13abd0e2ab6ccb11341a8341405bd130b",
            "pinned_BatteryLife_processed_split_counts": {
                "train": 109,
                "validation": 36,
                "test": 36,
                "unique_total": 181,
            },
            "processed_list_exactly_matches_181_wrapper": True,
            "A16_three_mismatches_all_reference_category": True,
            "A16_representation_gate": "failed_immutable",
            "first_party_186_to_processed_181_boundary": "unresolved_five_cells",
            "third_party_split_labels_future_role": "wrapper_provenance_metadata_only_forbidden_for_features_folds_selection_thresholds_or_evaluation",
            "payload_schema_numeric_outcome_or_support_access": False,
            "scientific_support_status": "not_evaluated",
            "measurement_comparability_status": "not_evaluated",
            "source_count_increment": 0,
        },
        "training_authorized": False,
        "holdout_prediction_commitment_authorized": False,
        "holdout_scoring_authorized": False,
        "JCR_Q1_readiness": "not_reached",
    }
    execution_md = f"""# LifeTwin V2.1/A17 current execution status R1

Status time: {now}. This reporting erratum does not rerun or rewrite A17.

The hash-pinned **third-party BatteryLife processed split list** contains 109/36/36 identities and exactly matches the 181-member processed wrapper. It is wrapper-provenance metadata only: its train/validation/test labels are forbidden from future LifeTwin features, folds, selection, thresholds, or evaluation. A16 remains failed; the Stanford first-party 186-to-processed-181 five-cell boundary remains unresolved.

No Stanford payload, schema, numeric value, endpoint, or support aggregate was accessed. Counts remain 4 support-qualified development, 3 comparable analysis-eligible development, and 0 interval holdout. Training and scoring remain No-Go.
"""
    execution_json_path = OUTPUTS / execution_json_name
    execution_md_path = OUTPUTS / execution_md_name
    _write_new(execution_json_path, json.dumps(execution, indent=2) + "\n")
    _write_new(execution_md_path, execution_md)
    execution_pointer_path = OUTPUTS / "EXECUTION_STATUS_CURRENT_POINTER.json"
    previous_execution_pointer = json.loads(
        execution_pointer_path.read_text(encoding="utf-8")
    )
    execution_pointer = {
        "schema_version": "lifetwin.execution_status_current_pointer.v1",
        "pointer_scope": "latest_completed_execution_reporting_snapshot",
        "current_status_json": execution_json_name,
        "current_status_markdown": execution_md_name,
        "sha256": {
            execution_json_name: _sha256(execution_json_path),
            execution_md_name: _sha256(execution_md_path),
        },
        "source_gate_pointer_remains": "SOURCE_GATE_CURRENT_POINTER.json",
        "effective_protocol_pointer": "../q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json",
        "effective_protocol_id": "LIFETWIN_Q1_V2_1_A17_20260824",
        "current_research_state_pointer": "CURRENT_RESEARCH_STATE_POINTER.json",
        "source_gate_counts_unchanged": True,
        "historical_execution_files_preserved": True,
        "supersedes": [
            previous_execution_pointer["current_status_json"],
            previous_execution_pointer["current_status_markdown"],
            *previous_execution_pointer.get("supersedes", []),
        ],
    }
    _replace_json(execution_pointer_path, execution_pointer)

    state_json_name = "CURRENT_RESEARCH_STATE_V2_1_A17_R1_20260824.json"
    state_md_name = "CURRENT_RESEARCH_STATE_V2_1_A17_R1_20260824.md"
    state = {
        "schema_version": "lifetwin.current_research_state.v2.1.a17.r1",
        "status_time": now,
        "reporting_erratum": {
            "supersedes": "CURRENT_RESEARCH_STATE_V2_1_A17_COMPLETE_20260824.json",
            "reason": "future-prefilled timestamp and third-party source nomenclature corrected forward",
            "protocol_or_experiment_rerun": False,
        },
        "effective_protocol": {
            "protocol_id": "LIFETWIN_Q1_V2_1_A17_20260824",
            "effective_protocol_chain_sha256": "d9663c1eda7c139d63b59b6a2f0e9a9c19c126e6a7a7bb66e428cc2942488d97",
            "protocol_pointer": "../q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json",
            "protocol_pointer_sha256": protocol_pointer_hash,
            "status": "effective_execution_completed",
        },
        "latest_completed_execution": {
            "run_id": "STANFORD_PUBLIC_IDENTITY_CROSSWALK_V2_1_A17_A1",
            "status_json": execution_json_name,
            "status_json_sha256": _sha256(execution_json_path),
            "execution_status": "completed",
            "processed_list_to_181_wrapper": "exact_anonymous_set_match_181_of_181",
            "A16_representation_gate": "failed_immutable",
            "first_party_186_to_processed_181_boundary": "unresolved_five_cells",
            "third_party_split_role": "provenance_only_forbidden_for_modeling_or_evaluation",
            "scientific_support_status": "not_evaluated",
            "source_count_increment": 0,
        },
        "scientific_source_gate": {
            "pointer": "SOURCE_GATE_CURRENT_POINTER.json",
            "snapshot": "CURRENT_SOURCE_GATE_STATUS_V2_1_A8_R2_20260824.json",
            "snapshot_sha256": "758f5bd87fe10a3372280348d4681765ac0435f8b9294906357250195ecc0298",
            "support_qualified_development_families": 4,
            "analysis_eligible_comparable_development_families": 3,
            "interval_internal_holdout_families": 0,
            "gate_passed": False,
        },
        "next_scientific_action": {
            "status": "requires_new_pre_access_protocol",
            "description": "freeze the third-party split firewall and first-party 186-to-181 public selection-boundary audit before any Stanford payload or schema access",
        },
        "evidence_boundaries": {
            "Stanford_member_payload_schema_or_numeric_access": False,
            "V2_interval_model_results_exist": False,
            "new_strong_baseline_results_exist": False,
            "RWTH_qualification_or_scoring_opened": False,
            "Tongji_individual_input_truth_or_score_opened": False,
            "training_authorized": False,
            "holdout_prediction_commitment_authorized": False,
            "holdout_scoring_authorized": False,
            "JCR_Q1_readiness": "not_reached",
        },
    }
    state_md = f"""# LifeTwin current research state — A17 R1 reporting correction

Status time: {now}. This snapshot was timestamped by the writer at finalization; it does not rerun A17.

| Axis | Current authoritative state |
|---|---|
| Effective protocol / latest execution | V2.1/A17 / A17/A1 completed |
| Third-party list role | Pinned BatteryLife processed wrapper provenance only; never a LifeTwin split |
| Immutable A16 result | Failed 38/41 subset gate; not rewritten |
| Stanford first-party boundary | 186 to processed 181 remains unresolved by five cells |
| Scientific source gate | 4 support-qualified; 3 comparable analysis-eligible; 0 interval holdout |
| Training / prediction / scoring | No-Go / No-Go / No-Go |
| JCR Q1 readiness | Not reached |

The next protocol must fail closed if BatteryLife train/validation/test labels enter any feature, fold, selector, threshold, or evaluation input. It must also investigate the first-party 186-to-181 boundary without using file length, follow-up, imported labels, or other outcome proxies before any Stanford payload/schema access.
"""
    state_json_path = OUTPUTS / state_json_name
    state_md_path = OUTPUTS / state_md_name
    _write_new(state_json_path, json.dumps(state, indent=2) + "\n")
    _write_new(state_md_path, state_md)
    state_pointer_path = OUTPUTS / "CURRENT_RESEARCH_STATE_POINTER.json"
    previous_state_pointer = json.loads(state_pointer_path.read_text(encoding="utf-8"))
    state_pointer = {
        "schema_version": "lifetwin.current_research_state_pointer.v1",
        "current_state_json": state_json_name,
        "current_state_markdown": state_md_name,
        "sha256": {
            state_json_name: _sha256(state_json_path),
            state_md_name: _sha256(state_md_path),
        },
        "protocol_pointer": "../q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json",
        "execution_pointer": "EXECUTION_STATUS_CURRENT_POINTER.json",
        "source_gate_pointer": "SOURCE_GATE_CURRENT_POINTER.json",
        "historical_state_files_preserved": True,
        "supersedes": [
            previous_state_pointer["current_state_json"],
            previous_state_pointer["current_state_markdown"],
            *previous_state_pointer.get("supersedes", []),
        ],
    }
    _replace_json(state_pointer_path, state_pointer)
    print(now)
    print(_sha256(state_json_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
