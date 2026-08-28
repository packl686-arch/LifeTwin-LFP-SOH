"""Validate the A72R2 correction-one current reconciliation."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "research" / "early_cycle_shift"
OUTPUTS = RESEARCH / "q1_v2_outputs"
REPRO = RESEARCH / "reproducibility"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise RuntimeError(f"expected JSON object: {path}")
    return value


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def workspace_path(relative: str) -> Path:
    path = (ROOT / relative).resolve()
    path.relative_to(ROOT)
    require(path.is_file(), f"missing bound file: {relative}")
    return path


def main() -> int:
    transaction_pointer = load(OUTPUTS / "CURRENT_STATE_TRANSACTION_POINTER.json")
    require("ROUTE_CORRECTION1_RECONCILIATION" in str(transaction_pointer.get("transition_id")), "current transaction is not correction one")
    require(transaction_pointer.get("latest_completed_execution") == "A72R2_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_A1_20260828", "latest execution drift")
    require(transaction_pointer.get("in_flight_execution") is None, "unexpected in-flight execution")
    require(transaction_pointer.get("scientific_evidence_increased_by_commit_pointer") is False, "fact correction misclassified as science")
    transaction_path = OUTPUTS / str(transaction_pointer["transaction_manifest"])
    require(sha256(transaction_path) == transaction_pointer.get("transaction_manifest_sha256"), "transaction hash drift")
    transaction = load(transaction_path)
    require(transaction.get("current_pointer_candidate_sha256") == transaction_pointer.get("current_files_sha256"), "current hash map mismatch")
    for relative, expected in transaction_pointer["current_files_sha256"].items():
        require(sha256(workspace_path(relative)) == expected, f"current file hash drift: {relative}")
    for relative, expected in transaction.get("immutable_output_sha256", {}).items():
        require(sha256(workspace_path(relative)) == expected, f"immutable evidence drift: {relative}")

    protocol = load(RESEARCH / "q1_protocol_v2" / "PROTOCOL_CURRENT_POINTER.json")
    require(protocol.get("execution_status") == "a72r2_rwth_holdout_score_complete", "protocol execution summary is stale")
    require(protocol.get("interval_internal_holdout_family_count") == 1, "protocol holdout count is stale")
    overlay = protocol.get("route_correction_one_overlay", {})
    require(overlay.get("tongji_role") == "consumed_failed_holdout", "protocol Tongji role drift")
    require(overlay.get("available_unseen_existing_holdouts") == [], "protocol invents unseen holdout")
    require(overlay.get("correction_three_status") == "not_started_waiting_user_confirmation", "correction three started early")

    endpoint_pointer = load(OUTPUTS / "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json")
    require(endpoint_pointer.get("interval_internal_holdout_family_count") == 1, "endpoint pointer holdout count is stale")

    index_pointer = load(RESEARCH / "FINAL_DELIVERABLES_INDEX_CURRENT_POINTER.json")
    index = load(workspace_path(index_pointer["current_index_json"]))
    require(sha256(workspace_path(index_pointer["current_index_json"])) == index_pointer.get("json_sha256"), "index JSON hash drift")
    require(sha256(workspace_path(index_pointer["current_index_markdown"])) == index_pointer.get("markdown_sha256"), "index Markdown hash drift")
    index_state = index["current_scientific_state"]
    require(index_state.get("tongji_truth_accessed") is True, "index says Tongji truth is sealed")
    require(index_state.get("tongji_role") == "consumed_failed_internal_holdout_never_training_never_reused", "index Tongji role drift")
    require(index_state.get("scored_process_sealed_internal_holdout_families") == 1, "index RWTH holdout count drift")
    require(index_state.get("existing_unseen_holdout_families") == 0, "index invents unseen holdout")

    roadmap_pointer = load(REPRO / "D_LFPDATA_NUMERIC_ACCESS_ROADMAP_CURRENT_POINTER.json")
    roadmap = load(workspace_path(roadmap_pointer["current_roadmap_json"]))
    require(sha256(workspace_path(roadmap_pointer["current_roadmap_json"])) == roadmap_pointer.get("json_sha256"), "roadmap JSON hash drift")
    require(sha256(workspace_path(roadmap_pointer["current_roadmap_markdown"])) == roadmap_pointer.get("markdown_sha256"), "roadmap Markdown hash drift")
    state = roadmap["current_scientific_state"]
    require(state.get("pointer") == "A72R2_RWTH_HOLDOUT_SCORE_COMPLETE_20260828", "roadmap state is not A72R2")
    require(state.get("tongji_truth_accessed") is True, "roadmap says Tongji truth is sealed")
    require(state.get("source_specific_pairwise_development_model_families") == 4, "roadmap development count drift")
    require(state.get("scored_process_sealed_internal_holdout_families") == 1, "roadmap holdout count drift")
    require(roadmap["holdout_inventory"].get("available_unseen") == [], "roadmap invents an unseen holdout")
    require(roadmap["holdout_inventory"].get("existing_objects_may_be_promoted_to_holdout") is False, "roadmap permits role switching")
    require(roadmap.get("correction_three_status") == "not_started_waiting_user_confirmation", "roadmap started correction three early")

    status = (RESEARCH / "CURRENT_STATUS.md").read_text(encoding="utf-8")
    for fragment in (
        "A72R2 后路线校正一已对账",
        "Tongji 已在 A64 打开真值并作为失败留出被消耗",
        "当前已评分的过程封存内部留出 family=1",
        "现有其余对象均保持开发、诊断、重复/保管或失败角色",
        "校正三的归因/消融须等待用户确认",
        "历史状态快照｜A44R2（不代表 A72R2 后当前状态）",
    ):
        require(fragment in status, f"CURRENT_STATUS missing: {fragment}")

    result = {
        "validation_status": "passed",
        "transition_id": transaction_pointer["transition_id"],
        "latest_completed_execution": transaction_pointer["latest_completed_execution"],
        "current_index": index_pointer["current_index_id"],
        "current_roadmap": roadmap_pointer["current_roadmap_id"],
        "tongji_role": "consumed_failed_holdout",
        "rwth_role": "scored_process_sealed_internal_holdout",
        "available_unseen_existing_holdouts": 0,
        "correction_three_started": False,
        "scientific_evidence_increment": 0,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
