"""Canonical source gate after MATR completion and diagnostic ISU A6 closeout."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from lifetwin.experiments.q1_source_gate_status_a5 import A5SourceGateStatusError
from lifetwin.experiments.q1_source_gate_status_a6 import build_a6_source_gate_status


STATUS_JSON = "CURRENT_SOURCE_GATE_STATUS_V2_1_A6_R1_20260824.json"
STATUS_MD = "CURRENT_SOURCE_GATE_STATUS_V2_1_A6_R1_20260824.md"
POINTER = "SOURCE_GATE_CURRENT_POINTER.json"
MATR_AGGREGATE_SHA256 = (
    "195078e0e47aa3bdfadd882850e91e5c8e119a0902727bbee41d740295f8c5b1"
)
ISU_AGGREGATE_SHA256 = (
    "bd7c12d9a4a21628217931833f111d0cfe594abef499dfb8d9d274ec83cbb185"
)
ISU_POSTCLOSE_SHA256 = (
    "dc3e0eaf7d84be302528c47a047d635093c99b248883b7f408e94b574d874995"
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise A5SourceGateStatusError(message)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    _require(isinstance(value, dict), f"expected JSON object: {path}")
    return value


def build_a6_r1_source_gate_status(project_root: str | Path) -> dict[str, Any]:
    root = Path(project_root).resolve()
    output = root / "research" / "early_cycle_shift" / "q1_v2_outputs"
    status = build_a6_source_gate_status(root)
    matr_path = output / "matr_interval_recertification_a6_a1" / "aggregate_recertification.json"
    isu_path = output / "isu_interval_recertification_a6_a1" / "aggregate_recertification.json"
    isu_audit_path = output / "isu_interval_recertification_a6_a1" / "postclose_landmark_risk_audit.json"
    _require(_sha256(matr_path) == MATR_AGGREGATE_SHA256, "MATR A6 aggregate hash drifted")
    _require(_sha256(isu_path) == ISU_AGGREGATE_SHA256, "ISU A6 aggregate hash drifted")
    _require(_sha256(isu_audit_path) == ISU_POSTCLOSE_SHA256, "ISU audit hash drifted")
    matr = _json(matr_path)
    isu = _json(isu_path)
    isu_audit = _json(isu_audit_path)
    _require(matr["scientific_gate_status"] == "passed_support_gate", "MATR gate drifted")
    _require(matr["physical_cell_count"] == 135, "MATR cohort drifted")
    _require(isu["computation_status"] == "completed", "ISU completion drifted")
    _require(
        isu_audit["scientific_gate_status"] == "diagnostic_not_countable",
        "ISU countability drifted",
    )
    for row in status["source_rows"]:
        family = row["source_family_id"]
        if family == "MATR_A123_FASTCHARGE":
            primary = matr["variants"]["primary_80"]
            row.update(
                {
                    "frozen_role": "development",
                    "interval_execution_status": "completed",
                    "interval_scientific_gate_status": "passed_support_gate_endpoint_sensitive",
                    "interval_primary_counts": {
                        "p100_at_risk": primary["p100_at_risk_count"],
                        "p100_interval_events": primary["p100_interval_event_count"],
                        "p100_right_censored": primary["p100_right_censor_count"],
                    },
                    "counts_toward_A5_interval_gate": True,
                    "A5_interval_gate_contribution": 1,
                    "evidence_artifact": matr_path.relative_to(root).as_posix(),
                    "endpoint_sensitivity": {
                        "persistence80_events": matr["variants"]["persistence_80"][
                            "p100_interval_event_count"
                        ],
                        "threshold79_events": matr["variants"]["threshold_79"][
                            "p100_interval_event_count"
                        ],
                        "threshold81_events": matr["variants"]["threshold_81"][
                            "p100_interval_event_count"
                        ],
                    },
                }
            )
        elif family == "UCONN_ISU_ILCC_AGING":
            raw_primary = isu["variants"]["primary_80"]
            diagnostic = isu_audit["variants"]["primary_80"]
            row.update(
                {
                    "interval_execution_status": "completed_A6_diagnostic",
                    "interval_scientific_gate_status": (
                        "not_countable_pending_forward_landmark_risk_correction"
                    ),
                    "interval_primary_counts": None,
                    "counts_toward_A5_interval_gate": False,
                    "A5_interval_gate_contribution": 0,
                    "evidence_artifact": isu_audit_path.relative_to(root).as_posix(),
                    "A6_diagnostic_counts": {
                        "raw_at_risk": raw_primary["p100_at_risk_count"],
                        "raw_interval_events": raw_primary["p100_interval_event_count"],
                        "crossing_landmark_ambiguous": diagnostic[
                            "crossing_landmark_ambiguous_count"
                        ],
                        "confirmed_at_risk_diagnostic": diagnostic[
                            "risk_set_confirmed_count"
                        ],
                        "confirmed_events_diagnostic": diagnostic[
                            "confirmed_interval_event_count"
                        ],
                    },
                }
            )
    status["counts"]["interval_recertified_development_families"] = 2
    status["schema_version"] = "lifetwin.current_source_gate_status.v2.1.a6.r1"
    status["MATR_A6_interpretation"] = {
        "computation_status": "completed",
        "scientific_support_status": "passed_25_25",
        "countability": "counted_one_development_family",
        "endpoint_sensitivity": "high_43_83_127_events_across_frozen_variants",
        "model_performance_evidence": False,
    }
    status["ISU_A6_interpretation"] = {
        "computation_status": "completed",
        "script_support_status": "passed_support_gate",
        "scientific_countability": "withheld_pending_forward_risk_set_correction",
        "primary_crossing_landmark_ambiguous_count": 1,
        "diagnostic_confirmed_at_risk": 242,
        "diagnostic_confirmed_events": 202,
        "development_family_count_increment": 0,
        "training_authorized": False,
    }
    status["decision"] = (
        "A6_R1_source_recertification_may_continue_2_development_0_holdout_"
        "ISU_diagnostic_not_counted_training_and_scoring_no_go"
    )
    _require(
        status["counts"]["interval_recertified_development_families"] == 2,
        "A6 R1 development count drifted",
    )
    _require(
        status["counts"][
            "interval_recertified_process_sealed_internal_holdout_families"
        ]
        == 0,
        "A6 R1 holdout count drifted",
    )
    return status


def render_a6_r1_source_gate_markdown(status: dict[str, Any]) -> str:
    counts = status["counts"]
    lines = [
        "# LifeTwin 当前来源门（V2.1/A6 R1）",
        "",
        "> 这是唯一当前来源门；A6、A5 与 V2.0 快照均为 historical / superseded。",
        "",
        f"- interval development：{counts['interval_recertified_development_families']} / 4。",
        f"- process-sealed internal holdout：{counts['interval_recertified_process_sealed_internal_holdout_families']} / 2。",
        "- 训练、预测承诺和评分：`No-Go`。",
        "- MATR：计算完成且过 25/25，计 1 个 development family；端点事件数 43/83/127，明确 endpoint-sensitive。",
        "- ISU A6：计算完成，但 primary 有 1 个跨 p100 歧义区间；全部 A6 计数仅作诊断，来源增量 0，等待前向修正。",
        "- SDU A6：执行失败且不重试；关闭后结构审计只解释 Test_Time 重置，不产生支持计数。",
        "",
        "| source family | role | interval execution | scientific gate | contributes |",
        "|---|---|---|---|---:|",
    ]
    for row in status["source_rows"]:
        lines.append(
            f"| {row['source_family_id']} | {row['frozen_role']} | "
            f"{row['interval_execution_status']} | {row['interval_scientific_gate_status']} | "
            f"{row['A5_interval_gate_contribution']} |"
        )
    lines.extend(
        [
            "",
            "Completed computation、支持数量门、测试或哈希均不构成模型有效性。当前仍无 A6 模型性能或留出确认。",
            "",
        ]
    )
    return "\n".join(lines)


def validate_a6_r1_source_gate_files(project_root: str | Path) -> dict[str, Any]:
    root = Path(project_root).resolve()
    output = root / "research" / "early_cycle_shift" / "q1_v2_outputs"
    status_path = output / STATUS_JSON
    markdown_path = output / STATUS_MD
    pointer_path = output / POINTER
    for path in (status_path, markdown_path, pointer_path):
        _require(path.is_file(), f"A6 R1 source-gate file missing: {path.name}")
    status = _json(status_path)
    rebuilt = build_a6_r1_source_gate_status(root)
    for key in (
        "counts",
        "formal_training_authorized",
        "MATR_A6_interpretation",
        "ISU_A6_interpretation",
        "decision",
    ):
        _require(status[key] == rebuilt[key], f"A6 R1 gate drift: {key}")
    pointer = _json(pointer_path)
    is_current = (
        pointer["current_status_json"] == STATUS_JSON
        and pointer["current_status_markdown"] == STATUS_MD
    )
    if is_current:
        _require(
            pointer["sha256"][STATUS_JSON] == _sha256(status_path),
            "A6 R1 JSON hash drift",
        )
        _require(
            pointer["sha256"][STATUS_MD] == _sha256(markdown_path),
            "A6 R1 MD hash drift",
        )
        evidence_role = "current"
    else:
        supersedes = set(pointer.get("supersedes", []))
        _require(
            {STATUS_JSON, STATUS_MD}.issubset(supersedes),
            "A6 R1 files are neither current nor explicitly superseded",
        )
        evidence_role = "historical_superseded"
    authoritative = (root / "research" / "early_cycle_shift" / "CURRENT_STATUS.md").read_text(
        encoding="utf-8"
    )
    _require(
        pointer["current_status_json"] in authoritative,
        "CURRENT_STATUS does not name the pointer-selected current gate",
    )
    return {
        "computation_status": "completed",
        "scientific_gate_status": "open_requirements_unmet",
        "counts": status["counts"],
        "evidence_role": evidence_role,
        "training_authorized": False,
    }
