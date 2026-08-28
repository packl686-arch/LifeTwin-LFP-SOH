"""Freeze and validate the sparse-RPT ISU A6 interval-recertification rule."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a6 import validate_protocol_a6


PROTOCOL_DIR = Path("research/early_cycle_shift/q1_protocol_v2")
RULE_JSON = PROTOCOL_DIR / "ISU_INTERVAL_RECERTIFICATION_RULE_A6_20260824.json"
RULE_MARKDOWN = PROTOCOL_DIR / "ISU_INTERVAL_RECERTIFICATION_RULE_A6_20260824.md"
RECEIPT_JSON = PROTOCOL_DIR / "ISU_INTERVAL_RECERTIFICATION_RULE_A6_RECEIPT.json"
INPUT_FILES = (
    "research/early_cycle_shift/ISU_ILCC_RAW_ARCHIVE_SNAPSHOT_V0.json",
    "research/early_cycle_shift/ISU_ILCC_RAW_ARCHIVE_INVENTORY_V1.json",
    "research/early_cycle_shift/ISU_ILCC_STREAMING_ACCESS_RULE_V0.json",
    "research/early_cycle_shift/ISU_ILCC_QUALIFICATION_RULE_V0.json",
)
IMPLEMENTATION_FILES = (
    "src/lifetwin/data/isu_ilcc_streaming_reader.py",
    "src/lifetwin/data/isu_ilcc_qualification.py",
    "src/lifetwin/data/isu_ilcc_qualification_run.py",
    "src/lifetwin/data/isu_interval_recertification_a6.py",
    "tests/test_isu_interval_recertification_a6.py",
    "scripts/recertify_isu_interval_a6.py",
)


class ISUIntervalA6RuleError(ValueError):
    """Raised when the frozen ISU A6 interval rule drifts."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def build_isu_interval_a6_rule(root: Path) -> dict[str, Any]:
    workspace = root.resolve()
    a6 = validate_protocol_a6(workspace)
    return {
        "rule_id": "ISU_INTERVAL_RECERTIFICATION_RULE_A6_20260824",
        "run_id": "ISU_INTERVAL_RECERTIFICATION_A6_A1",
        "effective_protocol_chain_sha256": a6["effective_protocol_chain_sha256"],
        "source_family_id": "UCONN_ISU_ILCC_AGING",
        "role": "development_only",
        "timing": {
            "legacy_first_recorded_counts_seen": True,
            "V1_model_results_seen": True,
            "post_result_mechanical_recertification": True,
            "A6_model_prediction_seen": False,
        },
        "cohort": {
            "all_251_paired_members_required": True,
            "all_conditions_count_as_one_source_family": True,
            "identity_set_must_match_frozen_inventory": True,
        },
        "measurement_and_coordinate": {
            "measurement_class": "raw_sparse_RPT_C5_discharge_capacity_Ah",
            "coordinate_class": "RPT_timestamp_mapped_to_documented_raw_cycling_position",
            "fixed_reference_capacity_Ah": 0.25,
            "landmark_coordinate": 100,
            "exact_RPT_at_landmark_required": False,
            "risk_anchor": "latest_valid_RPT_mapped_at_or_before_p100",
            "post_landmark_RPT_followup_required_for_scoreable_risk_set": True,
            "nonpositive_mapped_cycle_interval_is_unscoreable": True,
            "interpolation_extrapolation_imputation_or_monotonic_repair": False,
        },
        "endpoint_variants": [
            ["primary_80", 0.80, False],
            ["persistence_80", 0.80, True],
            ["threshold_79", 0.79, False],
            ["threshold_81", 0.81, False],
        ],
        "scientific_gate": {
            "minimum_p100_at_risk_cells": 25,
            "minimum_p100_interval_events": 25,
            "unscoreable_primary_mapping_count_required": 0,
            "both_count_thresholds_required": True,
            "threshold_reduction_allowed": False,
        },
        "streaming": {
            "raw_chunk_size_bytes": 8 * 1024 * 1024,
            "maximum_selected_projection_bytes_per_member": 64 * 1024 * 1024,
            "QV_or_numeric_time_series_materialized": False,
            "capacity_fade_or_Q_interpolated_opened": False,
        },
        "input_sha256": {relative: _sha256(workspace / relative) for relative in INPUT_FILES},
        "implementation_sha256": {
            relative: _sha256(workspace / relative) for relative in IMPLEMENTATION_FILES
        },
        "same_run_id_retry_allowed": False,
        "training_authorized": False,
    }


