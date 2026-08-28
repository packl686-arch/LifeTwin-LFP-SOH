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
    temporary.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def main() -> int:
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    execution_json_name = "CURRENT_EXECUTION_STATUS_V2_1_A20_COMPLETE_20260824.json"
    execution_md_name = "CURRENT_EXECUTION_STATUS_V2_1_A20_COMPLETE_20260824.md"
    execution = {
        "schema_version": "lifetwin.current_execution_status.v2.1.a20.complete",
        "status_time": now,
        "latest_completed_execution": {
            "run_id": "STANFORD_EXTERNAL_HTML_LINEAGE_V2_1_A20_A1",
            "execution_status": "completed",
            "result_sha256": "cefdd00f9f5f7f3443df0686803c5b7cbd7641863436b91c0694738a9e9762a3",
            "publication_PII": "S2542435124003532",
            "publication_HTML_access": "ScienceDirect_403_body_not_read",
            "first_party_186_to_processed_181_boundary": "unresolved",
            "cohort_wording": "processed_selected_181_cell_cohort",
            "source_count_increment": 0,
        },
        "A19_failed_execution": {
            "run_id": "STANFORD_FIRST_PARTY_DOI_LINEAGE_V2_1_A19_A1",
            "status": "failed_immutable_before_publication_page_fetch",
            "failed_artifact_sha256": "c0cdd09ddb2286327236ab2db4f5b29469e3ad4b357933e6f80bbd96654a8267",
        },
        "current_effective_protocol": {
            "protocol_id": "LIFETWIN_Q1_V2_1_A22_20260824",
            "effective_protocol_chain_sha256": "622f47121e3cab3522feb42748c39c3614ae7e6b481264fa14852a363682e66e",
            "execution_status": "implementation_locked_waiting_for_A21_close",
        },
        "A21_in_flight": {
            "run_id": "STANFORD_STATIC_PICKLE_SCHEMA_V2_1_A21_A1",
            "status": "running_to_natural_close",
            "scientific_interpretation": "token_and_opcode_inventory_only_not_schema_or_safety_pass",
        },
        "source_gate_counts": {
            "support_qualified_development": 4,
            "analysis_eligible_comparable_development": 3,
            "interval_internal_holdout": 0,
        },
        "training_authorized": False,
        "holdout_scoring_authorized": False,
        "JCR_Q1_readiness": "not_reached",
    }
    execution_md = f"""# LifeTwin current completed execution — A20

Status time: {now}.

The latest completed execution is A20/A1. It identified the first-party publication PII `S2542435124003532`, but ScienceDirect and TRI returned HTTP 403 without response-body access; no non-outcome 186-to-181 explanation was found. Stanford therefore remains a processed selected 181-cell cohort with an unresolved first-party boundary and contributes zero families.

A19 remains an immutable failed run. A21 is currently running to natural close but is pre-classified as token/opcode inventory only. The effective protocol is A22, implementation-locked and waiting for A21's atomic close. Scientific counts remain 4 support-qualified, 3 comparable analysis-eligible, and 0 holdout; training remains No-Go.
"""
    execution_json = OUTPUTS / execution_json_name
    execution_md_path = OUTPUTS / execution_md_name
    _write_new(execution_json, json.dumps(execution, indent=2) + "\n")
    _write_new(execution_md_path, execution_md)
    old_execution_pointer = json.loads(
        (OUTPUTS / "EXECUTION_STATUS_CURRENT_POINTER.json").read_text(encoding="utf-8")
    )
    _replace_json(
        OUTPUTS / "EXECUTION_STATUS_CURRENT_POINTER.json",
        {
            "schema_version": "lifetwin.execution_status_current_pointer.v1",
            "pointer_scope": "latest_completed_execution_only_not_latest_effective_protocol_or_in_flight_run",
            "current_status_json": execution_json_name,
            "current_status_markdown": execution_md_name,
            "sha256": {
                execution_json_name: _sha256(execution_json),
                execution_md_name: _sha256(execution_md_path),
            },
            "effective_protocol_pointer": "../q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json",
            "effective_protocol_id": "LIFETWIN_Q1_V2_1_A22_20260824",
            "source_gate_pointer_remains": "SOURCE_GATE_CURRENT_POINTER.json",
            "current_research_state_pointer": "CURRENT_RESEARCH_STATE_POINTER.json",
            "historical_execution_files_preserved": True,
            "supersedes": [
                old_execution_pointer["current_status_json"],
                old_execution_pointer["current_status_markdown"],
                *old_execution_pointer.get("supersedes", []),
            ],
        },
    )
    state_json_name = "CURRENT_RESEARCH_STATE_V2_1_A22_PREEXECUTION_20260824.json"
    state_md_name = "CURRENT_RESEARCH_STATE_V2_1_A22_PREEXECUTION_20260824.md"
    state = {
        "schema_version": "lifetwin.current_research_state.v2.1.a22.preexecution",
        "status_time": now,
        "effective_protocol": {
            "protocol_id": "LIFETWIN_Q1_V2_1_A22_20260824",
            "effective_protocol_chain_sha256": "622f47121e3cab3522feb42748c39c3614ae7e6b481264fa14852a363682e66e",
            "protocol_pointer_sha256": _sha256(PROTOCOL_POINTER),
            "implementation_lock_sha256": "17a103231e6b5c36577d092afd993233975142d315497fcbe633abff9ed35c85",
            "execution_status": "not_started_waiting_for_A21_atomic_close",
        },
        "latest_completed_execution": {
            "run_id": "STANFORD_EXTERNAL_HTML_LINEAGE_V2_1_A20_A1",
            "status_json": execution_json_name,
            "status_json_sha256": _sha256(execution_json),
        },
        "A21_in_flight": {
            "run_id": "STANFORD_STATIC_PICKLE_SCHEMA_V2_1_A21_A1",
            "status": "running",
            "result_role": "inventory_only_regardless_of_internal_gate_label",
        },
        "A19": "failed_immutable",
        "scientific_source_gate": {
            "snapshot": "CURRENT_SOURCE_GATE_STATUS_V2_1_A8_R2_20260824.json",
            "snapshot_sha256": "758f5bd87fe10a3372280348d4681765ac0435f8b9294906357250195ecc0298",
            "support_qualified_development_families": 4,
            "analysis_eligible_comparable_development_families": 3,
            "interval_internal_holdout_families": 0,
            "gate_passed": False,
        },
        "evidence_boundaries": {
            "Stanford_numeric_semantic_endpoint_or_support_access": False,
            "V2_interval_model_results_exist": False,
            "new_strong_baseline_results_exist": False,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
            "JCR_Q1_readiness": "not_reached",
        },
    }
    state_md = f"""# LifeTwin current research state — A22 pre-execution

Status time: {now}.

| Axis | Current authoritative state |
|---|---|
| Effective protocol | A22, implementation locked |
| Latest completed execution | A20/A1 public HTML lineage audit |
| Failed immutable run | A19/A1 DOI-link assumption |
| In-flight run | A21/A1; natural close required; inventory-only interpretation |
| A22 execution | Not started; waits for A21 atomic close |
| Source gate | 4 support-qualified; 3 comparable analysis-eligible; 0 holdout |
| Training / scoring | No-Go / No-Go |

A22 was frozen before A21's final aggregate. It corrects mapping-key position proof, required/optional/forbidden fields, and ordinary known reconstruction versus unknown-global failure. No Stanford semantic numeric, endpoint, support, or model result exists yet.
"""
    state_json = OUTPUTS / state_json_name
    state_md_path = OUTPUTS / state_md_name
    _write_new(state_json, json.dumps(state, indent=2) + "\n")
    _write_new(state_md_path, state_md)
    old_state_pointer = json.loads(
        (OUTPUTS / "CURRENT_RESEARCH_STATE_POINTER.json").read_text(encoding="utf-8")
    )
    _replace_json(
        OUTPUTS / "CURRENT_RESEARCH_STATE_POINTER.json",
        {
            "schema_version": "lifetwin.current_research_state_pointer.v1",
            "current_state_json": state_json_name,
            "current_state_markdown": state_md_name,
            "sha256": {
                state_json_name: _sha256(state_json),
                state_md_name: _sha256(state_md_path),
            },
            "protocol_pointer": "../q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json",
            "execution_pointer": "EXECUTION_STATUS_CURRENT_POINTER.json",
            "source_gate_pointer": "SOURCE_GATE_CURRENT_POINTER.json",
            "historical_state_files_preserved": True,
            "supersedes": [
                old_state_pointer["current_state_json"],
                old_state_pointer["current_state_markdown"],
                *old_state_pointer.get("supersedes", []),
            ],
        },
    )
    print(now)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
