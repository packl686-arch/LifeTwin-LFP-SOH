"""Close the outcome-free D:/LFPData inventory without adding science counts."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
REPRO = ROOT / "reproducibility"
NEXT_SOURCE = "D_LFPDATA_SOURCE_SELECTION"
NEXT_RUN = "D_LFPDATA_SOURCE_SELECTION_V0_20260826"
STATE_NAME = "CURRENT_RESEARCH_STATE_V2_1_A35R1_D_LFPDATA_INVENTORY_COMPLETE_20260826.json"
EXEC_NAME = "CURRENT_EXECUTION_STATUS_V2_1_A35R1_D_LFPDATA_INVENTORY_COMPLETE_20260826.json"
ENDPOINT_NAME = "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_D_LFPDATA_INVENTORY_COMPLETE_20260826.json"
SOURCE_NAME = "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_D_LFPDATA_INVENTORY_COMPLETE_20260826.json"
INVENTORY = REPRO / "D_LFPDATA_OUTCOME_FREE_INVENTORY_V0_20260826.json"
LEDGER = REPRO / "D_LFPDATA_SOURCE_CANDIDATE_LEDGER_V0_20260826.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def jb(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, data: bytes) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def current(pointer: str, field: str) -> dict:
    p = json.loads((OUT / pointer).read_text(encoding="utf-8"))
    return json.loads((OUT / p[field]).read_text(encoding="utf-8"))


def main() -> int:
    if not INVENTORY.is_file() or not LEDGER.is_file():
        raise RuntimeError("D:/LFPData inventory/ledger missing")
    now = datetime.now(timezone.utc).astimezone().isoformat()
    inventory_evidence = {"path": str(INVENTORY).replace("\\", "/"), "sha256": sha(INVENTORY), "payload_bytes_opened": False, "scientific_qualification_evaluated": False}
    ledger_payload = json.loads(LEDGER.read_text(encoding="utf-8"))
    ledger_evidence = {"path": str(LEDGER).replace("\\", "/"), "sha256": sha(LEDGER), "candidate_count": int(ledger_payload.get("candidate_count", 0)), "new_candidate_entry_count": int(ledger_payload.get("new_candidate_entry_count", 0)), "already_audited_or_crosswalked_entry_count": int(ledger_payload.get("already_audited_or_crosswalked_entry_count", 0)), "support_or_model_count_increment": 0}
    state = current("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json")
    state.update({"schema_version": "lifetwin.current_research_state.v2.1.a35r1.d_lfpdata_inventory_complete", "state": "A35R1_d_lfpdata_inventory_complete_source_selection_pending", "status_time": now, "in_flight_execution": None, "next_fixed_source": NEXT_SOURCE, "next_fixed_run_id": NEXT_RUN, "remaining_fixed_source_order": [NEXT_SOURCE], "support_qualified_development_families": 4, "current_generation_support_qualified_development_families": 3, "support_qualification_attempt_count": 3, "unique_support_source_family_ids": ["MATR_A123_FASTCHARGE", "UCONN_ISU_ILCC_AGING", "MICHIGAN_BATTERY_LAB_NMC", "SDU_MULTI_STAGE_NMC"], "current_generation_source_family_ids": ["MATR_A123_FASTCHARGE", "UCONN_ISU_ILCC_AGING", "MICHIGAN_BATTERY_LAB_NMC"], "D_LFPDATA_outcome_free_inventory": inventory_evidence, "D_LFPDATA_candidate_ledger": ledger_evidence, "scientific_evidence_increased_by_state_transition_mechanics": False})
    execution = current("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json")
    execution.update({"schema_version": "lifetwin.execution_status.v2.1.a35r1.d_lfpdata_inventory_complete", "execution_status": "d_lfpdata_inventory_complete_source_selection_pending", "status_time": now, "in_flight_execution": None, "next_fixed_source": NEXT_SOURCE, "next_fixed_run_id": NEXT_RUN, "D_LFPDATA_outcome_free_inventory": inventory_evidence, "D_LFPDATA_candidate_ledger": ledger_evidence})
    endpoint = current("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json")
    endpoint.update({"schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.d_lfpdata_inventory_complete", "status_time": now, "endpoint_status": "A35R1_three_source_support_complete_source_selection_pending", "scientific_evidence_increased_by_pointer_update": False})
    source = current("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json")
    source.update({"schema_version": "lifetwin.current_source_gate_status.v2.1.a35r1.d_lfpdata_inventory_complete", "status_time": now, "D_LFPDATA_outcome_free_inventory": inventory_evidence, "D_LFPDATA_candidate_ledger": ledger_evidence, "D_LFPDATA_source_selection_pending": True, "scientific_evidence_increased_by_pointer_update": False})
    source["counts"].update({"support_qualified_development_families": 4, "unique_support_qualified_source_families": 4, "current_generation_support_qualified_source_families": 3, "support_qualification_attempt_count": 3, "analysis_eligible_comparable_development_families": 3, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0})
    source["ISU_A35R1_A1_terminal_failure"] = {"run_id": "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1", "failed_path": "research/early_cycle_shift/q1_v2_outputs/isu35r1a1/FAILED.json", "failed_sha256": sha(OUT / "isu35r1a1/FAILED.json"), "manifest_metadata_read_and_hashed": True, "raw_archive_container_bytes_hashed": True, "raw_archive_member_payload_opened": False, "individual_numeric_or_outcome_values_opened": False, "access_status": "execution_failed_during_snapshot_manifest_schema_validation", "support_count_increment": 0, "scientific_gate_status": "not_evaluable_execution_failure"}
    protocol_path = ROOT / "q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json"
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    protocol.update({"current_state_status": "d_lfpdata_inventory_complete_source_selection_pending", "current_state_transition_id": "A35R1_D_LFPDATA_INVENTORY_COMPLETE_20260826", "execution_status": "d_lfpdata_inventory_complete_source_selection_pending", "in_flight_execution": None, "next_fixed_source": NEXT_SOURCE, "next_fixed_run_id": NEXT_RUN, "scientific_evidence_increased_by_pointer_update": False})
    entries = [(STATE_NAME, state, "# A35R1 current state | D:/LFPData inventory complete\n\n- D:/LFPData was inventoried using metadata only; no payload or outcome was opened.\n- Unique support-qualified source families: 4; A35R1 current-generation support families: 3.\n- Candidate selection and any new numeric protocol remain pending.\n"), (EXEC_NAME, execution, "# A35R1 execution status | D:/LFPData inventory complete\n\n- The inventory is a governance artifact, not a source qualification or model result.\n"), (ENDPOINT_NAME, endpoint, "# A35R1 endpoint status | source selection pending\n\n- Three current support computations remain non-comparable/model-not-ready.\n"), (SOURCE_NAME, source, "# A35R1 source gate | D:/LFPData inventory complete\n\n- Four unique support-qualified families (three current A35R1), three historical comparable families, zero corrected model-ready, zero holdout.\n")]
    for name, value, md in entries:
        atomic(OUT / name, jb(value))
        atomic(OUT / (name[:-5] + ".md"), md.encode("utf-8"))
    for pointer_name, field, md_field, name in [("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json", "current_state_markdown", entries[0][0]), ("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", entries[1][0]), ("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", entries[2][0]), ("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", entries[3][0])]:
        path = OUT / pointer_name
        p = json.loads(path.read_text(encoding="utf-8"))
        md = name[:-5] + ".md"
        p[field] = name
        p[md_field] = md
        p["execution_status"] = "d_lfpdata_inventory_complete_source_selection_pending"
        p["in_flight_execution"] = None
        p["sha256"] = {name: sha(OUT / name), md: sha(OUT / md)}
        p["scientific_evidence_increased_by_pointer_update"] = False
        atomic(path, jb(p))
    atomic(protocol_path, jb(protocol))
    atomic(ROOT / "CURRENT_STATUS.md", (f"# LifeTwin A35R1 当前状态｜三来源支持完成、D:/LFPData 盘点完成\n\n状态时间：`{now}`\n\n- MATR A2：nominal 1.1 Ah，134 at-risk、83 interval events、51 right-censored；支持门结果，比较/模型增量 0。\n- Michigan：40 at-risk、40 interval events、0 right-censored；支持门结果，比较/模型增量 0。\n- ISU A2R1：189 at-risk、174 interval events、15 right-censored；支持门结果，比较/模型增量 0。\n- 当前唯一支持合格来源家族 4 个（MATR、ISU、Michigan、SDU）；A35R1 本代已完成支持计算的唯一家族 3 个。重认证次数不增加 family count。历史可比来源 3 个，校正后模型就绪来源 0 个，区间内部留出 0 个。三来源的 planned schedule/CAR/共同日程敏感性仍未完成。\n- ISU A1 执行失败的访问边界：manifest/容器文件元数据读取并哈希；原始压缩成员 payload 未打开；个体数值/结局未访问。\n- `D:/LFPData` 已完成只读、无结局盘点：候选项仍未资格化，科学来源增量 0；新增数据不会自动进入当前模型路径。\n- 下一步是为选定候选建立新日期协议，先锁身份/测量/端点/泄漏规则，再决定数值访问。\n- 训练、预测承诺、留出数值访问和评分仍为 No-Go；Tongji 仍为 process-sealed internal holdout with aggregate qualification exposure；JCR Q1 仍未达到。\n\nq1_v2_current_effective_protocol = a35r1_\nq1_v2_latest_completed_execution = isu_a2r1_support_completed_\nq1_v2_latest_terminal_attempt = isu_a2r1_support_completed_\nq1_v2_in_flight_execution = none_\ncurrent_evidence_map = research/early_cycle_shift/reproducibility/CURRENT_EVIDENCE_MAP_POINTER.json\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
