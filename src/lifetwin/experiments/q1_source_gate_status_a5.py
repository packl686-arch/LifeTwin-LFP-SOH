"""Canonical A5 interval-source gate builder and validator."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any


STATUS_JSON = "CURRENT_SOURCE_GATE_STATUS_V2_1_A5_20260824.json"
STATUS_MD = "CURRENT_SOURCE_GATE_STATUS_V2_1_A5_20260824.md"
POINTER = "SOURCE_GATE_CURRENT_POINTER.json"
CUTOFF = "SOURCE_SEARCH_CUTOFF_V2_1_A4_20260823.csv"


class A5SourceGateStatusError(ValueError):
    """Raised when the active interval-source gate drifts or is over-promoted."""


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


def _legacy_counts(research: Path, family: str) -> dict[str, int] | None:
    csv_by_family = {
        "MATR_A123_FASTCHARGE": "MATR_QUALIFICATION_SUMMARY_V0.csv",
        "UCONN_ISU_ILCC_AGING": "ISU_ILCC_QUALIFICATION_SUMMARY_V0.csv",
        "TONGJI_COMMERCIAL_18650": "TONGJI_QUALIFICATION_SUMMARY_V0.csv",
    }
    if family in csv_by_family:
        with (research / csv_by_family[family]).open(encoding="utf-8", newline="") as stream:
            rows = [row for row in csv.DictReader(stream) if int(row["prefix_p"]) == 100]
        _require(len(rows) == 1, f"legacy p100 row drift: {family}")
        return {
            "p100_at_risk": int(rows[0]["at_risk_at_landmark_count"]),
            "p100_events": int(rows[0]["observed_l80_after_landmark_count"]),
        }
    output = research / "q1_v2_outputs"
    aggregate_by_family = {
        "NASA_AMES_18650": output
        / "nasa_ames_aging_qualification_v2_a1"
        / "aggregate_qualification.json",
        "MICHIGAN_BATTERY_LAB_NMC": output
        / "michigan_formation_qualification_v2_a1"
        / "aggregate_qualification.json",
    }
    if family not in aggregate_by_family:
        return None
    aggregate = _json(aggregate_by_family[family])
    return {
        "p100_at_risk": int(aggregate["counts"]["p100_at_risk_cells"]),
        "p100_events": int(aggregate["counts"]["p100_observed_events"]),
    }


def _base_state(row: dict[str, str]) -> tuple[str, str]:
    family = row["source_family_id"]
    mapping = {
        "MATR_A123_FASTCHARGE": ("pending_interval_recertification", "pending"),
        "UCONN_ISU_ILCC_AGING": ("pending_interval_recertification", "pending"),
        "NASA_AMES_18650": ("legacy_diagnostic_complete", "not_countable_under_A5"),
        "STANFORD_FORMATION_NMC": (
            "representation_gate_failed_pre_numeric",
            "not_evaluable",
        ),
        "SDU_MULTI_STAGE_NMC": (
            "execution_failed_identity_contract_A1_preserved",
            "not_evaluable_due_execution_failure",
        ),
        "RWTH_NMC": ("pending_acquisition", "pending"),
        "FARASIS_COMMERCIAL_NMC": ("rpt_only_schema_audited", "pending"),
        "CALCE_LIFETIME": ("pending_acquisition", "pending"),
        "TONGJI_COMMERCIAL_18650": (
            "legacy_aggregate_exposure_interval_recertification_pending",
            "pending",
        ),
        "HUST_LFP_DISCHARGE_PROTOCOLS": ("auxiliary_only", "not_countable_under_A5"),
        "SNL_COMMERCIAL_18650": ("auxiliary_only", "not_countable_under_A5"),
        "OXFORD_KOKAM_POUCH": ("small_cohort_diagnostic", "not_countable_under_A5"),
        "CALCE_A123_SOC": ("task_incompatible", "excluded"),
    }
    return mapping.get(family, ("pending", "pending"))


def build_a5_source_gate_status(project_root: str | Path) -> dict[str, Any]:
    root = Path(project_root).resolve()
    research = root / "research" / "early_cycle_shift"
    protocol = research / "q1_protocol_v2"
    output = research / "q1_v2_outputs"
    with (protocol / CUTOFF).open(encoding="utf-8", newline="") as stream:
        cutoff_rows = list(csv.DictReader(stream))
    _require(len(cutoff_rows) == 15, "A4 source-cutoff row count drift")

    michigan_path = output / "michigan_interval_recertification_a5_a1" / "aggregate_recertification.json"
    xjtu_a4_path = output / "xjtu_interval_qualification_v2_1_a4_a1" / "aggregate_qualification.json"
    xjtu_a5_path = output / "xjtu_interval_qualification_v2_1_a5_a2" / "aggregate_qualification.json"
    sdu_path = output / "sdu_primary_interval_qualification_v2_1_a4_a1" / "CLOSURE.json"
    for path in (michigan_path, xjtu_a4_path, xjtu_a5_path, sdu_path):
        _require(path.is_file(), f"active A5 evidence missing: {path}")
    michigan = _json(michigan_path)
    xjtu_a4 = _json(xjtu_a4_path)
    xjtu_a5 = _json(xjtu_a5_path)
    sdu = _json(sdu_path)

    rows: list[dict[str, object]] = []
    for cutoff in cutoff_rows:
        family = cutoff["source_family_id"]
        execution, scientific = _base_state(cutoff)
        interval_counts: dict[str, int] | None = None
        contribution = 0
        role = cutoff["frozen_role"]
        evidence_artifact: str | None = None
        if family == "MICHIGAN_BATTERY_LAB_NMC":
            execution = str(michigan["execution_status"])
            scientific = str(michigan["scientific_gate_status"])
            primary = michigan["variants"]["primary_80"]
            interval_counts = {
                "p100_at_risk": int(primary["p100_at_risk_count"]),
                "p100_interval_events": int(primary["p100_interval_event_count"]),
            }
            contribution = int(scientific == "passed_support_gate")
            evidence_artifact = michigan_path.relative_to(root).as_posix()
        elif family == "XJTU_NMC":
            execution = str(xjtu_a5["execution_status"])
            scientific = str(xjtu_a5["scientific_gate_status"])
            primary = xjtu_a5["primary_55"]["primary_80"]
            interval_counts = {
                "p100_at_risk": int(primary["p100_at_risk_count"]),
                "p100_interval_events": int(primary["p100_interval_event_count"]),
            }
            contribution = int(scientific == "passed_support_gate")
            evidence_artifact = xjtu_a5_path.relative_to(root).as_posix()
        elif family == "SDU_MULTI_STAGE_NMC":
            _require(
                sdu["scientific_gate_status"]
                == "not_evaluable_due_execution_failure",
                "SDU closure drift",
            )
            evidence_artifact = sdu_path.relative_to(root).as_posix()
        rows.append(
            {
                "source_family_id": family,
                "frozen_role": role,
                "legacy_registry_status": cutoff["registry_status_at_a4"],
                "legacy_first_recorded_counts": _legacy_counts(research, family),
                "interval_execution_status": execution,
                "interval_scientific_gate_status": scientific,
                "interval_primary_counts": interval_counts,
                "counts_toward_A5_interval_gate": bool(contribution),
                "A5_interval_gate_contribution": contribution,
                "evidence_artifact": evidence_artifact,
            }
        )

    development = sum(
        int(row["A5_interval_gate_contribution"])
        for row in rows
        if row["frozen_role"] in {"development", "development_seen", "development_candidate"}
    )
    holdout = sum(
        int(row["A5_interval_gate_contribution"])
        for row in rows
        if "holdout" in str(row["frozen_role"])
    )
    _require(int(xjtu_a4["p100_at_risk_count"]) == 0, "XJTU A4 at-risk drift")
    xjtu_a5_at_risk = int(xjtu_a5["primary_55"]["primary_80"]["p100_at_risk_count"])
    _require(xjtu_a5_at_risk <= 1, "XJTU A5 exceeds the pre-known support upper bound")
    _require(xjtu_a5["scientific_gate_status"] == "failed_support_gate", "XJTU false promotion")
    _require(development == 1 and holdout == 0, "unexpected active A5 source counts")
    return {
        "schema_version": "lifetwin.current_source_gate_status.v2.1.a5",
        "effective_protocol_sha256": "32292c94d4a78e62cb08ec2acfa8ae456f46b170cd948b2673f6193532d89f6c",
        "estimand": "physical_L80_crossing_interval_censored_A5",
        "legacy_V1_evidence_role": (
            "historical_two_source_complete_case_operational_first_recorded_development_audit"
        ),
        "source_rows": rows,
        "counts": {
            "interval_recertified_development_families": development,
            "interval_recertified_process_sealed_internal_holdout_families": holdout,
            "required_development_families": 4,
            "required_process_sealed_internal_holdout_families": 2,
        },
        "source_gate_passed": development >= 4 and holdout >= 2,
        "formal_training_authorized": False,
        "holdout_prediction_commitment_authorized": False,
        "holdout_scoring_authorized": False,
        "xjtu_A5_interpretation": {
            "A4_54_cell_at_risk_count_seen_before_A5_run_launch": 0,
            "restored_cell_count": 1,
            "pre_known_A5_at_risk_upper_bound": 1,
            "scientific_gate_status": xjtu_a5["scientific_gate_status"],
            "holdout_family_count_increment": 0,
            "same_run_retry_allowed": False,
            "role": "ITT_custody_and_endpoint_sensitivity_completion_with_pre_known_nonpassing_support_bound",
        },
        "tongji_boundary": {
            "canonical_role": (
                "process-sealed internal holdout with aggregate qualification exposure; "
                "individual labels inaccessible to modeling path"
            ),
            "model_input_opened": False,
            "individual_truth_opened": False,
            "scored": False,
        },
        "decision": "source_recertification_may_continue_training_and_scoring_no_go",
    }


def render_a5_source_gate_markdown(status: dict[str, Any]) -> str:
    counts = status["counts"]
    lines = [
        "# LifeTwin 当前来源门（V2.1/A5）",
        "",
        "> 这是唯一当前来源门；V2.0 文件仅保留为 historical / superseded。",
        "",
        f"- 当前区间重认证：development {counts['interval_recertified_development_families']} / "
        f"{counts['required_development_families']}；process-sealed internal holdout "
        f"{counts['interval_recertified_process_sealed_internal_holdout_families']} / "
        f"{counts['required_process_sealed_internal_holdout_families']}。",
        "- 训练、预测承诺和评分：`No-Go`。",
        "- Michigan：40/40 支持门通过，但只是看过旧结果后的机械开发重认证。",
        "- XJTU：A5 是 ITT/保管/端点敏感性闭环；A4 关闭后已知支持上界不超过 1，科学门失败且来源计数增量为 0。",
        "- Tongji：带聚合资格暴露的同项目过程封存内部留出；模型路径不可访问逐电芯标签。",
        "",
        "## 逐来源当前状态",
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
            "V1 数字只能作为 two-source、complete-case、legacy operational endpoint 的历史开发负证据；不能当作 A5 区间主线性能。",
            "",
        ]
    )
    return "\n".join(lines)


def validate_a5_source_gate_files(project_root: str | Path) -> dict[str, Any]:
    root = Path(project_root).resolve()
    output = root / "research" / "early_cycle_shift" / "q1_v2_outputs"
    status_path = output / STATUS_JSON
    markdown_path = output / STATUS_MD
    pointer_path = output / POINTER
    for path in (status_path, markdown_path, pointer_path):
        _require(path.is_file(), f"current A5 source-gate file missing: {path.name}")
    status = _json(status_path)
    rebuilt = build_a5_source_gate_status(root)
    for key in (
        "effective_protocol_sha256",
        "counts",
        "source_gate_passed",
        "formal_training_authorized",
        "xjtu_A5_interpretation",
        "tongji_boundary",
        "decision",
    ):
        _require(status[key] == rebuilt[key], f"current A5 status drift: {key}")
    pointer = _json(pointer_path)
    is_current = (
        pointer["current_status_json"] == STATUS_JSON
        and pointer["current_status_markdown"] == STATUS_MD
    )
    if is_current:
        _require(
            pointer["sha256"][STATUS_JSON] == _sha256(status_path),
            "current JSON hash drift",
        )
        _require(
            pointer["sha256"][STATUS_MD] == _sha256(markdown_path),
            "current MD hash drift",
        )
        evidence_role = "current"
    else:
        supersedes = set(pointer.get("supersedes", []))
        _require(
            {STATUS_JSON, STATUS_MD}.issubset(supersedes),
            "A5 files are neither current nor explicitly superseded",
        )
        evidence_role = "historical_superseded"
    authoritative = (
        root / "research" / "early_cycle_shift" / "CURRENT_STATUS.md"
    ).read_text(encoding="utf-8")
    current_status_json = pointer["current_status_json"]
    _require(
        current_status_json in authoritative,
        "CURRENT_STATUS does not name the pointer-selected current gate",
    )
    _require(
        "CURRENT_SOURCE_GATE_STATUS_V2_0_20260823.json" not in authoritative,
        "CURRENT_STATUS still points to legacy V2.0 gate",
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