def validate_isu_interval_a6_payload(payload: Mapping[str, Any]) -> None:
    if payload.get("role") != "development_only":
        raise ISUIntervalA6RuleError("ISU must remain development-only")
    if payload.get("timing", {}).get("post_result_mechanical_recertification") is not True:
        raise ISUIntervalA6RuleError("ISU post-result timing is hidden")
    cohort = payload.get("cohort", {})
    if cohort.get("all_251_paired_members_required") is not True:
        raise ISUIntervalA6RuleError("ISU 251-cell cohort drifted")
    measurement = payload.get("measurement_and_coordinate", {})
    if measurement.get("exact_RPT_at_landmark_required") is not False:
        raise ISUIntervalA6RuleError("ISU sparse RPT cannot require exact p100")
    if measurement.get("risk_anchor") != "latest_valid_RPT_mapped_at_or_before_p100":
        raise ISUIntervalA6RuleError("ISU p100 anchor drifted")
    if measurement.get("post_landmark_RPT_followup_required_for_scoreable_risk_set") is not True:
        raise ISUIntervalA6RuleError("ISU post-landmark support rule drifted")
    if measurement.get("interpolation_extrapolation_imputation_or_monotonic_repair") is not False:
        raise ISUIntervalA6RuleError("ISU repair cannot be enabled")
    gate = payload.get("scientific_gate", {})
    if gate.get("minimum_p100_at_risk_cells") != 25:
        raise ISUIntervalA6RuleError("ISU at-risk gate drifted")
    if gate.get("minimum_p100_interval_events") != 25:
        raise ISUIntervalA6RuleError("ISU event gate drifted")
    if gate.get("unscoreable_primary_mapping_count_required") != 0:
        raise ISUIntervalA6RuleError("ISU mapping gate drifted")
    if payload.get("training_authorized") is not False:
        raise ISUIntervalA6RuleError("ISU recertification cannot authorize training")


def validate_isu_interval_a6_rule(root: Path) -> dict[str, Any]:
    workspace = root.resolve()
    a6 = validate_protocol_a6(workspace)
    payload = json.loads((workspace / RULE_JSON).read_text(encoding="utf-8"))
    validate_isu_interval_a6_payload(payload)
    if payload.get("effective_protocol_chain_sha256") != a6[
        "effective_protocol_chain_sha256"
    ]:
        raise ISUIntervalA6RuleError("effective A6 protocol hash drifted")
    for group in ("input_sha256", "implementation_sha256"):
        for relative, expected in payload[group].items():
            if _sha256(workspace / relative) != expected:
                raise ISUIntervalA6RuleError(f"file hash drift: {relative}")
    files = {
        RULE_JSON.as_posix(): _sha256(workspace / RULE_JSON),
        RULE_MARKDOWN.as_posix(): _sha256(workspace / RULE_MARKDOWN),
        **payload["input_sha256"],
        **payload["implementation_sha256"],
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "decision": "ISU_A6_sparse_RPT_interval_recertification_may_run_development_only",
        "rule_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": a6["effective_protocol_chain_sha256"],
        "files": files,
        "training_authorized": False,
    }


def write_isu_interval_a6_rule(root: Path) -> dict[str, Any]:
    workspace = root.resolve()
    payload = build_isu_interval_a6_rule(workspace)
    (workspace / RULE_JSON).write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (workspace / RULE_MARKDOWN).write_text(
        "\n".join(
            [
                "# ISU-ILCC A6 稀疏 RPT 区间重认证规则",
                "",
                "ISU 的 C/5 容量来自稀疏 RPT，而不是每个循环的同类容量检查。p100",
                "风险锚点固定为映射到 p100 及以前的最后一次合格 RPT；不要求恰好在",
                "p100 有 RPT。事件区间由最后一次阈值上方 RPT 与第一次阈值下方 RPT",
                "构成。没有 p100 后 RPT 随访或映射区间非正的记录不进入可评分主集。",
                "",
                "不插值、不外推、不补值、不单调修复，不打开 capacity_fade 或",
                "Q_interpolated。V1 结果已见，因此这是 post-result mechanical development",
                "recertification，不是前瞻确认、模型性能或训练授权。",
                "",
            ]
        ),
        encoding="utf-8",
    )
    receipt = validate_isu_interval_a6_rule(workspace)
    (workspace / RECEIPT_JSON).write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return receipt

