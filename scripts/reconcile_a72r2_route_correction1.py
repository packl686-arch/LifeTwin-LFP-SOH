"""Publish the append-only A72R2 route-correction-one current view.

This script changes no frozen scientific payload.  It reconciles the mutable
current pointers, human status, final-deliverables index and D-drive roadmap
after Tongji A64 and RWTH A72R2 have both reached terminal truth-access states.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "research" / "early_cycle_shift"
OUTPUTS = RESEARCH / "q1_v2_outputs"
PROTOCOLS = RESEARCH / "q1_protocol_v2"
REPRO = RESEARCH / "reproducibility"

RUN_ID = "A72R2_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_A1_20260828"
EXECUTION_STATUS = "a72r2_rwth_holdout_score_complete"
STATE_ID = "A72R2_ROUTE_CORRECTION1_RECONCILED_20260828"

STATE_NAMES = {
    "research": "CURRENT_RESEARCH_STATE_V2_1_A72R2_ROUTE_CORRECTION1_RECONCILED_20260828.json",
    "execution": "CURRENT_EXECUTION_STATUS_V2_1_A72R2_ROUTE_CORRECTION1_RECONCILED_20260828.json",
    "source": "CURRENT_SOURCE_GATE_STATUS_V2_1_A72R2_ROUTE_CORRECTION1_RECONCILED_20260828.json",
    "endpoint": "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A72R2_ROUTE_CORRECTION1_RECONCILED_20260828.json",
}
STATE_MD_NAMES = {key: value.replace(".json", ".md") for key, value in STATE_NAMES.items()}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise RuntimeError(f"expected JSON object: {path}")
    return value


def atomic_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temporary.write_text(text, encoding="utf-8", newline="\n")
    os.replace(temporary, path)


def atomic_json(path: Path, value: object) -> None:
    atomic_text(path, dump(value))


def write_new_text(path: Path, text: str) -> None:
    if path.exists():
        raise RuntimeError(f"refusing to overwrite append-only artifact: {path}")
    path.write_text(text, encoding="utf-8", newline="\n")


def write_new_json(path: Path, value: object) -> None:
    write_new_text(path, dump(value))


def current_target(pointer_name: str, target_field: str) -> tuple[dict[str, Any], dict[str, Any]]:
    pointer = load(OUTPUTS / pointer_name)
    target_name = pointer.get(target_field)
    if not isinstance(target_name, str):
        raise RuntimeError(f"{pointer_name} missing {target_field}")
    return pointer, load(OUTPUTS / target_name)


def reconciled_state(source: dict[str, Any], *, kind: str, now_text: str) -> dict[str, Any]:
    result = deepcopy(source)
    result.update(
        {
            "state_id": STATE_ID,
            "state_label": (
                "A72R2 positive RWTH internal holdout retained; Tongji consumed failed; "
                "no unseen holdout remains in the existing inventory"
            ),
            "status_time": now_text,
            "execution_status": EXECUTION_STATUS,
            "latest_completed_execution": RUN_ID,
            "latest_terminal_attempt": RUN_ID,
            "in_flight_execution": None,
            "next_fixed_source": None,
            "next_fixed_run_id": None,
            "next_scientific_route": (
                "correction_three_attribution_ablation_waiting_user_confirmation"
            ),
            "route_correction_one": {
                "instruction": "research/early_cycle_shift/USER_ROUTE_CORRECTION_20260828.md",
                "status": "completed_state_reconciliation_only",
                "correction_three_started": False,
                "waiting_for_user_confirmation": True,
            },
            "holdout_inventory": {
                "consumed_failed": ["TONGJI_COMMERCIAL_18650"],
                "consumed_scored": ["RWTH_NMC"],
                "available_unseen": [],
                "existing_objects_may_be_promoted_to_holdout": False,
            },
            "scientific_evidence_increased_by_pointer_update": False,
        }
    )
    boundary = result.setdefault("scientific_evidence_boundary", {})
    boundary.update(
        {
            "tongji": "truth accessed in A64; consumed failed holdout; never training or reused",
            "rwth": "truth scored in A72R2; process-sealed internal holdout; not external/blinded",
            "existing_unseen_holdout": "none",
            "absolute_l80_cross_source_comparability": "blocked",
            "jcr_q1_readiness": "not_reached",
        }
    )
    if kind == "source":
        result["source_gate_decision"] = (
            "A72R2 positive source-specific pairwise internal-holdout score retained; "
            "absolute-L80 comparability remains blocked; no existing family may change to holdout"
        )
    if kind == "endpoint":
        result["interval_internal_holdout_families"] = 1
    return result


def main() -> int:
    required = [
        RESEARCH / "USER_ROUTE_CORRECTION_20260828.md",
        RESEARCH / "CURRENT_STATUS.md",
        RESEARCH / "FINAL_DELIVERABLES_INDEX_V34_20260828.json",
        RESEARCH / "FINAL_DELIVERABLES_INDEX_V34_20260828.md",
        REPRO / "D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V5_20260828.json",
        REPRO / "D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V5_20260828.md",
        OUTPUTS / "rwth_a72r2" / "COMPLETE.json",
        OUTPUTS / "rwth_a72r2" / "rwth_endpoint_qualification_and_holdout_score.json",
        OUTPUTS / "a67_final_four_source_model_a1" / "final_model_commitment.json",
        REPRO / "A64_TONGJI_PAIRWISE_SCORE_RESULT_INDEX_20260827.json",
    ]
    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        raise RuntimeError(f"missing reconciliation inputs: {missing}")

    prior_transaction_pointer_path = OUTPUTS / "CURRENT_STATE_TRANSACTION_POINTER.json"
    prior_transaction_pointer_sha = sha256(prior_transaction_pointer_path)
    prior_transaction_pointer = load(prior_transaction_pointer_path)
    if prior_transaction_pointer.get("latest_completed_execution") != RUN_ID:
        raise RuntimeError("current transaction is not at A72R2")
    prior_manifest = OUTPUTS / str(prior_transaction_pointer["transaction_manifest"])

    pointer_specs = {
        "research": ("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json", "current_state_markdown"),
        "execution": ("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json", "current_status_markdown"),
        "source": ("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json", "current_status_markdown"),
        "endpoint": ("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json", "current_status_markdown"),
    }
    pointers: dict[str, dict[str, Any]] = {}
    current: dict[str, dict[str, Any]] = {}
    for kind, (pointer_name, json_field, _md_field) in pointer_specs.items():
        pointers[kind], current[kind] = current_target(pointer_name, json_field)
        if current[kind].get("execution_status") != EXECUTION_STATUS:
            raise RuntimeError(f"{kind} current target is not A72R2")
        if current[kind].get("latest_completed_execution") != RUN_ID:
            raise RuntimeError(f"{kind} latest completed execution drift")

    state_now = datetime.now().astimezone().isoformat()
    state_md = (
        "# LifeTwin current state | A72R2 route correction one reconciled\n\n"
        f"状态时间：`{state_now}`\n\n"
        "- 最近完成执行为 A72R2；当前无运行中实验。\n"
        "- A67 四来源 source-specific pairwise development model 已完成；A71R3 承诺早于 A72R2 真值访问。\n"
        "- RWTH 已评分：48/48 at risk、48 interval events、0 right-censored；603/818 对可识别；不是 external/blinded validation。\n"
        "- Tongji 已在 A64 访问真值并失败，是已消耗留出；RWTH 也是已评分留出；现有对象中无未触碰 holdout。\n"
        "- current absolute-L80 comparable=0、corrected model-ready=0；source-specific pairwise model families=4；internal holdout families=1。\n"
        "- 下一步校正三尚未启动，等待用户确认。\n"
    )
    state_paths: dict[str, Path] = {}
    state_md_paths: dict[str, Path] = {}
    for kind in pointer_specs:
        path = OUTPUTS / STATE_NAMES[kind]
        md_path = OUTPUTS / STATE_MD_NAMES[kind]
        write_new_json(path, reconciled_state(current[kind], kind=kind, now_text=state_now))
        write_new_text(md_path, state_md)
        state_paths[kind] = path
        state_md_paths[kind] = md_path

    evidence_pointer_path = REPRO / "CURRENT_EVIDENCE_MAP_POINTER.json"
    prior_evidence_pointer = load(evidence_pointer_path)
    prior_map = load(ROOT / str(prior_evidence_pointer["current_map_json"]))
    map_json_name = "CURRENT_EVIDENCE_MAP_A72R2_ROUTE_CORRECTION1_20260828.json"
    map_md_name = "CURRENT_EVIDENCE_MAP_A72R2_ROUTE_CORRECTION1_20260828.md"
    map_json_path = REPRO / map_json_name
    map_md_path = REPRO / map_md_name
    current_map = deepcopy(prior_map)
    current_map.update(
        {
            "map_id": "CURRENT_EVIDENCE_MAP_A72R2_ROUTE_CORRECTION1_20260828",
            "generated_at": state_now,
            "status": "current_A72R2_route_reconciled_waiting_before_attribution",
            "supersedes": prior_map.get("map_id"),
            "holdout_inventory": {
                "TONGJI_COMMERCIAL_18650": "consumed_failed_A64_truth_accessed_never_reuse",
                "RWTH_NMC": "consumed_scored_A72R2_process_sealed_internal_not_external_or_blinded",
                "available_unseen_existing_families": [],
            },
            "next_step": "wait_for_user_confirmation_before_correction_three_attribution_ablation",
            "scientific_evidence_increased_by_map": False,
            "fact_correction_increment": 1,
        }
    )
    current_map["current_scientific_status"].update(
        {
            "source_specific_pairwise_development_model_families": 4,
            "interval_internal_holdout_families": 1,
            "external_or_blinded_holdout_families": 0,
            "tongji_individual_truth_opened": True,
            "tongji_role": "consumed_failed_holdout",
            "rwth_truth_scored": True,
            "existing_unseen_holdout_families": 0,
        }
    )
    write_new_json(map_json_path, current_map)
    write_new_text(
        map_md_path,
        "# Current evidence map | A72R2 route correction one\n\n"
        "A67/A71R3/A72R2 的四来源开发模型、先承诺后真值和 RWTH 正向内部留出结果保持不变。\n\n"
        "Tongji 已在 A64 打开真值并失败；RWTH 已在 A72R2 评分。两者均已消耗，现有 D 盘对象中没有未触碰 holdout。\n\n"
        "当前 absolute-L80 comparable=0、corrected model-ready=0；source-specific pairwise model families=4、scored internal holdout families=1、external/blinded holdout=0。\n\n"
        "校正三尚未启动，等待用户确认。\n",
    )

    index_pointer_path = RESEARCH / "FINAL_DELIVERABLES_INDEX_CURRENT_POINTER.json"
    index_pointer = {
        "schema_version": "lifetwin.final_deliverables_index.current_pointer.v1",
        "current_index_id": "FINAL_DELIVERABLES_INDEX_V34_20260828",
        "current_index_json": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V34_20260828.json",
        "current_index_markdown": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V34_20260828.md",
        "json_sha256": sha256(RESEARCH / "FINAL_DELIVERABLES_INDEX_V34_20260828.json"),
        "markdown_sha256": sha256(RESEARCH / "FINAL_DELIVERABLES_INDEX_V34_20260828.md"),
        "governing_state": STATE_ID,
        "latest_completed_execution": RUN_ID,
        "scientific_evidence_increment_by_pointer": 0,
        "fact_correction_increment": 1,
    }
    atomic_json(index_pointer_path, index_pointer)

    roadmap_pointer_path = REPRO / "D_LFPDATA_NUMERIC_ACCESS_ROADMAP_CURRENT_POINTER.json"
    roadmap_pointer = {
        "schema_version": "lifetwin.d_lfpdata.numeric_access_roadmap.current_pointer.v1",
        "current_roadmap_id": "D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V5_20260828",
        "current_roadmap_json": "research/early_cycle_shift/reproducibility/D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V5_20260828.json",
        "current_roadmap_markdown": "research/early_cycle_shift/reproducibility/D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V5_20260828.md",
        "json_sha256": sha256(REPRO / "D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V5_20260828.json"),
        "markdown_sha256": sha256(REPRO / "D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V5_20260828.md"),
        "governing_state": STATE_ID,
        "tongji_truth_accessed": True,
        "tongji_role": "consumed_failed_holdout",
        "available_unseen_existing_holdouts": [],
        "scientific_evidence_increment_by_pointer": 0,
        "fact_correction_increment": 1,
    }
    atomic_json(roadmap_pointer_path, roadmap_pointer)

    transition_stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    transition_id = f"A72R2_ROUTE_CORRECTION1_RECONCILIATION_{transition_stamp}"
    transition_token = secrets.token_hex(24)

    protocol_pointer_path = PROTOCOLS / "PROTOCOL_CURRENT_POINTER.json"
    protocol = load(protocol_pointer_path)
    protocol.update(
        {
            "execution_status": EXECUTION_STATUS,
            "current_state_status": EXECUTION_STATUS,
            "current_state_transition_id": transition_id,
            "current_state_transition_commit_token": transition_token,
            "interval_internal_holdout_family_count": 1,
            "latest_completed_execution": RUN_ID,
            "latest_terminal_attempt": RUN_ID,
            "in_flight_execution": None,
            "next_fixed_source": None,
            "next_fixed_run_id": None,
            "scientific_evidence_increased_by_pointer_update": False,
            "route_correction_one_overlay": {
                "status": "completed_state_reconciliation_only",
                "instruction_path": "research/early_cycle_shift/USER_ROUTE_CORRECTION_20260828.md",
                "instruction_sha256": sha256(RESEARCH / "USER_ROUTE_CORRECTION_20260828.md"),
                "deliverables_index_pointer": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_CURRENT_POINTER.json",
                "d_lfpdata_roadmap_pointer": "research/early_cycle_shift/reproducibility/D_LFPDATA_NUMERIC_ACCESS_ROADMAP_CURRENT_POINTER.json",
                "tongji_role": "consumed_failed_holdout",
                "rwth_role": "scored_process_sealed_internal_holdout",
                "available_unseen_existing_holdouts": [],
                "correction_three_status": "not_started_waiting_user_confirmation",
            },
        }
    )
    atomic_json(protocol_pointer_path, protocol)

    for kind, (pointer_name, json_field, md_field) in pointer_specs.items():
        pointer = pointers[kind]
        pointer.update(
            {
                json_field: STATE_NAMES[kind],
                md_field: STATE_MD_NAMES[kind],
                "execution_status": EXECUTION_STATUS,
                "latest_completed_execution": RUN_ID,
                "latest_terminal_attempt": RUN_ID,
                "in_flight_execution": None,
                "scientific_evidence_increased_by_pointer_update": False,
            }
        )
        if kind == "endpoint":
            pointer["interval_internal_holdout_family_count"] = 1
        pointer.setdefault("sha256", {})[STATE_NAMES[kind]] = sha256(state_paths[kind])
        pointer["sha256"][STATE_MD_NAMES[kind]] = sha256(state_md_paths[kind])
        atomic_json(OUTPUTS / pointer_name, pointer)

    evidence_pointer = deepcopy(prior_evidence_pointer)
    evidence_pointer.update(
        {
            "current_map_json": f"research/early_cycle_shift/reproducibility/{map_json_name}",
            "current_map_markdown": f"research/early_cycle_shift/reproducibility/{map_md_name}",
            "json_sha256": sha256(map_json_path),
            "markdown_sha256": sha256(map_md_path),
            "scientific_evidence_increased_by_pointer_update": False,
            "fact_correction_increment": 1,
        }
    )
    atomic_json(evidence_pointer_path, evidence_pointer)

    reconciliation_json_path = REPRO / "A72R2_ROUTE_CORRECTION1_STATE_RECONCILIATION_20260828.json"
    reconciliation_md_path = REPRO / "A72R2_ROUTE_CORRECTION1_STATE_RECONCILIATION_20260828.md"
    reconciliation = {
        "schema_version": "lifetwin.a72r2.route_correction_one.reconciliation.v1",
        "reconciliation_id": "A72R2_ROUTE_CORRECTION1_STATE_RECONCILIATION_20260828",
        "status": "completed",
        "completed_at": state_now,
        "instruction_path": "research/early_cycle_shift/USER_ROUTE_CORRECTION_20260828.md",
        "instruction_sha256": sha256(RESEARCH / "USER_ROUTE_CORRECTION_20260828.md"),
        "prior_transaction_manifest": prior_transaction_pointer["transaction_manifest"],
        "prior_transaction_manifest_sha256": sha256(prior_manifest),
        "latest_completed_execution": RUN_ID,
        "in_flight_execution": None,
        "facts": {
            "source_specific_pairwise_development_model_families": 4,
            "current_absolute_l80_comparable_families": 0,
            "current_absolute_l80_model_ready_families": 0,
            "scored_process_sealed_internal_holdout_families": 1,
            "external_or_blinded_holdout_families": 0,
            "tongji_truth_accessed": True,
            "tongji_role": "consumed_failed_internal_holdout",
            "rwth_truth_scored": True,
            "rwth_role": "scored_process_sealed_internal_holdout",
            "available_unseen_existing_holdouts": [],
            "correction_three_started": False,
        },
        "current_entrypoints": {
            "status": "research/early_cycle_shift/CURRENT_STATUS.md",
            "deliverables_index_pointer": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_CURRENT_POINTER.json",
            "d_lfpdata_roadmap_pointer": "research/early_cycle_shift/reproducibility/D_LFPDATA_NUMERIC_ACCESS_ROADMAP_CURRENT_POINTER.json",
            "evidence_map_pointer": "research/early_cycle_shift/reproducibility/CURRENT_EVIDENCE_MAP_POINTER.json",
        },
        "scientific_evidence_increment": 0,
        "fact_correction_increment": 1,
    }
    write_new_json(reconciliation_json_path, reconciliation)
    write_new_text(
        reconciliation_md_path,
        "# A72R2 路线校正一｜状态对账完成\n\n"
        "CURRENT_STATUS、V34 交付索引、V5 D 盘路线图和当前机器指针已统一到 A72R2。\n\n"
        "Tongji=A64 已消耗失败留出；RWTH=A72R2 已评分内部留出；现有对象中无未触碰 holdout。\n\n"
        "本事务只做事实勘误，不增加科学证据。校正三未启动，等待用户确认。\n",
    )

    current_files = {
        "research/early_cycle_shift/CURRENT_STATUS.md": sha256(RESEARCH / "CURRENT_STATUS.md"),
        "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json": sha256(protocol_pointer_path),
        "research/early_cycle_shift/q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json": sha256(OUTPUTS / "CURRENT_RESEARCH_STATE_POINTER.json"),
        "research/early_cycle_shift/q1_v2_outputs/EXECUTION_STATUS_CURRENT_POINTER.json": sha256(OUTPUTS / "EXECUTION_STATUS_CURRENT_POINTER.json"),
        "research/early_cycle_shift/q1_v2_outputs/SOURCE_GATE_CURRENT_POINTER.json": sha256(OUTPUTS / "SOURCE_GATE_CURRENT_POINTER.json"),
        "research/early_cycle_shift/q1_v2_outputs/ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json": sha256(OUTPUTS / "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json"),
        "research/early_cycle_shift/reproducibility/CURRENT_EVIDENCE_MAP_POINTER.json": sha256(evidence_pointer_path),
        f"research/early_cycle_shift/reproducibility/{map_json_name}": sha256(map_json_path),
        f"research/early_cycle_shift/reproducibility/{map_md_name}": sha256(map_md_path),
        "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_CURRENT_POINTER.json": sha256(index_pointer_path),
        "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V34_20260828.json": sha256(RESEARCH / "FINAL_DELIVERABLES_INDEX_V34_20260828.json"),
        "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V34_20260828.md": sha256(RESEARCH / "FINAL_DELIVERABLES_INDEX_V34_20260828.md"),
        "research/early_cycle_shift/reproducibility/D_LFPDATA_NUMERIC_ACCESS_ROADMAP_CURRENT_POINTER.json": sha256(roadmap_pointer_path),
        "research/early_cycle_shift/reproducibility/D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V5_20260828.json": sha256(REPRO / "D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V5_20260828.json"),
        "research/early_cycle_shift/reproducibility/D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V5_20260828.md": sha256(REPRO / "D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V5_20260828.md"),
        "research/early_cycle_shift/reproducibility/A72R2_ROUTE_CORRECTION1_STATE_RECONCILIATION_20260828.json": sha256(reconciliation_json_path),
        "research/early_cycle_shift/reproducibility/A72R2_ROUTE_CORRECTION1_STATE_RECONCILIATION_20260828.md": sha256(reconciliation_md_path),
    }
    immutable = {
        "research/early_cycle_shift/q1_v2_outputs/a67_final_four_source_model_a1/final_model_commitment.json": sha256(OUTPUTS / "a67_final_four_source_model_a1" / "final_model_commitment.json"),
        "research/early_cycle_shift/q1_v2_outputs/rwth_a72r2/COMPLETE.json": sha256(OUTPUTS / "rwth_a72r2" / "COMPLETE.json"),
        "research/early_cycle_shift/q1_v2_outputs/rwth_a72r2/PAYLOAD_MANIFEST.json": sha256(OUTPUTS / "rwth_a72r2" / "PAYLOAD_MANIFEST.json"),
        "research/early_cycle_shift/q1_v2_outputs/rwth_a72r2/rwth_endpoint_qualification_and_holdout_score.json": sha256(OUTPUTS / "rwth_a72r2" / "rwth_endpoint_qualification_and_holdout_score.json"),
        "research/early_cycle_shift/reproducibility/A72R2_RWTH_HOLDOUT_SCORE_SEMANTIC_VALIDATION_20260828.json": sha256(REPRO / "A72R2_RWTH_HOLDOUT_SCORE_SEMANTIC_VALIDATION_20260828.json"),
        "research/early_cycle_shift/reproducibility/A64_TONGJI_PAIRWISE_SCORE_RESULT_INDEX_20260827.json": sha256(REPRO / "A64_TONGJI_PAIRWISE_SCORE_RESULT_INDEX_20260827.json"),
    }
    transaction_name = f"{transition_id}_CURRENT_STATE_TRANSACTION.json"
    transaction_path = OUTPUTS / transaction_name
    transaction = {
        "schema_version": "lifetwin.current_state_transaction.v4.a72r2.route_correction1",
        "transition_id": transition_id,
        "commit_status": "committed",
        "protocol_id": protocol["effective_protocol_id"],
        "effective_protocol_chain_sha256": protocol["effective_protocol_chain_sha256"],
        "activation_commit_token": protocol["activation_commit_token"],
        "state_transition_commit_token": transition_token,
        "commit_pointer_written_last": True,
        "current_pointer_candidate_sha256": current_files,
        "current_files_sha256": current_files,
        "source_gate_pointer_sha256": sha256(OUTPUTS / "SOURCE_GATE_CURRENT_POINTER.json"),
        "immutable_output_sha256": immutable,
        "scientific_evidence_increased_by_commit_pointer": False,
        "fact_correction_increment": 1,
        "prior_transaction_pointer_sha256": prior_transaction_pointer_sha,
        "prior_transaction_manifest": prior_transaction_pointer["transaction_manifest"],
        "prior_transaction_manifest_sha256": sha256(prior_manifest),
        "activation_lock_path": "research/early_cycle_shift/q1_v2_outputs/.A72R2_CURRENT_STATE_TRANSACTION.lock",
        "note": "route correction one reconciles current status/index/roadmap; frozen A64/A72R2 payloads unchanged; correction three not started",
    }
    write_new_json(transaction_path, transaction)

    transaction_pointer = deepcopy(prior_transaction_pointer)
    transaction_pointer.update(
        {
            "schema_version": "lifetwin.current_state_transaction_pointer.v4.a72r2.route_correction1",
            "transition_id": transition_id,
            "transaction_manifest": transaction_name,
            "transaction_manifest_sha256": sha256(transaction_path),
            "state_transition_commit_token": transition_token,
            "state_label": "A72R2 route correction one reconciled; Tongji consumed failed; no unseen existing holdout",
            "latest_completed_execution": RUN_ID,
            "in_flight_execution": None,
            "current_files_sha256": current_files,
            "current_pointer_candidate_sha256": current_files,
            "source_gate_pointer_sha256": transaction["source_gate_pointer_sha256"],
            "scientific_evidence_increased_by_commit_pointer": False,
            "fact_correction_increment": 1,
        }
    )
    atomic_json(prior_transaction_pointer_path, transaction_pointer)
    print(
        dump(
            {
                "status": "committed",
                "transition_id": transition_id,
                "transaction_manifest": transaction_name,
                "correction_three_started": False,
            }
        ),
        end="",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
