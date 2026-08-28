from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
PROTO = ROOT / "q1_protocol_v2"
RUN = OUT / "nasa_a42r1a1"
CROSSWALK = RUN / "campaign_cell_crosswalk.json"
COMPLETE = RUN / "COMPLETE.json"
RUN_ID = "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42R1_V2_1_A1"
NEXT_RUN = "NASA_AMES_RANDOM_WALK_NUMERIC_QUALIFICATION_A43_V2_1_A1"
STATE_NAME = "CURRENT_RESEARCH_STATE_V2_1_A35R1_NASA_A42R1_COMPLETE_20260826.json"
EXEC_NAME = "CURRENT_EXECUTION_STATUS_V2_1_A35R1_NASA_A42R1_COMPLETE_20260826.json"
ENDPOINT_NAME = "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_NASA_A42R1_COMPLETE_20260826.json"
SOURCE_NAME = "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_NASA_A42R1_COMPLETE_20260826.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, payload: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(payload)
    os.replace(temporary, path)


def current(pointer_name: str, field: str = "current_status_json") -> dict:
    pointer = json.loads((OUT / pointer_name).read_text(encoding="utf-8"))
    return json.loads((OUT / pointer[field]).read_text(encoding="utf-8"))


def main() -> int:
    if not CROSSWALK.is_file() or not COMPLETE.is_file():
        raise RuntimeError("A42R1 crosswalk terminal evidence missing")
    aggregate = json.loads(CROSSWALK.read_text(encoding="utf-8"))
    crosswalk = aggregate.get("crosswalk", {})
    if aggregate.get("run_id") != RUN_ID or aggregate.get("source_family_id") != "NASA_AMES_18650":
        raise RuntimeError("A42R1 crosswalk identity invalid")
    if crosswalk.get("raw_payload_opened") is not False or crosswalk.get("numeric_values_opened") is not False or crosswalk.get("support_or_model_count_increment") != 0:
        raise RuntimeError("A42R1 crosswalk boundary invalid")
    now = datetime.now(timezone.utc).astimezone().isoformat()
    state = current("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json")
    execution = current("EXECUTION_STATUS_CURRENT_POINTER.json")
    endpoint = current("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json")
    source = current("SOURCE_GATE_CURRENT_POINTER.json")
    evidence = {
        "run_id": RUN_ID,
        "crosswalk_path": str(CROSSWALK).replace("\\", "/"),
        "crosswalk_sha256": sha(CROSSWALK),
        "complete_path": str(COMPLETE).replace("\\", "/"),
        "complete_sha256": sha(COMPLETE),
        "source_family_id": "NASA_AMES_18650",
        "campaigns_kept_separate": ["NASA_AMES_RANDOM_WALK", "NASA_AMES_ORDINARY_AGEING"],
        "chemistry_status": "unknown_li_ion_not_lfp_confirmed",
        "payload_bytes_opened": False,
        "numeric_values_opened": False,
        "individual_rows_opened": False,
        "endpoint_events_created": False,
        "support_or_model_count_increment": 0,
        "analysis_eligible_comparable_family_increment": 0,
        "model_ready_family_increment": 0,
        "holdout_family_increment": 0,
        "parent_A42_path_failure": "research/early_cycle_shift/A42_PATH_CONTRACT_FAILURE_20260826.json",
        "next_run_id": NEXT_RUN,
    }
    for value in (state, execution, endpoint, source):
        value["status_time"] = now
        value["in_flight_execution"] = None
        value["latest_completed_execution"] = RUN_ID
        value["latest_terminal_attempt"] = RUN_ID
        value["next_fixed_source"] = "NASA_AMES_18650"
        value["next_fixed_run_id"] = NEXT_RUN
        value["scientific_evidence_increased_by_state_transition_mechanics"] = False
        value["scientific_evidence_increased_by_pointer_update"] = False
    state.update({
        "schema_version": "lifetwin.current_research_state.v2.1.a35r1.nasa_a42r1_complete",
        "state": "A35R1_nasa_a42r1_crosswalk_complete_numeric_pending",
        "NASA_A42R1_crosswalk_evidence": evidence,
    })
    execution.update({
        "schema_version": "lifetwin.execution_status.v2.1.a35r1.nasa_a42r1_complete",
        "execution_status": "nasa_a42r1_crosswalk_complete_numeric_pending",
        "NASA_A42R1_crosswalk_evidence": evidence,
        "training_authorized": False,
        "prediction_commitment_authorized": False,
        "holdout_numeric_access_authorized": False,
        "holdout_scoring_authorized": False,
    })
    endpoint.update({
        "schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.nasa_a42r1_complete",
        "endpoint_status": "A35R1_nasa_a42r1_crosswalk_complete_numeric_pending",
        "NASA_A42R1_crosswalk_evidence": evidence,
        "corrected_endpoint_model_ready_development_families": 0,
        "interval_internal_holdout_families": 0,
        "training_authorized": False,
    })
    source.update({
        "schema_version": "lifetwin.current_source_gate_status.v2.1.a35r1.nasa_a42r1_complete",
        "current_snapshot_status": "nasa_a42r1_crosswalk_complete_no_scientific_increment",
        "execution_status": "nasa_a42r1_crosswalk_complete_numeric_pending",
        "NASA_A42R1_crosswalk_evidence": evidence,
        "latest_completed_execution": RUN_ID,
        "latest_terminal_attempt": RUN_ID,
    })
    source["counts"] = dict(source["counts"])
    source["counts"].update({
        "support_qualified_development_families": 4,
        "unique_support_qualified_source_families": 4,
        "current_generation_support_qualified_source_families": 3,
        "analysis_eligible_comparable_development_families": 3,
        "corrected_endpoint_model_ready_development_families": 0,
        "interval_internal_holdout_families": 0,
        "support_qualification_attempt_count": 3,
    })
    entries = [
        (STATE_NAME, state, "# A35R1 current state | NASA A42R1 crosswalk complete\n\n- NASA random-walk and ordinary-ageing campaigns remain separate pending numeric audit.\n"),
        (EXEC_NAME, execution, "# A35R1 execution status | NASA A42R1 crosswalk complete\n\n- A42R1 is metadata-only and adds no scientific source/model count.\n"),
        (ENDPOINT_NAME, endpoint, "# A35R1 endpoint status | NASA A42R1 crosswalk\n\n- No endpoint or risk set was created.\n"),
        (SOURCE_NAME, source, "# A35R1 source gate | NASA A42R1 crosswalk\n\n- NASA is still prior-exposed development-only; numeric qualification is pending.\n"),
    ]
    for name, value, markdown in entries:
        atomic(OUT / name, dump(value))
        atomic(OUT / (name[:-5] + ".md"), markdown.encode("utf-8"))
    pointer_specs = [
        ("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json", "current_state_markdown", STATE_NAME),
        ("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", EXEC_NAME),
        ("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", ENDPOINT_NAME),
        ("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", SOURCE_NAME),
    ]
    for pointer_name, json_field, md_field, name in pointer_specs:
        path = OUT / pointer_name
        pointer = json.loads(path.read_text(encoding="utf-8"))
        pointer[json_field] = name
        pointer[md_field] = name[:-5] + ".md"
        pointer["execution_status"] = "nasa_a42r1_crosswalk_complete_numeric_pending"
        pointer["in_flight_execution"] = None
        pointer["sha256"] = {name: sha(OUT / name), name[:-5] + ".md": sha(OUT / (name[:-5] + ".md"))}
        pointer["scientific_evidence_increased_by_pointer_update"] = False
        atomic(path, dump(pointer))
    protocol_pointer_path = PROTO / "PROTOCOL_CURRENT_POINTER.json"
    protocol_pointer = json.loads(protocol_pointer_path.read_text(encoding="utf-8"))
    protocol_pointer.update({
        "current_state_status": "nasa_a42r1_crosswalk_complete_numeric_pending",
        "execution_status": "nasa_a42r1_crosswalk_complete_numeric_pending",
        "current_state_transition_id": "A35R1_NASA_A42R1_COMPLETE_20260826",
        "in_flight_execution": None,
        "latest_completed_execution": RUN_ID,
        "latest_terminal_attempt": RUN_ID,
        "next_fixed_source": "NASA_AMES_18650",
        "next_fixed_run_id": NEXT_RUN,
        "source_count_increment": 0,
        "scientific_evidence_increased_by_pointer_update": False,
    })
    atomic(protocol_pointer_path, dump(protocol_pointer))
    status = f"""# LifeTwin A35R1 当前状态｜NASA A42R1 交叉表完成、数值资格待开始

状态时间：`{now}`

- A42R1 仅完成 D:/LFPData 的 outcome-free campaign–cell–coordinate–endpoint 交叉表：NASA random-walk 与 ordinary-ageing 分开审计，但保守地仍为一个 `NASA_AMES_18650` prior-exposed development family。
- 28 个随机步行 MAT 与 RDA 镜像不是 56 个独立样本；普通老化 38 个 MAT 路径去重后为 34 个文件名身份，B0025–B0028 重复路径不重复计数。
- 当前化学体系仍记为 unknown/not LFP-confirmed；reference benchmark 不改名为 physical cycle 100；事件、删失、容量和端点均未读取。
- A42 首次启动因输出路径契约失败而终止；A42R1 是新 run ID 的工程修复，失败血缘永久保留；A42R1 仍未读取数值。
- support/comparable/model-ready/holdout 增量均为 0。下一步必须先冻结并测试数值适配器，再决定是否进行 prior-exposed development qualification。
- 当前唯一支持合格来源家族 4 个；A35R1 本代支持家族 3 个；分析可比 3 个（仍受测量/巡检敏感性约束）；校正后 model-ready 0 个；区间内部留出 0 个。
- 训练、预测承诺、Tongji 个体真值访问和留出评分仍为 No-Go；JCR Q1 仍未达到。

q1_v2_current_effective_protocol = a35r1
q1_v2_latest_completed_execution = {RUN_ID}
q1_v2_in_flight_execution = none
current_evidence_map = research/early_cycle_shift/reproducibility/CURRENT_EVIDENCE_MAP_POINTER.json
"""
    atomic(ROOT / "CURRENT_STATUS.md", status.encode("utf-8"))
    print(json.dumps({"execution_status": "nasa_a42r1_crosswalk_complete_numeric_pending", "latest_completed_execution": RUN_ID, "source_family": "NASA_AMES_18650", "support_or_model_count_increment": 0}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
