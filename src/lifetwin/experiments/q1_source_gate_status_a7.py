"""Canonical A7 source gate after corrected ISU landmark-risk recertification."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from lifetwin.experiments.q1_source_gate_status_a5 import A5SourceGateStatusError
from lifetwin.experiments.q1_source_gate_status_a6_r1 import (
    build_a6_r1_source_gate_status,
)


STATUS_JSON = "CURRENT_SOURCE_GATE_STATUS_V2_1_A7_20260824.json"
STATUS_MD = "CURRENT_SOURCE_GATE_STATUS_V2_1_A7_20260824.md"
POINTER = "SOURCE_GATE_CURRENT_POINTER.json"
ISU_A7_AGGREGATE_SHA256 = (
    "c9ee5a0179a55a845fafdd884894cad2e61251a708127bb5b171135d188a82f3"
)
A7_EFFECTIVE_SHA256 = (
    "dbe91ed6dcc683d387860abd90bf0c8b1b251f83828cf3ec303f3c8468276472"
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


def build_a7_source_gate_status(project_root: str | Path) -> dict[str, Any]:
    root = Path(project_root).resolve()
    status = build_a6_r1_source_gate_status(root)
    aggregate_path = (
        root
        / "research"
        / "early_cycle_shift"
        / "q1_v2_outputs"
        / "isu_interval_recertification_a7_a1"
        / "aggregate_recertification.json"
    )
    _require(
        _sha256(aggregate_path) == ISU_A7_AGGREGATE_SHA256,
        "ISU A7 aggregate hash drifted",
    )
    aggregate = _json(aggregate_path)
    _require(
        aggregate["scientific_gate_status"]
        == "passed_support_gate_post_result_forward_correction",
        "ISU A7 support status drifted",
    )
    primary = aggregate["variants"]["primary_80"]
    _require(
        primary["retained_crossing_landmark_interval_count"] == 0,
        "ISU A7 retained crossing-landmark intervals",
    )
    for row in status["source_rows"]:
        if row["source_family_id"] == "UCONN_ISU_ILCC_AGING":
            row.update(
                {
                    "frozen_role": "development",
                    "interval_execution_status": "completed_A7_forward_correction",
                    "interval_scientific_gate_status": (
                        "passed_support_gate_post_result_development_only"
                    ),
                    "interval_primary_counts": {
                        "p100_at_risk": primary["p100_at_risk_count"],
                        "p100_interval_events": primary[
                            "p100_interval_event_count"
                        ],
                        "p100_right_censored": primary["p100_right_censor_count"],
                        "retained_crossing_landmark_intervals": 0,
                    },
                    "counts_toward_A5_interval_gate": True,
                    "A5_interval_gate_contribution": 1,
                    "evidence_artifact": aggregate_path.relative_to(root).as_posix(),
                    "post_result_forward_correction": True,
                    "confirmatory_evidence": False,
                }
            )
            break
    status["counts"]["interval_recertified_development_families"] = 3
    status["schema_version"] = "lifetwin.current_source_gate_status.v2.1.a7"
    status["effective_protocol_sha256"] = A7_EFFECTIVE_SHA256
    status["estimand"] = "observation_defined_capacity_threshold_crossing_interval"
    status["ISU_A7_interpretation"] = {
        "computation_status": "completed",
        "scientific_support_status": "passed_25_25_post_result_forward_correction",
        "countability": "counted_one_seen_development_family",
        "primary_at_risk": 242,
        "primary_interval_events": 202,
        "primary_right_censored": 40,
        "retained_crossing_landmark_intervals": 0,
        "confirmatory_evidence": False,
        "model_performance_evidence": False,
    }
    status["decision"] = (
        "A7_source_recertification_may_continue_3_development_0_holdout_"
        "training_prediction_and_scoring_no_go"
    )
    _require(
        status["counts"]["interval_recertified_development_families"] == 3,
        "A7 development count drifted",
    )
    _require(
        status["counts"][
            "interval_recertified_process_sealed_internal_holdout_families"
        ]
        == 0,
        "A7 holdout count drifted",
    )
    return status


def render_a7_source_gate_markdown(status: dict[str, Any]) -> str:
    counts = status["counts"]
    lines = [
        "# LifeTwin 当前来源门（V2.1/A7）",
        "",
        "> 这是唯一当前来源门；A6 R1 及更早状态均为 historical / superseded。",
        "",
        f"- interval development：{counts['interval_recertified_development_families']} / 4。",
        f"- process-sealed internal holdout：{counts['interval_recertified_process_sealed_internal_holdout_families']} / 2。",
        "- 训练、预测承诺和评分：`No-Go`。",
        "- estimand：按冻结来源观测规则定义的容量阈值穿越区间；不等同潜在真实物理 L80。",
        "- ISU A7：242 at risk / 202 events / 40 right-censored，保留跨 p100 区间为 0；只计作已见 development family。",
        "- MATR：支持数量充分但 endpoint-sensitive；Michigan/MATR/ISU 合计 3 个开发来源。",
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
            "来源数量门通过不等于模型有效性。当前仍缺第 4 个开发来源、2 个过程封存内部留出及 A7 模型结果。",
            "",
        ]
    )
    return "\n".join(lines)


def validate_a7_source_gate_files(project_root: str | Path) -> dict[str, Any]:
    root = Path(project_root).resolve()
    output = root / "research" / "early_cycle_shift" / "q1_v2_outputs"
    status_path = output / STATUS_JSON
    markdown_path = output / STATUS_MD
    pointer_path = output / POINTER
    for path in (status_path, markdown_path, pointer_path):
        _require(path.is_file(), f"A7 source-gate file missing: {path.name}")
    status = _json(status_path)
    rebuilt = build_a7_source_gate_status(root)
    for key in (
        "effective_protocol_sha256",
        "estimand",
        "counts",
        "formal_training_authorized",
        "ISU_A7_interpretation",
        "decision",
    ):
        _require(status[key] == rebuilt[key], f"A7 source gate drift: {key}")
    pointer = _json(pointer_path)
    is_current = (
        pointer["current_status_json"] == STATUS_JSON
        and pointer["current_status_markdown"] == STATUS_MD
    )
    if is_current:
        _require(
            pointer["sha256"][STATUS_JSON] == _sha256(status_path),
            "A7 JSON hash drift",
        )
        _require(
            pointer["sha256"][STATUS_MD] == _sha256(markdown_path),
            "A7 MD hash drift",
        )
        evidence_role = "current"
    else:
        supersedes = set(pointer.get("supersedes", []))
        _require(
            {STATUS_JSON, STATUS_MD}.issubset(supersedes),
            "A7 files are neither current nor explicitly superseded",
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
