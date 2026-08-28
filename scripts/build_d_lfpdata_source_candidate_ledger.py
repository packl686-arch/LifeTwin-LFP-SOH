"""Convert the metadata-only D:/LFPData inventory into a no-access candidate ledger."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path


ROOT = Path("research/early_cycle_shift/reproducibility")
INVENTORY = ROOT / "D_LFPDATA_OUTCOME_FREE_INVENTORY_V0_20260826.json"
OUT_JSON = ROOT / "D_LFPDATA_SOURCE_CANDIDATE_LEDGER_V0_20260826.json"
OUT_MD = ROOT / "D_LFPDATA_SOURCE_CANDIDATE_LEDGER_V0_20260826.md"

CURRENT_OR_ALREADY_AUDITED = {
    "FastCharge": "MATR A2 support computation already completed; do not re-open under this ledger",
    "ISU_ILCC_Figshare_v2_raw": "ISU A2R1 support computation already completed; do not re-open under this ledger",
    "BatteryLife_v11_Michigan_processed": "Michigan support computation already completed; measurement comparability remains blocked",
    "BatteryLife_code_3b17bb5": "wrapper provenance only; not a source family",
    "BatteryLife_v11_Stanford_processed": "Stanford representation audits exist; no numeric endpoint qualification",
    "BatteryLife_v11_Stanford2_processed": "Stanford representation candidate; no numeric endpoint qualification",
    "Stanford_Formation_original_20240731": "Stanford raw/formation candidate; endpoint identity unresolved",
    "TONGJI_Zenodo_6405084_raw": "process-sealed internal holdout candidate with aggregate exposure; individual truth closed",
    "TONGJI_Zenodo_6405084_metadata": "Tongji metadata only; not external validation",
}

# This map is deliberately keyed by source-family/representation rather than by
# the local directory name.  A new inventory entry must not erase an earlier
# project result, and a processed wrapper must never become a second family.
EXISTING_PROJECT_EVIDENCE = {
    "FastCharge": {
        "source_family_id": "MATR_A123_FASTCHARGE",
        "project_evidence_status": "current_A35R1_nominal_support_only",
        "existing_artifacts": ["research/early_cycle_shift/q1_v2_outputs/matr35r1a2/COMPLETE.json"],
    },
    "ISU_ILCC_Figshare_v2_raw": {
        "source_family_id": "UCONN_ISU_ILCC_AGING",
        "project_evidence_status": "current_A35R1_support_only",
        "existing_artifacts": ["research/early_cycle_shift/q1_v2_outputs/isu35r1a2r1/COMPLETE.json"],
    },
    "BatteryLife_v11_Michigan_processed": {
        "source_family_id": "MICHIGAN_BATTERY_LAB_NMC",
        "project_evidence_status": "current_A35R1_support_only",
        "existing_artifacts": ["research/early_cycle_shift/q1_v2_outputs/m35r1a1/COMPLETE.json"],
    },
    "SDU_Zenodo_14859405_V1": {
        "source_family_id": "SDU_MULTI_STAGE_NMC",
        "project_evidence_status": "historical_operational_support_measurement_comparability_blocked",
        "existing_artifacts": ["research/early_cycle_shift/q1_v2_outputs/sdu_interval_qualification_v2_1_a8_a3/COMPLETE.json", "research/early_cycle_shift/q1_v2_outputs/sdu_a8_postclose_measurement_construct_audit_20260824/measurement_construct_audit.json"],
    },
    "XJTU_Zenodo_10963339_V1": {
        "source_family_id": "XJTU_NMC",
        "project_evidence_status": "historical_A5_support_gate_failed_process_sealed_holdout",
        "existing_artifacts": ["research/early_cycle_shift/q1_v2_outputs/xjtu_interval_qualification_v2_1_a5_a2/aggregate_qualification.json"],
    },
    "HUST_Mendeley_v2_original": {
        "source_family_id": "HUST_LFP_DISCHARGE_PROTOCOLS",
        "project_evidence_status": "historical_auxiliary_event_gate_failed",
        "existing_artifacts": [],
    },
    "SNL LFP": {
        "source_family_id": "SNL_COMMERCIAL_18650",
        "project_evidence_status": "historical_auxiliary_event_gate_failed",
        "existing_artifacts": [],
    },
    "BatteryLife_code_3b17bb5": {
        "source_family_id": "BATTERYLIFE_WRAPPER_PROVENANCE",
        "project_evidence_status": "wrapper_provenance_only_not_a_source_family",
        "existing_artifacts": ["research/early_cycle_shift/q1_v2_outputs/stanford_mapping_key_a22_a1"],
    },
    "TONGJI_Zenodo_6405084_raw": {
        "source_family_id": "TONGJI_COMMERCIAL_18650",
        "project_evidence_status": "process_sealed_internal_holdout_with_aggregate_exposure_individual_truth_closed",
        "existing_artifacts": [],
    },
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    inventory = json.loads(INVENTORY.read_text(encoding="utf-8"))
    entries = []
    for item in inventory["entries"]:
        name = item["name"]
        if name in CURRENT_OR_ALREADY_AUDITED:
            role = "known_or_audited_non_open_candidate"
            boundary = CURRENT_OR_ALREADY_AUDITED[name]
        elif item["role"] == "project_scratch_or_custody":
            role = "excluded_project_scratch_or_custody"
            boundary = "not a scientific source candidate"
        else:
            role = "candidate_requires_new_protocol"
            boundary = "identity, license, measurement construct, endpoint, and leakage audits not performed"
        entries.append({
            "candidate_name": name,
            "source_family_id": EXISTING_PROJECT_EVIDENCE.get(name, {}).get("source_family_id"),
            "inventory_evaluation_status": "not_evaluated_in_this_inventory",
            "project_evidence_status": EXISTING_PROJECT_EVIDENCE.get(name, {}).get("project_evidence_status", "no_prior_project_artifact_linked"),
            "existing_artifacts": EXISTING_PROJECT_EVIDENCE.get(name, {}).get("existing_artifacts", []),
            "role": role,
            "boundary": boundary,
            "file_count": item["file_count"],
            "byte_count": item["byte_count"],
            "extension_counts": item["extension_counts"],
            "latest_mtime": item["latest_mtime"],
            "payload_bytes_opened_by_this_ledger": False,
            "individual_truth_opened_by_this_ledger": False,
            "scientific_qualification_status": "not_evaluated",
        })
    payload = {
        "schema_version": "lifetwin.d_lfpdata.source_candidate_ledger.v0.1",
        "status": "outcome_free_candidate_ledger_not_scientific_result",
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(),
        "inventory_path": str(INVENTORY).replace("\\", "/"),
        "inventory_sha256": sha(INVENTORY),
        "candidate_count": sum(item["role"] == "candidate_requires_new_protocol" for item in entries),
        "new_candidate_entry_count": sum(item["role"] == "candidate_requires_new_protocol" and item.get("source_family_id") is None for item in entries),
        "already_audited_or_crosswalked_entry_count": sum(item.get("source_family_id") is not None for item in entries),
        "support_or_model_count_increment": 0,
        "entries": entries,
        "next_protocol_rule": "choose a candidate only after a dated source-specific identity/measurement/endpoint contract; no result-driven rescue or role switching",
    }
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    md_lines = [
        "# D:/LFPData 来源候选台账（只读、无结局）",
        "",
        f"生成时间：`{payload['generated_at']}`",
        f"本次 inventory 候选条目：{payload['candidate_count']}；其中真正未建立项目血缘的新条目：{payload['new_candidate_entry_count']}；已有项目血缘/交叉表条目：{payload['already_audited_or_crosswalked_entry_count']}；当前科学来源增量：0。",
        "",
        "这份台账只使用文件系统元数据：没有打开容量、寿命、个体标签或 ZIP/Pickle payload。所有 `candidate_requires_new_protocol` 项都只是候选，不能称为新来源、可比来源或留出。",
        "",
        "| 名称 | 角色 | 规模（文件/字节） | 当前边界 |",
        "|---|---|---:|---|",
    ]
    for item in entries:
        prior = item.get("project_evidence_status", "")
        md_lines.append(f"| `{item['candidate_name']}` | {item['role']} | {item['file_count']} / {item['byte_count']} | {item['boundary']}；项目血缘：{prior} |")
    md_lines += ["", "下一步必须为选定候选建立新日期协议：身份键、测量构念、坐标、参考容量、观测/删失机制、泄漏防火墙和停止规则先锁定，再决定是否数值访问。"]
    OUT_MD.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print(json.dumps({"ledger": str(OUT_JSON), "candidate_count": payload["candidate_count"], "support_or_model_count_increment": 0}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
