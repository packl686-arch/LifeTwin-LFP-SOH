"""Freeze and validate the MATR mechanical interval-recertification rule."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a6 import validate_protocol_a6


PROTOCOL_DIR = Path("research/early_cycle_shift/q1_protocol_v2")
RULE_JSON = PROTOCOL_DIR / "MATR_INTERVAL_RECERTIFICATION_RULE_A6_20260824.json"
RULE_MARKDOWN = PROTOCOL_DIR / "MATR_INTERVAL_RECERTIFICATION_RULE_A6_20260824.md"
RECEIPT_JSON = PROTOCOL_DIR / "MATR_INTERVAL_RECERTIFICATION_RULE_A6_RECEIPT.json"
IMPLEMENTATION_FILES = (
    "src/lifetwin/data/interval_endpoint_variants_a5.py",
    "src/lifetwin/data/matr_interval_recertification_a6.py",
    "tests/test_matr_interval_recertification_a6.py",
    "scripts/recertify_matr_interval_a6.py",
)
INPUT_FILES = (
    "research/early_cycle_shift/MATR_FASTCHARGE_SNAPSHOT_MANIFEST_V0.json",
    "research/early_cycle_shift/MATR_CAMPAIGN_ASSIGNMENT_V0.csv",
    "research/early_cycle_shift/MATR_QUALIFICATION_RULE_V0.json",
)


class MATRIntervalA6RuleError(ValueError):
    """Raised when the frozen MATR A6 recertification rule drifts."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def build_matr_interval_a6_rule(root: Path) -> dict[str, Any]:
    workspace = root.resolve()
    a6 = validate_protocol_a6(workspace)
    return {
        "rule_id": "MATR_INTERVAL_RECERTIFICATION_RULE_A6_20260824",
        "run_id": "MATR_INTERVAL_RECERTIFICATION_A6_A1",
        "effective_protocol_chain_sha256": a6["effective_protocol_chain_sha256"],
        "source_family_id": "MATR_A123_FASTCHARGE",
        "role": "development_only",
        "timing": {
            "legacy_first_recorded_counts_seen": True,
            "V1_model_results_seen": True,
            "post_result_mechanical_recertification": True,
            "A6_model_prediction_seen": False,
        },
        "cohort": {
            "all_135_locally_frozen_physical_cells_required": True,
            "paper_124_cell_subset_used_as_filter": False,
            "all_segments_required": True,
            "subgroups_count_as_one_source_family": True,
        },
        "measurement_and_coordinate": {
            "measurement_class": "BEEP_summary_per_recorded_cycle_discharge_capacity_Ah",
            "coordinate_class": "one_based_chronological_concatenated_BEEP_summary_position",
            "fixed_reference_capacity_Ah": 1.1,
            "landmark_coordinate": 100,
            "interpolation_extrapolation_or_monotonic_repair": False,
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
            "both_required": True,
            "threshold_reduction_allowed": False,
        },
        "input_sha256": {relative: _sha256(workspace / relative) for relative in INPUT_FILES},
        "implementation_sha256": {
            relative: _sha256(workspace / relative) for relative in IMPLEMENTATION_FILES
        },
        "same_run_id_retry_allowed": False,
        "training_authorized": False,
    }


def validate_matr_interval_a6_payload(payload: Mapping[str, Any]) -> None:
    if payload.get("role") != "development_only":
        raise MATRIntervalA6RuleError("MATR must remain development-only")
    timing = payload.get("timing", {})
    if timing.get("post_result_mechanical_recertification") is not True:
        raise MATRIntervalA6RuleError("MATR result timing is hidden")
    cohort = payload.get("cohort", {})
    if cohort.get("all_135_locally_frozen_physical_cells_required") is not True:
        raise MATRIntervalA6RuleError("MATR 135-cell cohort drifted")
    if cohort.get("paper_124_cell_subset_used_as_filter") is not False:
        raise MATRIntervalA6RuleError("MATR paper subset cannot filter this run")
    measurement = payload.get("measurement_and_coordinate", {})
    if measurement.get("fixed_reference_capacity_Ah") != 1.1:
        raise MATRIntervalA6RuleError("MATR nominal reference drifted")
    if measurement.get("landmark_coordinate") != 100:
        raise MATRIntervalA6RuleError("MATR landmark drifted")
    if measurement.get("interpolation_extrapolation_or_monotonic_repair") is not False:
        raise MATRIntervalA6RuleError("MATR repair cannot be enabled")
    gate = payload.get("scientific_gate", {})
    if gate.get("minimum_p100_at_risk_cells") != 25:
        raise MATRIntervalA6RuleError("MATR at-risk gate drifted")
    if gate.get("minimum_p100_interval_events") != 25:
        raise MATRIntervalA6RuleError("MATR event gate drifted")
    if payload.get("training_authorized") is not False:
        raise MATRIntervalA6RuleError("MATR recertification cannot authorize training")


def validate_matr_interval_a6_rule(root: Path) -> dict[str, Any]:
    workspace = root.resolve()
    a6 = validate_protocol_a6(workspace)
    payload = json.loads((workspace / RULE_JSON).read_text(encoding="utf-8"))
    validate_matr_interval_a6_payload(payload)
    if payload.get("effective_protocol_chain_sha256") != a6[
        "effective_protocol_chain_sha256"
    ]:
        raise MATRIntervalA6RuleError("effective A6 protocol hash drifted")
    for group in ("input_sha256", "implementation_sha256"):
        for relative, expected in payload[group].items():
            if _sha256(workspace / relative) != expected:
                raise MATRIntervalA6RuleError(f"file hash drift: {relative}")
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
        "decision": "MATR_A6_interval_recertification_may_run_development_only",
        "rule_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": a6["effective_protocol_chain_sha256"],
        "files": files,
        "training_authorized": False,
    }


def write_matr_interval_a6_rule(root: Path) -> dict[str, Any]:
    workspace = root.resolve()
    payload = build_matr_interval_a6_rule(workspace)
    (workspace / RULE_JSON).write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (workspace / RULE_MARKDOWN).write_text(
        "\n".join(
            [
                "# MATR A6 区间删失机械重认证规则",
                "",
                "本次使用全部 135 个本地冻结物理电芯和所有 BEEP summary 段，以固定",
                "1.1 Ah 额定容量、p100 地标和四个 A5/A6 端点变体进行开发集重认证。",
                "不插值、不外推、不单调修复，也不以论文 124-cell 子集做结果后过滤。",
                "",
                "V1 结果与旧 first-recorded 计数已经看过，因此这是 post-result mechanical",
                "development recertification，不是新模型结果、前瞻确认或训练授权。",
                "",
            ]
        ),
        encoding="utf-8",
    )
    receipt = validate_matr_interval_a6_rule(workspace)
    (workspace / RECEIPT_JSON).write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return receipt

