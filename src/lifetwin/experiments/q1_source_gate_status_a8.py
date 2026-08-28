"""Canonical A8 source gate after SDU coordinate-corrected qualification."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from lifetwin.experiments.q1_source_gate_status_a5 import A5SourceGateStatusError
from lifetwin.experiments.q1_source_gate_status_a7 import build_a7_source_gate_status


STATUS_JSON = "CURRENT_SOURCE_GATE_STATUS_V2_1_A8_20260824.json"
STATUS_MD = "CURRENT_SOURCE_GATE_STATUS_V2_1_A8_20260824.md"
POINTER = "SOURCE_GATE_CURRENT_POINTER.json"
SDU_A8_AGGREGATE_SHA256 = (
    "ad159c9da32d05eb1256294004f47d12d55870fbb49f072b3253deda54fc562a"
)
A8_EFFECTIVE_SHA256 = (
    "7efd3a15695ab18d817fc5f33e1b7c10965076a82ed6f472bf0f8fa06394498e"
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


def build_a8_source_gate_status(project_root: str | Path) -> dict[str, Any]:
    root = Path(project_root).resolve()
    status = build_a7_source_gate_status(root)
    aggregate_path = (
        root
        / "research"
        / "early_cycle_shift"
        / "q1_v2_outputs"
        / "sdu_interval_qualification_v2_1_a8_a3"
        / "aggregate_qualification.json"
    )
    _require(
        _sha256(aggregate_path) == SDU_A8_AGGREGATE_SHA256,
        "SDU A8 aggregate hash drifted",
    )
    aggregate = _json(aggregate_path)
    _require(
        aggregate["scientific_gate_status"] == "passed_support_gate",
        "SDU A8 support status drifted",
    )
    primary = aggregate["variants"]["primary_80"]
    _require(primary["p100_at_risk_count"] == 66, "SDU A8 at-risk count drifted")
    _require(primary["p100_interval_event_count"] == 66, "SDU A8 event count drifted")
    _require(
        aggregate["retained_crossing_landmark_interval_count"] == 0,
        "SDU A8 retained crossing-landmark interval",
    )
    _require(
        aggregate["members_with_test_time_resets"] == 29
        and aggregate["total_test_time_reset_boundaries"] == 59,
        "SDU A8 reset reconciliation drifted",
    )
    for row in status["source_rows"]:
        if row["source_family_id"] == "SDU_MULTI_STAGE_NMC":
            row.update(
                {
                    "frozen_role": "development",
                    "identity_status": "A5_crosswalk_86_unique_A8_fullfile_constant",
                    "interval_execution_status": "completed_A8_forward_coordinate_correction",
                    "interval_scientific_gate_status": (
                        "passed_support_gate_post_failure_development_only_endpoint_sensitive"
                    ),
                    "interval_primary_counts": {
                        "p100_at_risk": 66,
                        "p100_interval_events": 66,
                        "p100_right_censored": 0,
                        "first_crossing_recovery": 43,
                        "retained_crossing_landmark_intervals": 0,
                    },
                    "counts_toward_A5_interval_gate": True,
                    "A5_interval_gate_contribution": 1,
                    "evidence_artifact": aggregate_path.relative_to(root).as_posix(),
                    "post_failure_forward_coordinate_correction": True,
                    "confirmatory_evidence": False,
                }
            )
            break
    status["counts"]["interval_recertified_development_families"] = 4
    status["schema_version"] = "lifetwin.current_source_gate_status.v2.1.a8"
    status["effective_protocol_sha256"] = A8_EFFECTIVE_SHA256
    status["estimand"] = "observation_defined_capacity_threshold_crossing_interval"
    status["SDU_A8_interpretation"] = {
        "computation_status": "completed",
        "scientific_support_status": "passed_25_25_development_only",
        "countability": "counted_one_seen_development_family",
        "primary_at_risk": 66,
        "primary_interval_events": 66,
        "primary_right_censored": 0,
        "primary_first_crossing_recovery": 43,
        "recovery_fraction": 43 / 66,
        "members_with_test_time_resets": 29,
        "total_test_time_reset_boundaries": 59,
        "protocol_count": 16,
        "protocols_count_as_source_families": 1,
        "interpretation": "support_adequate_but_observation_endpoint_highly_unstable",
        "confirmatory_evidence": False,
        "model_performance_evidence": False,
    }
    status["formal_training_authorized"] = False
    status["formal_holdout_prediction_commitment_authorized"] = False
    status["formal_holdout_scoring_authorized"] = False
    status["decision"] = (
        "A8_development_count_gate_met_4_development_0_holdout_"
        "two_internal_holdouts_still_missing_training_prediction_and_scoring_no_go"
    )
    _require(
        status["counts"]["interval_recertified_development_families"] == 4,
        "A8 development count drifted",
    )
    _require(
        status["counts"][
            "interval_recertified_process_sealed_internal_holdout_families"
        ]
        == 0,
        "A8 holdout count drifted",
    )
    return status


def render_a8_source_gate_markdown(status: dict[str, Any]) -> str:
    counts = status["counts"]
    lines = [
        "# LifeTwin 当前来源门（V2.1/A8）",
        "",
        "> 这是唯一当前来源门；A7 及更早快照均为 historical / superseded。",
        "",
        f"- interval development：{counts['interval_recertified_development_families']} / 4。",
        f"- process-sealed internal holdout：{counts['interval_recertified_process_sealed_internal_holdout_families']} / 2。",
        "- 训练、预测承诺和评分：`No-Go`；开发来源数量达门不替代两个过程封存内部留出。",
        "- estimand：按冻结来源观测规则定义的容量阈值穿越区间；不等同潜在真实物理 L80。",
        "- SDU A8：66 at risk / 66 events / 0 right-censored；43/66 首次下穿后恢复。支持数量充分，但观测端点高度不稳定。",
        "- SDU 的 16 个 protocol 始终只算一个 family；A1/A6 失败保持不变。",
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
            "数量门、执行完成、测试和哈希均不构成模型有效性。当前仍缺 2 个过程封存内部留出，且没有 A8 模型性能或留出确认。",
            "",
        ]
    )
    return "\n".join(lines)


def validate_a8_source_gate_files(project_root: str | Path) -> dict[str, Any]:
    root = Path(project_root).resolve()
    output = root / "research" / "early_cycle_shift" / "q1_v2_outputs"
    status_path = output / STATUS_JSON
    markdown_path = output / STATUS_MD
    pointer_path = output / POINTER
    for path in (status_path, markdown_path, pointer_path):
        _require(path.is_file(), f"A8 source-gate file missing: {path.name}")
    status = _json(status_path)
    rebuilt = build_a8_source_gate_status(root)
    for key in (
        "effective_protocol_sha256",
        "estimand",
        "counts",
        "formal_training_authorized",
        "SDU_A8_interpretation",
        "decision",
    ):
        _require(status[key] == rebuilt[key], f"A8 source gate drift: {key}")
    pointer = _json(pointer_path)
    is_current = (
        pointer["current_status_json"] == STATUS_JSON
        and pointer["current_status_markdown"] == STATUS_MD
    )
    if is_current:
        _require(
            pointer["sha256"][STATUS_JSON] == _sha256(status_path),
            "A8 JSON hash drift",
        )
        _require(
            pointer["sha256"][STATUS_MD] == _sha256(markdown_path),
            "A8 MD hash drift",
        )
        evidence_role = "current"
    else:
        supersedes = set(pointer.get("supersedes", []))
        _require(
            {STATUS_JSON, STATUS_MD}.issubset(supersedes),
            "A8 files are neither current nor explicitly superseded",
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
        "scientific_gate_status": "open_holdout_requirements_unmet",
        "counts": status["counts"],
        "evidence_role": evidence_role,
        "training_authorized": False,
    }
