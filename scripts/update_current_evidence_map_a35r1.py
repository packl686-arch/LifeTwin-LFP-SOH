"""Build the sole current claim-governance map after A2R1 support completion."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
REPRO = ROOT / "reproducibility"
JSON_NAME = "CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.json"
MD_NAME = "CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.md"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def main() -> int:
    now = datetime.now(timezone.utc).astimezone().isoformat()
    matr = OUT / "matr35r1a2/aggregate_recertification.json"
    isu = OUT / "isu35r1a2r1/aggregate_recertification.json"
    michigan = OUT / "m35r1a1/aggregate_recertification.json"
    farasis_structure = OUT / "farasis37r2a1/aggregate_structure_audit.json"
    farasis_pilot = OUT / "farasis38a1/pilot_semantics_aggregate.json"
    farasis_coordinate = OUT / "farasis39a1/coordinate_audit_aggregate.json"
    farasis_construct = OUT / "farasis40a1/measurement_construct_decision.json"
    d_lfpdata_selection = OUT / "d_lfpdata_selection_a41a1/d_lfpdata_selection_a41a1/source_selection_aggregate.json"
    nasa_a42r1_crosswalk = OUT / "nasa_a42r1a1/campaign_cell_crosswalk.json"
    nasa_a43r2_aggregate = OUT / "nasa_a43r2a1/aggregate_observation_diagnostic.json"
    nasa_a43r2r1_aggregate = OUT / "nasa_a43r2r1a1/coordinate_qc_aggregate.json"
    nasa_a43r2r2r1_aggregate = OUT / "nasa_a43r2r2r1a1/persistence_status_aggregate.json"
    nasa_a43r2r2_engineering_aggregate = OUT / "nasa_a43r2r2a1/persistence_status_aggregate.json"
    nasa_a43r2r2r1_metadata_erratum = REPRO / "A43R2R2R1_PERSISTENCE_STATUS_METADATA_ERRATUM_20260826.json"
    a44r1_aggregate = OUT / "a44r1a1/comparability_aggregate.json"
    a44a1_aggregate = OUT / "a44a1/comparability_aggregate.json"
    a44r1_current_report = REPRO / "A44R1_CURRENT_SOURCE_COMPARABILITY_REPORT_20260826.md"
    source_pointer = OUT / "SOURCE_GATE_CURRENT_POINTER.json"
    current_map = {
        "schema_version": "lifetwin.current_evidence_map.v1",
        "status": "current_claim_governance",
        "generated_at": now,
        "current_protocol_generation": "A35R1_observation_defined_delayed_entry_interval_recertification",
        "supersedes": "research/early_cycle_shift/reproducibility/CURRENT_EVIDENCE_MAP_A35R1_MATR_COMPLETE_20260826.json",
        "current_scientific_status": {
            "support_qualified_unique_source_families": 4,
            "current_generation_support_qualified_unique_source_families": 3,
            "support_qualification_attempt_count": 3,
            "historical_analysis_eligible_comparable_development_families": 3,
            "analysis_eligible_comparable_development_families": 0,
            "corrected_model_ready_development_families": 0,
            "interval_internal_holdout_families": 0,
            "v2_model_results_available": False,
            "strong_baseline_results_available": False,
            "tongji_individual_truth_opened": False,
        },
        "current_claims": [
            {"claim_id": "A35R1_MATR_A2_SUPPORT", "protocol_generation": "A35R1", "evidence_status": "verified_computation_not_model_evidence", "machine_evidence": str(matr).replace("\\", "/"), "machine_evidence_sha256": sha(matr), "claim_boundary": "135 ITT; nominal 1.1 Ah reference; primary 134 at risk, 83 interval events, 51 right-censored; schedule/CAR unresolved; comparable/model-ready increment 0"},
            {"claim_id": "A35R1_MICHIGAN_SUPPORT", "protocol_generation": "A35R1", "evidence_status": "verified_computation_not_model_evidence", "machine_evidence": str(michigan).replace("\\", "/"), "machine_evidence_sha256": sha(michigan), "claim_boundary": "40 at risk and 40 interval events; schedule/CAR unresolved; comparable/model-ready increment 0"},
            {"claim_id": "A35R1_ISU_A2R1_SUPPORT", "protocol_generation": "A35R1", "evidence_status": "verified_computation_not_model_evidence", "machine_evidence": str(isu).replace("\\", "/"), "machine_evidence_sha256": sha(isu), "claim_boundary": "251 ITT; primary 189 at risk, 174 interval events, 15 right-censored; sparse delayed-entry observation process; schedule/CAR unresolved; comparable/model-ready increment 0"},
            {"claim_id": "A37R2_FARASIS_STRUCTURE_ONLY", "protocol_generation": "A37R2_source_specific_overlay", "evidence_status": "verified_structure_not_science", "machine_evidence": str(farasis_structure).replace("\\", "/"), "machine_evidence_sha256": sha(farasis_structure), "claim_boundary": "123 member identities and eight cell-type Parquet footer schemas; row values, endpoint qualification, measurement comparability, support/model increment all 0"},
            {"claim_id": "A38_FARASIS_SEMANTICS_PILOT", "protocol_generation": "A38_source_specific_pilot", "evidence_status": "verified_aggregate_semantics_not_science", "machine_evidence": str(farasis_pilot).replace("\\", "/"), "machine_evidence_sha256": sha(farasis_pilot), "claim_boundary": "Eight path-selected representatives read through DuckDB aggregate queries; schema/segment counts only, no individual rows persisted, no endpoint events, no support/model increment"},
            {"claim_id": "A39_FARASIS_COORDINATE_AUDIT", "protocol_generation": "A39_source_specific_post_A38_diagnostic", "evidence_status": "verified_aggregate_coordinate_diagnostic_not_science", "machine_evidence": str(farasis_coordinate).replace("\\", "/"), "machine_evidence_sha256": sha(farasis_coordinate), "claim_boundary": "Eight A38 representatives; raw Parquet row-order and stable-sorted coordinate diagnostics; all eight were blocked as non-monotonic-or-missing candidate coordinates; no p100/L80, reference capacity, risk set, individual rows, endpoint events, support/model increment, or physical-cycle conclusion"},
            {"claim_id": "A40_FARASIS_MEASUREMENT_CONSTRUCT", "protocol_generation": "A40_source_specific_post_A39_construct_gate", "evidence_status": "verified_metadata_construct_decision_not_science", "machine_evidence": str(farasis_construct).replace("\\", "/"), "machine_evidence_sha256": sha(farasis_construct), "claim_boundary": "Physical-cycle/p100 route excluded for the current main analysis; EFC/time is a separate unactivated route; no raw payload/workbook/individual rows opened, no endpoint events, no support/model increment"},
            {"claim_id": "A41_D_LFPDATA_NASA_SELECTION", "protocol_generation": "A41_metadata_only_source_selection", "evidence_status": "verified_family_crosswalk_not_science", "machine_evidence": str(d_lfpdata_selection).replace("\\", "/"), "machine_evidence_sha256": sha(d_lfpdata_selection), "claim_boundary": "11. Randomized Battery Usage Data Set and 5. Battery Data Set are one prior-exposed NASA_AMES_18650 development family; mirrored R objects and duplicate B0025-B0028 paths are not new families; no payload, numeric values, endpoints, support/model increment, or holdout access"},
            {"claim_id": "A42R1_D_LFPDATA_NASA_CAMPAIGN_CROSSWALK", "protocol_generation": "A42R1_metadata_only_campaign_crosswalk", "evidence_status": "verified_crosswalk_not_science", "machine_evidence": str(nasa_a42r1_crosswalk).replace("\\", "/"), "machine_evidence_sha256": sha(nasa_a42r1_crosswalk), "claim_boundary": "Random-walk and ordinary-ageing campaigns kept separate within one prior-exposed NASA_AMES_18650 family; chemistry remains unknown/not LFP-confirmed; no payload, numeric values, individual rows, events, censoring, support, comparable, model-ready, or holdout increment; A42 path-contract failure is immutable and A43 requires a new protocol"},
            {"claim_id": "A43R2_D_LFPDATA_NASA_OBSERVATION_DIAGNOSTIC", "protocol_generation": "A43R2_observation_sequence_diagnostic", "evidence_status": "verified_numeric_diagnostic_not_science", "machine_evidence": str(nasa_a43r2_aggregate).replace("\\", "/"), "machine_evidence_sha256": sha(nasa_a43r2_aggregate), "claim_boundary": "34 ordinary-ageing cells and 38 MAT paths were read under a new protocol; raw-operation/discharge-observation/official-cycle coordinates were kept separate, with no official cycle number available; single crossings=4, persistence-confirmed=3, recovery-after-crossing=1; physical cycle 100/p100 was not claimed; support/comparable/model-ready/holdout increments all 0"},
            {"claim_id": "A43R2R1_D_LFPDATA_NASA_COORDINATE_QC", "protocol_generation": "A43R2R1_post_result_coordinate_qc_audit", "evidence_status": "verified_coordinate_qc_not_science", "machine_evidence": str(nasa_a43r2r1_aggregate).replace("\\", "/"), "machine_evidence_sha256": sha(nasa_a43r2r1_aggregate), "claim_boundary": "Per-cell coordinate QC and raw-operation→discharge-index mappings were exported without capacity/endpoint rows; 34 total → 8 risk-entry = 4 any first-crossing (3 persistence-confirmed, one later recovered; 1 persistence-unconfirmed with no next valid observation) + 4 right-censored; reference_incomplete=4, landmark_unavailable=20, already_failed_before_diagnostic_index=2; physical cycle 100/p100 was not claimed; support/comparable/model-ready/holdout increments all 0"},
            {"claim_id": "A43R2R2R1_D_LFPDATA_NASA_PERSISTENCE_STATUS_ERRATUM", "protocol_generation": "A43R2R2R1_post_result_persistence_status_erratum", "evidence_status": "verified_mechanical_correction_not_science", "machine_evidence": str(nasa_a43r2r2r1_aggregate).replace("\\", "/"), "machine_evidence_sha256": sha(nasa_a43r2r2r1_aggregate), "claim_boundary": "Corrected the first-crossing cross-tab without changing parent flow: 3 persistence-confirmed (all next valid observation at/below threshold; B0033 later recovered), 1 persistence-unconfirmed because no next valid observation was available (B0054), 30 no first crossing; support/comparable/model-ready/holdout increments remain 0"},
            {"claim_id": "A43R2R2_D_LFPDATA_NASA_PERSISTENCE_ENGINEERING_SUPERSEDED", "protocol_generation": "A43R2R2_post_result_engineering_intermediate", "evidence_status": "historical_engineering_complete_superseded_by_A43R2R2R1", "machine_evidence": str(nasa_a43r2r2_engineering_aggregate).replace("\\", "/"), "machine_evidence_sha256": sha(nasa_a43r2r2_engineering_aggregate), "metadata_evidence": str(nasa_a43r2r2r1_metadata_erratum).replace("\\", "/"), "metadata_evidence_sha256": sha(nasa_a43r2r2r1_metadata_erratum), "claim_boundary": "Engineering intermediate retained for traceability; its erroneous flow-conservation wording is not current and must not be parsed as the current cross-tab; superseded by A43R2R2R1"},
            {"claim_id": "A44R1_SOURCE_COMPARABILITY_AUDIT", "protocol_generation": "A44R1_post_result_source_comparability_audit", "evidence_status": "verified_source_comparability_audit_not_model_evidence", "machine_evidence": str(a44r1_aggregate).replace("\\", "/"), "machine_evidence_sha256": sha(a44r1_aggregate), "claim_boundary": "Three current-generation support artifacts remain source-specific: MATR 134/83/51, ISU 189/174/15, and Michigan 40/40/0 (at-risk/events/right-censored). Measurement and coordinate classes are not interchangeable; planned inspection schedules are not established, CAR/noninformative inspection is not proven, and common-schedule sensitivity is false for all three. Comparable/model-ready/holdout increments remain 0; training remains No-Go."},
            {"claim_id": "A44R2_CURRENT_COMPARABLE_SEMANTICS", "protocol_generation": "A44R2_forward_current_state_semantics_erratum", "evidence_status": "current_semantic_correction_not_science", "machine_evidence": str(a44r1_current_report).replace("\\", "/"), "machine_evidence_sha256": sha(a44r1_current_report), "claim_boundary": "Historical analysis-eligible comparable candidates remain 3 for provenance, but current analysis-eligible comparable families are 0 after A44R1 blocked measurement/coordinate interchangeability and inspection-process comparability; model-ready and holdout remain 0."},
            {"claim_id": "A44_SOURCE_COMPARABILITY_AUDIT_ENGINEERING_INTERMEDIATE_SUPERSEDED", "protocol_generation": "A44_post_result_source_comparability_audit_intermediate", "evidence_status": "historical_engineering_intermediate_superseded_by_A44R1", "machine_evidence": str(a44a1_aggregate).replace("\\", "/"), "machine_evidence_sha256": sha(a44a1_aggregate), "claim_boundary": "A44 initial output retained for traceability; its null Michigan measurement/coordinate/censor fields are not current and must not be parsed as the current comparison; superseded by A44R1."},
            {"claim_id": "A35R1_CURRENT_GATE", "protocol_generation": "A35R1", "evidence_status": "current_status", "machine_evidence": str(source_pointer).replace("\\", "/"), "machine_evidence_sha256": sha(source_pointer), "claim_boundary": "support qualification is not measurement comparability, model readiness, LODO, or performance"},
            {"claim_id": "ISU_A1_EXECUTION_FAILURE", "protocol_generation": "A35R1", "evidence_status": "immutable_execution_failure", "machine_evidence": "research/early_cycle_shift/q1_v2_outputs/isu35r1a1/FAILED.json", "machine_evidence_sha256": sha(OUT / "isu35r1a1/FAILED.json"), "access_boundary_evidence": str(source_pointer).replace("\\", "/"), "access_boundary_evidence_sha256": sha(source_pointer), "claim_boundary": "A1 execution failure: manifest/container metadata was read and hashed; raw archive member payloads and individual numeric outcomes were not opened; never interpret as zero events or scientific failure"},
            {"claim_id": "MATR_A1_REFERENCE_INCONSISTENCY", "protocol_generation": "A35R1", "evidence_status": "immutable_superseded_endpoint_inconsistency", "machine_evidence": "research/early_cycle_shift/q1_v2_outputs/matr35r1a1/aggregate_recertification.json", "claim_boundary": "A1 code/metadata reference rule disagreed; excluded from current science claims"},
            {"claim_id": "V1_H1_H2", "protocol_generation": "V1_legacy_operational_first_recorded_complete_case", "evidence_status": "historical_exploratory_superseded", "machine_evidence": "research/early_cycle_shift/authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/formal_development_v0/analysis_v3/h1_report.json; research/early_cycle_shift/authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/formal_development_v0/analysis_v3/h2_development_report.json", "claim_boundary": "two-source complete-case audit only; never V2 model result or current Q1 evidence"},
        ],
        "forbidden_current_shortcuts": [
            "formal_development_v0_without_historical_or_superseded_or_complete_case_qualifier",
            "support_gate_as_model_performance",
            "any_source_as_model_ready_without_schedule_and_construct_gate",
            "Tongji_as_external_blinded_untouched_validation",
        ],
        "scientific_evidence_increased_by_map": False,
    }
    REPRO.mkdir(parents=True, exist_ok=True)
    (REPRO / JSON_NAME).write_bytes(dump(current_map))
    md = f"""# CURRENT_EVIDENCE_MAP｜A35R1 三来源支持、可比性审计、Farasis 诊断与 D:/LFPData A41/A42R1/A43R2/R1/R2 证据\n\n状态时间：`{now}`\n\n这是当前唯一主张治理地图；它取代旧的 MATR-only map。支持合格来源按 `source_family_id` 去重后为 **4 个唯一家族**（MATR、ISU、Michigan、SDU）；A35R1 本代已完成支持计算的是 **3 个唯一家族**（MATR、ISU、Michigan），重认证次数不增加 family count。历史可比候选为 3 个，但 **当前 analysis-eligible comparable 来源为 0 个**；校正后 model-ready 来源为 0 个，区间内部留出为 0 个。\n\nA44R1 来源级可比性审计仍未建立可合并的主模型条件：MATR 为 134/83/51、ISU 为 189/174/15、Michigan 为 40/40/0（at-risk/events/right-censored）。三者 measurement/coordinate classes 不可直接互换；planned inspection schedule 未建立，CAR/非信息性巡检未证明，共同日程敏感性均未执行。因此历史候选不进入当前 pooled/LODO 主分析；A44R1 的当前可比增量为 0，训练仍为 No-Go。A44 初版保留为工程中间产物并由 A44R1 取代。\n\nFarasis A37R2/A38/A39 均为 source-specific 结构、语义或坐标诊断；A40 进一步作 metadata-only construct decision，排除当前 physical-cycle/p100 主路线，EFC/time 仅保留为未激活的独立路线。A41/A42R1 确认 D:/LFPData 的 NASA 随机步行与普通老化目录属于同一 `NASA_AMES_18650` prior-exposed development family，并把两种 campaign 的身份交叉表固定、保持分开。A43R2/A43R2R1 保留 observation-sequence 诊断边界：34 total → 8 risk-entry，4 any first-crossing（3 persistence-confirmed，其中 B0033 后续恢复；1 persistence-unconfirmed，B0054 无下一条有效观察）+ 4 right-censored；其余 26 个为 reference_incomplete=4、landmark_unavailable=20、already_failed_before_diagnostic_index=2；没有官方 cycle number，因此不声称 physical cycle 100/p100，未导出个体容量/端点行，科学增量仍为 0。A43R2R2 旧工程中间产物保留但已明确由 A43R2R2R1 取代，当前解析入口只使用 R2R1。\n\nV1 H1/H2、旧图表、MATR A1 参考规则不一致和 ISU A1 执行失败均保留为 historical/superseded/immutable evidence，不得填充当前 V2 摘要、主结果或 Q1 判断。ISU A1 的访问边界由 FAILED 终态和 current source-gate access artifact 共同绑定：manifest/container metadata 已读取并哈希；原始压缩成员 payload 未打开；个体数值/结局未访问。Tongji 仍是 process-sealed internal holdout with aggregate qualification exposure，不称外部或盲法验证。\n\n下一步：在 A44R1 已确认的测量/巡检可比性缺口上，先冻结可审计的 source-specific observation model 与模型锁；当前模型训练仍为 No-Go。\n"""
    (REPRO / MD_NAME).write_text(md, encoding="utf-8")
    pointer = {"schema_version": "lifetwin.current_evidence_map_pointer.v1", "current_map_json": f"research/early_cycle_shift/reproducibility/{JSON_NAME}", "current_map_markdown": f"research/early_cycle_shift/reproducibility/{MD_NAME}", "json_sha256": sha(REPRO / JSON_NAME), "markdown_sha256": sha(REPRO / MD_NAME), "scientific_evidence_increased_by_pointer_update": False}
    (REPRO / "CURRENT_EVIDENCE_MAP_POINTER.json").write_bytes(dump(pointer))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
