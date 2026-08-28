"""Canonical A6 source-gate status after the SDU identity-corrected run."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from lifetwin.experiments.q1_source_gate_status_a5 import (
    A5SourceGateStatusError,
    build_a5_source_gate_status,
)


STATUS_JSON = "CURRENT_SOURCE_GATE_STATUS_V2_1_A6_20260824.json"
STATUS_MD = "CURRENT_SOURCE_GATE_STATUS_V2_1_A6_20260824.md"
POINTER = "SOURCE_GATE_CURRENT_POINTER.json"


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


def build_a6_source_gate_status(project_root: str | Path) -> dict[str, Any]:
    root = Path(project_root).resolve()
    status = build_a5_source_gate_status(root)
    output = root / "research" / "early_cycle_shift" / "q1_v2_outputs"
    failed_path = output / "sdu_interval_qualification_v2_1_a6_a2" / "failed_attempt.json"
    _require(failed_path.is_file(), "SDU A6 failed-attempt evidence missing")
    failed = _json(failed_path)
    _require(failed["run_id"] == "SDU_INTERVAL_QUALIFICATION_V2_1_A6_A2", "SDU A6 run drift")
    _require(failed["execution_status"] == "failed", "SDU A6 execution drift")
    _require(
        failed["scientific_gate_status"] == "not_evaluable_due_execution_failure",
        "SDU A6 scientific status drift",
    )
    for row in status["source_rows"]:
        if row["source_family_id"] == "SDU_MULTI_STAGE_NMC":
            row["interval_execution_status"] = "failed_A6_global_Test_Time_nondecreasing_contract"
            row["interval_scientific_gate_status"] = "not_evaluable_due_execution_failure"
            row["interval_primary_counts"] = None
            row["counts_toward_A5_interval_gate"] = False
            row["A5_interval_gate_contribution"] = 0
            row["evidence_artifact"] = failed_path.relative_to(root).as_posix()
            row["identity_status"] = (
                "outcome_free_crosswalk_86_unique_then_A6_stopped_at_ordinal_21_before_aggregate"
            )
            break
    else:
        raise A5SourceGateStatusError("SDU row missing from A6 gate")
    status["schema_version"] = "lifetwin.current_source_gate_status.v2.1.a6"
    status["effective_protocol_sha256"] = (
        "df9c04a3187307b1f93936c8238685defae340b16921283aca68f9818a5a8d15"
    )
    status["SDU_A6_interpretation"] = {
        "classification": "post_failure_forward_identity_correction",
        "execution_status": "failed",
        "failure_stage": "ordinal_21_global_Test_Time_nondecreasing_contract",
        "scientific_gate_status": "not_evaluable_due_execution_failure",
        "support_counts_available": False,
        "development_family_count_increment": 0,
        "same_run_retry_allowed": False,
        "historical_A1_preserved": True,
    }
    status["decision"] = (
        "A6_source_recertification_may_continue_SDU_A6_closed_no_retry_training_and_scoring_no_go"
    )
    _require(
        status["counts"]["interval_recertified_development_families"] == 1,
        "A6 development count drift",
    )
    _require(
        status["counts"]["interval_recertified_process_sealed_internal_holdout_families"]
        == 0,
        "A6 holdout count drift",
    )
    return status


def render_a6_source_gate_markdown(status: dict[str, Any]) -> str:
    counts = status["counts"]
    lines = [
        "# LifeTwin 当前来源门（V2.1/A6）",
        "",
        "> 这是唯一当前来源门；A5 与 V2.0 状态仅为 historical / superseded。",
        "",
        f"- interval development：{counts['interval_recertified_development_families']} / "
        f"{counts['required_development_families']}。",
        f"- process-sealed internal holdout："
        f"{counts['interval_recertified_process_sealed_internal_holdout_families']} / "
        f"{counts['required_process_sealed_internal_holdout_families']}。",
        "- 训练、预测承诺和评分：`No-Go`。",
        "- SDU A6：身份已前向修正，但在第 21 个成员的全局 Test_Time 单调合同处执行失败；没有支持计数，来源增量 0，同一运行不重试。",
        "- XJTU A5：55/55 均为早期参考观测不足的 measurement-contract incompatibility；来源增量 0。",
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
            "Completed computation、测试或哈希不构成模型有效性。V1 仍是历史 two-source complete-case 负证据；A6 尚无模型性能或留出确认。",
            "",
        ]
    )
    return "\n".join(lines)


def validate_a6_source_gate_files(project_root: str | Path) -> dict[str, Any]:
    root = Path(project_root).resolve()
    output = root / "research" / "early_cycle_shift" / "q1_v2_outputs"
    status_path = output / STATUS_JSON
    markdown_path = output / STATUS_MD
    pointer_path = output / POINTER
    for path in (status_path, markdown_path, pointer_path):
        _require(path.is_file(), f"A6 current gate file missing: {path.name}")
    status = _json(status_path)
    rebuilt = build_a6_source_gate_status(root)
    for key in (
        "effective_protocol_sha256",
        "counts",
        "source_gate_passed",
        "formal_training_authorized",
        "SDU_A6_interpretation",
        "xjtu_A5_interpretation",
        "tongji_boundary",
        "decision",
    ):
        _require(status[key] == rebuilt[key], f"A6 gate drift: {key}")
    pointer = _json(pointer_path)
    is_current = (
        pointer["current_status_json"] == STATUS_JSON
        and pointer["current_status_markdown"] == STATUS_MD
    )
    if is_current:
        _require(
            pointer["sha256"][STATUS_JSON] == _sha256(status_path),
            "A6 JSON hash drift",
        )
        _require(
            pointer["sha256"][STATUS_MD] == _sha256(markdown_path),
            "A6 MD hash drift",
        )
        evidence_role = "current"
    else:
        supersedes = set(pointer.get("supersedes", []))
        _require(
            {STATUS_JSON, STATUS_MD}.issubset(supersedes),
            "A6 files are neither current nor explicitly superseded",
        )
        evidence_role = "historical_superseded"
    authoritative = (
        root / "research" / "early_cycle_shift" / "CURRENT_STATUS.md"
    ).read_text(encoding="utf-8")
    _require(
        pointer["current_status_json"] in authoritative,
        "CURRENT_STATUS does not name the pointer-selected current gate",
    )
    _require(
        "CURRENT_SOURCE_GATE_STATUS_V2_1_A5_20260824.json" not in authoritative,
        "CURRENT_STATUS still points to A5 gate",
    )
    return {
        "computation_status": "completed",
        "scientific_gate_status": "closed",
        "counts": status["counts"],
        "bundle_sha256": hashlib.sha256(
            f"{_sha256(status_path)}\0{_sha256(markdown_path)}".encode()
        ).hexdigest(),
        "evidence_role": evidence_role,
        "training_authorized": False,
    }
