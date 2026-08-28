"""Cross-check the LifeTwin authoritative research-state pointers.

This module checks traceability only. A passing result is not scientific evidence.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping


RESEARCH = Path("research/early_cycle_shift")
OUTPUTS = RESEARCH / "q1_v2_outputs"
PROTOCOLS = RESEARCH / "q1_protocol_v2"
DELIVERABLE_POINTER = RESEARCH / "CURRENT_DELIVERABLES_POINTER.json"
FORMAL_REPORT_POINTER = RESEARCH / "CURRENT_FORMAL_REPORTS_POINTER.json"
A35R1_PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A35R1_20260825"


class CurrentStateConsistencyError(ValueError):
    """Raised when two authoritative current-state views disagree."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _workspace_path(root: Path, value: Any, label: str) -> Path:
    if not isinstance(value, str) or not value:
        raise CurrentStateConsistencyError(f"{label} path is missing")
    target = (root / value).resolve()
    try:
        target.relative_to(root)
    except ValueError as exc:
        raise CurrentStateConsistencyError(
            f"{label} path escapes the workspace: {value}"
        ) from exc
    if not target.is_file():
        raise CurrentStateConsistencyError(f"{label} file does not exist: {value}")
    return target


def _equal(actual: Any, expected: Any, label: str) -> None:
    if actual != expected:
        raise CurrentStateConsistencyError(
            f"current-state conflict for {label}: {actual!r} != {expected!r}"
        )


def _optional_run_id(value: Any) -> str | None:
    if value is None:
        return None
    if not isinstance(value, Mapping):
        raise CurrentStateConsistencyError("execution slot is neither mapping nor null")
    run_id = value.get("run_id")
    return run_id if isinstance(run_id, str) else None


def _compact_run_id(value: Any) -> str | None:
    """Read a run id from the compact string or legacy mapping form."""

    if value is None:
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, Mapping):
        run_id = value.get("run_id")
        return run_id if isinstance(run_id, str) else None
    raise CurrentStateConsistencyError("run-id slot is neither string, mapping nor null")


def _research_timeline_run_id(
    research: Mapping[str, Any],
    *,
    legacy_key: str,
    timeline_key: str,
) -> str | None:
    """Read a run id from either the legacy or compact current-state schema."""

    legacy = research.get(legacy_key)
    if isinstance(legacy, str):
        return legacy
    if isinstance(legacy, Mapping):
        run_id = legacy.get("run_id")
        return run_id if isinstance(run_id, str) else None
    timeline = research.get("execution_timeline", {})
    if not isinstance(timeline, Mapping):
        raise CurrentStateConsistencyError("research execution_timeline is invalid")
    value = timeline.get(timeline_key)
    if value is None:
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, Mapping):
        run_id = value.get("run_id")
        return run_id if isinstance(run_id, str) else None
    raise CurrentStateConsistencyError(
        f"research execution_timeline.{timeline_key} is invalid"
    )


def _research_gate_view(research: Mapping[str, Any]) -> Mapping[str, Any]:
    """Normalize source-gate fields without changing their evidence meaning."""

    legacy = research.get("scientific_source_gate")
    if isinstance(legacy, Mapping):
        return legacy
    if "corrected_endpoint_model_ready_development_families" in research:
        return {
            "historical_support_qualified_development_families": research.get(
                "support_qualified_development_families"
            ),
            "historical_measurement_comparable_provisional_development_families": (
                research.get(
                    "historical_interval_analysis_eligible_comparable_"
                    "development_families"
                )
            ),
            "corrected_endpoint_model_ready_development_families": research.get(
                "corrected_endpoint_model_ready_development_families"
            ),
            "interval_internal_holdout_families": research.get(
                "interval_internal_holdout_families"
            ),
            "training_gate_passed": research.get("training_authorized"),
        }
    counts = research.get("scientific_counts", {})
    authorization = research.get("authorization", {})
    if not isinstance(counts, Mapping) or not isinstance(authorization, Mapping):
        raise CurrentStateConsistencyError(
            "research scientific gate fields are invalid"
        )
    return {
        "historical_support_qualified_development_families": counts.get(
            "historical_A8_support_qualified_development_families"
        ),
        "historical_measurement_comparable_provisional_development_families": (
            counts.get("historical_A8_provisional_comparable_development_families")
        ),
        "corrected_endpoint_model_ready_development_families": counts.get(
            "corrected_endpoint_model_ready_development_families"
        ),
        "interval_internal_holdout_families": counts.get(
            "interval_internal_holdout_families"
        ),
        "training_gate_passed": authorization.get("training_authorized"),
    }


def _target_from_pointer(
    root: Path,
    pointer: Mapping[str, Any],
    base: Path,
    name_key: str,
) -> dict[str, Any]:
    name = pointer.get(name_key)
    if not isinstance(name, str) or not name:
        raise CurrentStateConsistencyError(f"pointer missing {name_key}")
    target = root / base / name
    expected = pointer.get("sha256", {}).get(name)
    _equal(_sha256(target), expected, f"{name_key} SHA-256")
    if target.suffix == ".json":
        return _load_json(target)
    return {"text": target.read_text(encoding="utf-8")}


def validate_cross_state(
    *,
    protocol: Mapping[str, Any],
    execution: Mapping[str, Any],
    research: Mapping[str, Any],
    endpoint: Mapping[str, Any],
    source: Mapping[str, Any],
    current_status_text: str,
) -> None:
    """Validate the semantic agreement of already-loaded current-state objects."""

    protocol_id = protocol.get("effective_protocol_id")
    if protocol_id == A35R1_PROTOCOL_ID:
        _validate_cross_state_a35r1(
            protocol=protocol,
            execution=execution,
            research=research,
            endpoint=endpoint,
            source=source,
            current_status_text=current_status_text,
        )
        return
    chain = protocol.get("effective_protocol_chain_sha256")
    _equal(
        execution.get("current_effective_protocol", {}).get("protocol_id"),
        protocol_id,
        "execution effective protocol id",
    )
    _equal(
        execution.get("current_effective_protocol", {}).get(
            "effective_protocol_chain_sha256"
        ),
        chain,
        "execution effective protocol chain",
    )
    _equal(
        research.get("effective_protocol", {}).get("protocol_id"),
        protocol_id,
        "research effective protocol id",
    )
    _equal(
        research.get("effective_protocol", {}).get("effective_protocol_chain_sha256"),
        chain,
        "research effective protocol chain",
    )
    _equal(endpoint.get("effective_protocol_id"), protocol_id, "endpoint protocol id")
    _equal(
        endpoint.get("effective_protocol_chain_sha256"),
        chain,
        "endpoint protocol chain",
    )

    latest_run = protocol.get("latest_completed_execution", {}).get("run_id")
    _equal(
        execution.get("latest_completed_execution", {}).get("run_id"),
        latest_run,
        "execution latest completed run",
    )
    _equal(
        _research_timeline_run_id(
            research,
            legacy_key="latest_completed_execution",
            timeline_key="latest_completed",
        ),
        latest_run,
        "research latest completed run",
    )
    _equal(
        _optional_run_id(protocol.get("in_flight_execution")),
        _research_timeline_run_id(
            research,
            legacy_key="in_flight_execution",
            timeline_key="in_flight",
        ),
        "in-flight run",
    )
    terminal_run = protocol.get("latest_terminal_attempt", {}).get("run_id")
    _equal(
        execution.get("latest_terminal_attempt", {}).get("run_id"),
        terminal_run,
        "execution latest terminal attempt",
    )
    _equal(
        _research_timeline_run_id(
            research,
            legacy_key="latest_terminal_attempt",
            timeline_key="latest_terminal",
        ),
        terminal_run,
        "research latest terminal attempt",
    )

    source_counts = source.get("counts", {})
    research_gate = _research_gate_view(research)
    _equal(
        research_gate.get("historical_support_qualified_development_families"),
        source_counts.get("interval_support_qualified_development_families"),
        "support-qualified family count",
    )
    _equal(
        research_gate.get(
            "historical_measurement_comparable_provisional_development_families"
        ),
        source_counts.get("interval_analysis_eligible_comparable_development_families"),
        "historical comparable family count",
    )
    _equal(
        research_gate.get("interval_internal_holdout_families"),
        source_counts.get(
            "interval_recertified_process_sealed_internal_holdout_families"
        ),
        "interval internal holdout count",
    )
    _equal(
        endpoint.get("corrected_endpoint_model_ready_family_count"),
        research_gate.get("corrected_endpoint_model_ready_development_families"),
        "corrected model-ready endpoint family count",
    )

    if protocol.get("training_authorized") is not False:
        raise CurrentStateConsistencyError("protocol training gate is not closed")
    if execution.get("scientific_status", {}).get("training_authorized") is not False:
        raise CurrentStateConsistencyError("execution training gate is not closed")
    if research_gate.get("training_gate_passed") is not False:
        raise CurrentStateConsistencyError("research training gate is not closed")
    if endpoint.get("training_authorized") is not False:
        raise CurrentStateConsistencyError("endpoint training gate is not closed")
    if source.get("formal_training_authorized") is not False:
        raise CurrentStateConsistencyError("source training gate is not closed")

    a34_terminal_current = (
        protocol_id == "LIFETWIN_Q1_V2_1_A34_20260824"
        and terminal_run
        == "STANFORD_POSITIONAL_PREFIX_SUFFIX_FIREWALL_INTERVAL_SUPPORT_V2_1_A34_A1"
        and protocol.get("in_flight_execution") is None
    )
    if a34_terminal_current:
        latest_fragment = (
            "q1_v2_latest_completed_execution = a34_a1_completed_atomic_terminal_verified_"
            if latest_run
            == "STANFORD_POSITIONAL_PREFIX_SUFFIX_FIREWALL_INTERVAL_SUPPORT_V2_1_A34_A1"
            else "q1_v2_latest_completed_execution = a30_a1_completed_diagnostic_"
        )
        required_status_fragments = (
            "当前有效协议为 **A34**",
            str(chain),
            "A30 最终诊断显示 181/181 均在全序列语义 QC 失败",
            "q1_v2_current_effective_protocol = a34_",
            latest_fragment,
            "q1_v2_latest_terminal_attempt = a34_a1_",
            "q1_v2_in_flight_execution = none_a34_atomic_terminal_verified",
        )
    else:
        required_status_fragments = (
            "当前有效协议为 **A34**",
            str(chain),
            "A30 最终诊断显示 181/181 均在全序列语义 QC 失败",
            "q1_v2_current_effective_protocol = a34_",
            "q1_v2_latest_completed_execution = a30_a1_completed_diagnostic_",
            "q1_v2_latest_terminal_attempt = a33_a1_interrupted_",
            "q1_v2_in_flight_execution = a34_a1_running_to_natural_atomic_close_",
        )
    for fragment in required_status_fragments:
        if fragment not in current_status_text:
            raise CurrentStateConsistencyError(
                f"CURRENT_STATUS missing canonical fragment: {fragment}"
            )
    forbidden_current_fragments = (
        "q1_v2_protocol = effective_v2_1_a28",
        "q1_v2_latest_completed_execution = a25_a1",
        "q1_v2_current_protocol_execution = a26_a1_running",
        "q1_v2_current_effective_protocol = a31_",
        "q1_v2_current_effective_protocol = a32_",
        "q1_v2_current_effective_protocol = a33_",
        "q1_v2_in_flight_execution = a30_a1_running",
        "q1_v2_in_flight_execution = a33_a1_running",
        "q1_v2_in_flight_execution = none_A34_ready_not_started",
    )
    if a34_terminal_current:
        forbidden_current_fragments += (
            "q1_v2_in_flight_execution = a34_a1_running",
            "running_since_20260824T205746",
        )
    for fragment in forbidden_current_fragments:
        if fragment in current_status_text:
            raise CurrentStateConsistencyError(
                f"CURRENT_STATUS retains stale current fragment: {fragment}"
            )


def _validate_cross_state_a35r1(
    *,
    protocol: Mapping[str, Any],
    execution: Mapping[str, Any],
    research: Mapping[str, Any],
    endpoint: Mapping[str, Any],
    source: Mapping[str, Any],
    current_status_text: str,
) -> None:
    """Validate the compact post-activation A35R1 current-state schema."""

    protocol_id = protocol.get("effective_protocol_id")
    chain = protocol.get("effective_protocol_chain_sha256")
    for current, label in (
        (execution, "execution"),
        (research, "research"),
        (endpoint, "endpoint"),
    ):
        _equal(current.get("effective_protocol_id"), protocol_id, f"{label} protocol")
        _equal(
            current.get("effective_protocol_chain_sha256"),
            chain,
            f"{label} protocol chain",
        )

    # A35R1 uses compact string run slots.  Keep the protocol pointer,
    # execution state and research timeline on the same terminal/completed
    # run; otherwise a stale pointer can silently coexist with a newer state.
    protocol_latest = _compact_run_id(protocol.get("latest_completed_execution"))
    execution_latest = _compact_run_id(execution.get("latest_completed_execution"))
    research_latest = _research_timeline_run_id(
        research,
        legacy_key="latest_completed_execution",
        timeline_key="latest_completed",
    )
    _equal(execution_latest, research_latest, "latest completed execution")
    if protocol_latest is not None:
        _equal(protocol_latest, execution_latest, "protocol latest completed execution")
    protocol_terminal = _compact_run_id(protocol.get("latest_terminal_attempt"))
    execution_terminal = _compact_run_id(execution.get("latest_terminal_attempt"))
    research_terminal = _research_timeline_run_id(
        research,
        legacy_key="latest_terminal_attempt",
        timeline_key="latest_terminal",
    )
    _equal(execution_terminal, research_terminal, "latest terminal attempt")
    if protocol_terminal is not None:
        _equal(protocol_terminal, execution_terminal, "protocol latest terminal attempt")

    execution_status = execution.get("execution_status")
    if execution_status == "ready_not_started":
        _equal(execution.get("in_flight_execution"), None, "execution in-flight slot")
        _equal(research.get("in_flight_execution"), None, "research in-flight slot")
        _equal(
            endpoint.get("endpoint_status"),
            "A35R1_effective_all_three_development_sources_pending",
            "endpoint preexecution status",
        )
        _equal(
            endpoint.get("source_status"),
            {
                "MATR_A123_FASTCHARGE": "pending_not_started",
                "MICHIGAN_BATTERY_LAB_NMC": "pending_not_started",
                "UCONN_ISU_ILCC_AGING": "pending_not_started",
            },
            "endpoint source status",
        )
        required_status_fragments = (
            "A35R1 已生效",
            "4 个支持来源、3 个历史可比来源、0 个校正后模型就绪来源、0 个区间内部留出来源",
            "下一固定来源：Michigan；随后 MATR、ISU",
            "模型训练、预测承诺、留出数值访问和评分仍为 No-Go",
            "JCR Q1 仍未达到",
        )
    elif execution_status == "michigan_completed_matr_pending":
        run_id = (
            "MICHIGAN_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1"
        )
        _equal(execution.get("in_flight_execution"), None, "execution in-flight slot")
        _equal(research.get("in_flight_execution"), None, "research in-flight slot")
        _equal(
            research.get("latest_completed_execution"),
            run_id,
            "research latest completed run",
        )
        _equal(
            research.get("next_fixed_source"),
            "MATR_A123_FASTCHARGE",
            "research next fixed source",
        )
        _equal(
            endpoint.get("endpoint_status"),
            "A35R1_michigan_completed_MATR_ISU_pending",
            "endpoint post-Michigan status",
        )
        source_status = endpoint.get("source_status")
        if not isinstance(source_status, Mapping):
            raise CurrentStateConsistencyError("endpoint source status is invalid")
        michigan = source_status.get("MICHIGAN_BATTERY_LAB_NMC")
        if not isinstance(michigan, Mapping):
            raise CurrentStateConsistencyError("Michigan endpoint status is invalid")
        for actual, expected, label in (
            (michigan.get("computation_status"), "completed", "Michigan computation"),
            (
                michigan.get("scientific_support_gate_status"),
                "passed_support_gate",
                "Michigan support gate",
            ),
            (michigan.get("primary_at_risk"), 40, "Michigan at-risk count"),
            (michigan.get("primary_interval_events"), 40, "Michigan event count"),
            (
                michigan.get("analysis_eligible_comparable_family_increment"),
                0,
                "Michigan comparable increment",
            ),
            (
                michigan.get("corrected_model_ready_family_increment"),
                0,
                "Michigan model-ready increment",
            ),
            (
                michigan.get("CAR_or_noninformative_inspection_established"),
                False,
                "Michigan CAR boundary",
            ),
            (
                michigan.get("common_schedule_sensitivity_executed"),
                False,
                "Michigan common-schedule sensitivity",
            ),
            (
                source_status.get("MATR_A123_FASTCHARGE"),
                "pending_not_started",
                "MATR endpoint status",
            ),
            (
                source_status.get("UCONN_ISU_ILCC_AGING"),
                "pending_not_started",
                "ISU endpoint status",
            ),
        ):
            _equal(actual, expected, label)
        source_evidence = source.get("Michigan_A35R1_terminal_evidence")
        if not isinstance(source_evidence, Mapping):
            raise CurrentStateConsistencyError("Michigan source evidence is invalid")
        for actual, expected, label in (
            (
                source_evidence.get("computation_status"),
                "completed",
                "source computation status",
            ),
            (
                source_evidence.get("scientific_support_gate_status"),
                "passed_support_gate",
                "source support status",
            ),
            (source_evidence.get("primary_at_risk"), 40, "source at-risk count"),
            (
                source_evidence.get("primary_interval_events"),
                40,
                "source event count",
            ),
            (
                source_evidence.get("analysis_eligible_comparable_family_increment"),
                0,
                "source comparable increment",
            ),
            (
                source_evidence.get("corrected_model_ready_family_increment"),
                0,
                "source model-ready increment",
            ),
            (
                source_evidence.get("CAR_or_noninformative_inspection_established"),
                False,
                "source CAR boundary",
            ),
            (
                source_evidence.get("common_schedule_sensitivity_executed"),
                False,
                "source common-schedule sensitivity",
            ),
        ):
            _equal(actual, expected, label)
        required_status_fragments = (
            "A35R1 仍是当前有效协议",
            "Michigan 计算已完成",
            "40 at-risk、40 interval events、0 right-censored",
            "可比来源增量为 0，校正后模型就绪来源增量为 0",
            "计划巡检来源和 CAR/非信息性巡检假设尚未建立",
            "共同日程敏感性尚未执行",
            "下一固定来源为 MATR",
            "模型训练、预测承诺、留出数值访问和留出评分仍为 No-Go",
            "JCR Q1 质量门仍未达到",
        )
    elif execution_status == "matr_completed_isu_pending":
        run_id = "MATR_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1"
        _equal(execution.get("in_flight_execution"), None, "execution in-flight slot")
        _equal(research.get("in_flight_execution"), None, "research in-flight slot")
        _equal(research.get("latest_completed_execution"), run_id, "research latest completed run")
        _equal(research.get("next_fixed_source"), "UCONN_ISU_ILCC_AGING", "research next fixed source")
        _equal(endpoint.get("endpoint_status"), "A35R1_matr_completed_ISU_pending", "endpoint post-MATR status")
        source_status = endpoint.get("source_status")
        if not isinstance(source_status, Mapping):
            raise CurrentStateConsistencyError("endpoint source status is invalid")
        matr = source_status.get("MATR_A123_FASTCHARGE")
        if not isinstance(matr, Mapping):
            raise CurrentStateConsistencyError("MATR endpoint status is invalid")
        for actual, expected, label in (
            (matr.get("computation_status"), "completed", "MATR computation"),
            (matr.get("scientific_support_gate_status"), "passed_support_gate", "MATR support gate"),
            (matr.get("primary_at_risk"), 134, "MATR at-risk count"),
            (matr.get("primary_interval_events"), 43, "MATR event count"),
            (matr.get("primary_right_censored"), 91, "MATR right-censor count"),
            (matr.get("analysis_eligible_comparable_family_increment"), 0, "MATR comparable increment"),
            (matr.get("corrected_model_ready_family_increment"), 0, "MATR model-ready increment"),
            (matr.get("common_schedule_sensitivity_executed"), False, "MATR common-schedule sensitivity"),
        ):
            _equal(actual, expected, label)
        _equal(source.get("counts", {}).get("support_qualified_development_families"), 5, "MATR support-qualified count")
        evidence = source.get("MATR_A35R1_terminal_evidence")
        if not isinstance(evidence, Mapping):
            raise CurrentStateConsistencyError("MATR source evidence is invalid")
        for actual, expected, label in (
            (evidence.get("scientific_support_gate_status"), "passed_support_gate", "MATR source support status"),
            (evidence.get("primary_at_risk"), 134, "MATR source at-risk count"),
            (evidence.get("primary_interval_events"), 43, "MATR source event count"),
            (evidence.get("primary_right_censored"), 91, "MATR source right-censor count"),
        ):
            _equal(actual, expected, label)
        required_status_fragments = (
            "MATR primary p100",
            "134 个进入风险集、43 个区间事件、91 个右删失",
            "当前支持合格来源为 5 个；历史可比来源为 3 个；校正后模型就绪来源仍为 0；区间内部留出为 0",
            "下一固定来源为 ISU",
            "训练、预测承诺、留出数值访问和评分仍为 No-Go",
            "JCR Q1 质量门仍未达到",
        )
    elif execution_status == "isu_running":
        inflight = execution.get("in_flight_execution")
        _equal(research.get("in_flight_execution"), inflight, "ISU in-flight research slot")
        if not isinstance(inflight, Mapping) or inflight.get("run_id") != "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1" or inflight.get("status") != "running":
            raise CurrentStateConsistencyError("ISU running slot is invalid")
        _equal(research.get("latest_completed_execution"), "MATR_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1", "ISU latest completed run")
        _equal(research.get("next_fixed_source"), "UCONN_ISU_ILCC_AGING", "ISU next fixed source")
        _equal(endpoint.get("endpoint_status"), "A35R1_matr_completed_ISU_running", "ISU running endpoint status")
        source_status = endpoint.get("source_status")
        if not isinstance(source_status, Mapping):
            raise CurrentStateConsistencyError("ISU running endpoint source status is invalid")
        isu = source_status.get("UCONN_ISU_ILCC_AGING")
        if not isinstance(isu, Mapping):
            raise CurrentStateConsistencyError("ISU running endpoint status is invalid")
        for actual, expected, label in (
            (isu.get("computation_status"), "running", "ISU computation"),
            (isu.get("scientific_support_gate_status"), "not_evaluated", "ISU scientific gate"),
            (isu.get("analysis_eligible_comparable_family_increment"), 0, "ISU comparable increment"),
            (isu.get("corrected_model_ready_family_increment"), 0, "ISU model-ready increment"),
            (isu.get("common_schedule_sensitivity_executed"), False, "ISU schedule sensitivity"),
        ):
            _equal(actual, expected, label)
        _equal(source.get("counts", {}).get("support_qualified_development_families"), 5, "ISU running support count")
        isu_execution = source.get("ISU_A35R1_execution")
        if not isinstance(isu_execution, Mapping):
            raise CurrentStateConsistencyError("ISU source execution status is missing")
        _equal(isu_execution.get("computation_status"), "running", "ISU source computation status")
        required_status_fragments = (
            "当前固定来源：ISU",
            "ISU 正在运行",
            "当前支持合格来源 5 个，历史可比来源 3 个，校正后模型就绪来源 0 个，区间内部留出 0 个",
            "ISU 运行仅允许一次，尚无科学门结果",
            "训练、预测承诺、留出数值访问和评分仍为 No-Go",
            "JCR Q1 仍未达到",
        )
    elif execution_status == "isu_a1_failed_a2_pending":
        _equal(execution.get("in_flight_execution"), None, "ISU A1 failed in-flight slot")
        _equal(research.get("in_flight_execution"), None, "ISU A1 failed research slot")
        _equal(research.get("latest_terminal_attempt"), "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1", "ISU A1 terminal attempt")
        _equal(research.get("next_fixed_source"), "UCONN_ISU_ILCC_AGING", "ISU A2 next source")
        _equal(research.get("next_fixed_run_id"), "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2", "ISU A2 next run")
        _equal(endpoint.get("endpoint_status"), "A35R1_matr_completed_ISU_A1_failed_A2_pending", "ISU A1 failure endpoint status")
        source_status = endpoint.get("source_status")
        if not isinstance(source_status, Mapping):
            raise CurrentStateConsistencyError("ISU A1 failure source status is invalid")
        isu = source_status.get("UCONN_ISU_ILCC_AGING")
        if not isinstance(isu, Mapping):
            raise CurrentStateConsistencyError("ISU A1 failure endpoint status is invalid")
        for actual, expected, label in (
            (isu.get("computation_status"), "failed_execution_before_payload_access", "ISU A1 computation"),
            (isu.get("scientific_support_gate_status"), "not_evaluable_execution_failure", "ISU A1 gate"),
            (isu.get("analysis_eligible_comparable_family_increment"), 0, "ISU A1 comparable increment"),
            (isu.get("corrected_model_ready_family_increment"), 0, "ISU A1 model-ready increment"),
        ):
            _equal(actual, expected, label)
        _equal(source.get("counts", {}).get("support_qualified_development_families"), 5, "ISU A1 failure support count")
        failure = source.get("ISU_A35R1_A1_terminal_failure")
        if not isinstance(failure, Mapping):
            raise CurrentStateConsistencyError("ISU A1 failure evidence is missing")
        _equal(failure.get("scientific_gate_status"), "not_evaluable_execution_failure", "ISU A1 failure scientific gate")
        required_status_fragments = (
            "ISU A1 失败、A2 待执行",
            "ISU A1 在 payload 访问前因执行器快照验证器不匹配而 FAILED",
            "A1 同一 run ID 永不重试；A2 是带日期的前向执行修复",
            "当前支持合格来源 5 个，历史可比来源 3 个，校正后模型就绪来源 0 个，区间内部留出 0 个",
            "训练、预测承诺、留出数值访问和评分仍为 No-Go",
            "JCR Q1 仍未达到",
        )
    elif execution_status == "matr_a1_reference_inconsistent_matr_a2_pending":
        _equal(execution.get("in_flight_execution"), None, "MATR A1 inconsistency in-flight slot")
        _equal(research.get("in_flight_execution"), None, "MATR A1 inconsistency research slot")
        _equal(research.get("next_fixed_source"), "MATR_A123_FASTCHARGE", "MATR A2 next source")
        _equal(research.get("next_fixed_run_id"), "MATR_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2", "MATR A2 next run")
        _equal(endpoint.get("endpoint_status"), "A35R1_matr_a1_reference_inconsistent_matr_a2_pending", "MATR A1 inconsistency endpoint status")
        source_status = endpoint.get("source_status")
        if not isinstance(source_status, Mapping):
            raise CurrentStateConsistencyError("MATR A1 inconsistency source status is invalid")
        matr = source_status.get("MATR_A123_FASTCHARGE")
        if not isinstance(matr, Mapping):
            raise CurrentStateConsistencyError("MATR A1 inconsistency endpoint status is invalid")
        for actual, expected, label in (
            (matr.get("computation_status"), "completed_engineering_terminal", "MATR A1 computation"),
            (matr.get("scientific_support_gate_status"), "not_usable_reference_rule_inconsistent", "MATR A1 scientific status"),
            (matr.get("analysis_eligible_comparable_family_increment"), 0, "MATR A1 comparable increment"),
            (matr.get("corrected_model_ready_family_increment"), 0, "MATR A1 model-ready increment"),
        ):
            _equal(actual, expected, label)
        _equal(source.get("counts", {}).get("support_qualified_development_families"), 4, "MATR A1 inconsistency support count")
        inconsistency = source.get("MATR_A35R1_A1_reference_inconsistency")
        if not isinstance(inconsistency, Mapping):
            raise CurrentStateConsistencyError("MATR A1 inconsistency evidence is missing")
        _equal(inconsistency.get("scientific_status"), "endpoint_reference_rule_internally_inconsistent_not_usable_for_current_claims", "MATR A1 inconsistency evidence")
        required_status_fragments = (
            "MATR A1 参考规则不一致、A2 待执行",
            "MATR A1 的代码使用前 1–10 个容量中位数，但聚合声明 nominal 1.1 Ah",
            "MATR A2 是只修复参考规则的前向新 run",
            "当前支持合格来源 4 个，历史可比来源 3 个，校正后模型就绪来源 0 个，区间内部留出 0 个",
            "ISU A1 是先前的执行器失败，不是零事件或科学门失败",
            "JCR Q1 仍未达到",
        )
    elif execution_status == "matr_a2_running":
        inflight = execution.get("in_flight_execution")
        _equal(research.get("in_flight_execution"), inflight, "MATR A2 in-flight research slot")
        if not isinstance(inflight, Mapping) or inflight.get("run_id") != "MATR_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2" or inflight.get("status") != "running":
            raise CurrentStateConsistencyError("MATR A2 running slot is invalid")
        _equal(research.get("latest_completed_execution"), "MATR_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1", "MATR A2 latest completed run")
        _equal(research.get("next_fixed_source"), "MATR_A123_FASTCHARGE", "MATR A2 next source")
        _equal(endpoint.get("endpoint_status"), "A35R1_matr_a2_running", "MATR A2 endpoint status")
        source_status = endpoint.get("source_status")
        if not isinstance(source_status, Mapping):
            raise CurrentStateConsistencyError("MATR A2 endpoint source status is invalid")
        matr = source_status.get("MATR_A123_FASTCHARGE")
        if not isinstance(matr, Mapping):
            raise CurrentStateConsistencyError("MATR A2 MATR endpoint status is invalid")
        for actual, expected, label in (
            (matr.get("computation_status"), "running", "MATR A2 computation"),
            (matr.get("scientific_support_gate_status"), "not_evaluated", "MATR A2 scientific gate"),
            (matr.get("analysis_eligible_comparable_family_increment"), 0, "MATR A2 comparable increment"),
            (matr.get("corrected_model_ready_family_increment"), 0, "MATR A2 model-ready increment"),
        ):
            _equal(actual, expected, label)
        _equal(source.get("counts", {}).get("support_qualified_development_families"), 4, "MATR A2 running support count")
        a2_execution = source.get("MATR_A35R1_A2_execution")
        if not isinstance(a2_execution, Mapping):
            raise CurrentStateConsistencyError("MATR A2 source execution status is missing")
        _equal(a2_execution.get("computation_status"), "running", "MATR A2 source computation status")
        required_status_fragments = (
            "MATR A2 正在以 nominal 1.1 Ah 全链路重认证",
            "当前仅有计算进程，无终态结果",
            "当前支持合格来源 4 个，历史可比来源 3 个，校正后模型就绪来源 0 个，区间内部留出 0 个",
            "训练、预测承诺、留出数值访问和评分仍为 No-Go",
            "JCR Q1 仍未达到",
        )
    elif execution_status == "matr_a2_completed_isu_a2r1_pending":
        _equal(execution.get("in_flight_execution"), None, "MATR A2 completed in-flight slot")
        _equal(research.get("in_flight_execution"), None, "MATR A2 completed research slot")
        _equal(research.get("latest_completed_execution"), "MATR_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2", "MATR A2 completed run")
        _equal(research.get("next_fixed_source"), "UCONN_ISU_ILCC_AGING", "ISU A2R1 next source")
        _equal(research.get("next_fixed_run_id"), "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2R1", "ISU A2R1 next run")
        _equal(endpoint.get("endpoint_status"), "A35R1_matr_a2_completed_ISU_A2R1_pending", "MATR A2 completed endpoint status")
        source_status = endpoint.get("source_status")
        if not isinstance(source_status, Mapping):
            raise CurrentStateConsistencyError("MATR A2 completed source status is invalid")
        matr = source_status.get("MATR_A123_FASTCHARGE")
        if not isinstance(matr, Mapping):
            raise CurrentStateConsistencyError("MATR A2 completed endpoint status is invalid")
        for actual, expected, label in (
            (matr.get("computation_status"), "completed", "MATR A2 completed computation"),
            (matr.get("scientific_support_gate_status"), "passed_support_gate", "MATR A2 completed support gate"),
            (matr.get("primary_at_risk"), 134, "MATR A2 at-risk count"),
            (matr.get("primary_interval_events"), 83, "MATR A2 event count"),
            (matr.get("primary_right_censored"), 51, "MATR A2 right-censor count"),
            (matr.get("reference_rule"), "frozen_nominal_1p1_Ah", "MATR A2 reference rule"),
            (matr.get("analysis_eligible_comparable_family_increment"), 0, "MATR A2 comparable increment"),
            (matr.get("corrected_model_ready_family_increment"), 0, "MATR A2 model-ready increment"),
        ):
            _equal(actual, expected, label)
        _equal(source.get("counts", {}).get("support_qualified_development_families"), 5, "MATR A2 completed support count")
        evidence = source.get("MATR_A35R1_A2_terminal_evidence")
        if not isinstance(evidence, Mapping):
            raise CurrentStateConsistencyError("MATR A2 terminal evidence is missing")
        for actual, expected, label in (
            (evidence.get("reference_rule"), "frozen_nominal_1p1_Ah", "source A2 reference rule"),
            (evidence.get("primary_at_risk"), 134, "source A2 at-risk count"),
            (evidence.get("primary_interval_events"), 83, "source A2 event count"),
            (evidence.get("primary_right_censored"), 51, "source A2 right-censor count"),
            (evidence.get("analysis_eligible_comparable_family_increment"), 0, "source A2 comparable increment"),
            (evidence.get("corrected_model_ready_family_increment"), 0, "source A2 model-ready increment"),
        ):
            _equal(actual, expected, label)
        required_status_fragments = (
            "MATR A2 已完成 nominal 1.1 Ah 前向重认证",
            "134 个进入风险集、83 个区间事件、51 个右删失",
            "当前支持合格来源 5 个，历史可比来源 3 个，校正后模型就绪来源 0 个，区间内部留出 0 个",
            "ISU A2R1 是修复后的新候选，尚未执行",
            "训练、预测承诺、留出数值访问和评分仍为 No-Go",
            "JCR Q1 仍未达到",
        )
    elif execution_status == "isu_a2r1_running":
        inflight = execution.get("in_flight_execution")
        _equal(research.get("in_flight_execution"), inflight, "ISU A2R1 in-flight research slot")
        if not isinstance(inflight, Mapping) or inflight.get("run_id") != "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2R1" or inflight.get("status") != "running":
            raise CurrentStateConsistencyError("ISU A2R1 running slot is invalid")
        _equal(research.get("latest_completed_execution"), "MATR_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2", "ISU A2R1 latest completed run")
        _equal(research.get("next_fixed_source"), "UCONN_ISU_ILCC_AGING", "ISU A2R1 next source")
        _equal(research.get("next_fixed_run_id"), "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2R1", "ISU A2R1 next run")
        _equal(endpoint.get("endpoint_status"), "A35R1_matr_a2_completed_ISU_A2R1_running", "ISU A2R1 endpoint status")
        source_status = endpoint.get("source_status")
        if not isinstance(source_status, Mapping):
            raise CurrentStateConsistencyError("ISU A2R1 endpoint source status is invalid")
        isu = source_status.get("UCONN_ISU_ILCC_AGING")
        if not isinstance(isu, Mapping):
            raise CurrentStateConsistencyError("ISU A2R1 endpoint status is invalid")
        for actual, expected, label in (
            (isu.get("computation_status"), "running", "ISU A2R1 computation"),
            (isu.get("scientific_support_gate_status"), "not_evaluated", "ISU A2R1 scientific gate"),
            (isu.get("analysis_eligible_comparable_family_increment"), 0, "ISU A2R1 comparable increment"),
            (isu.get("corrected_model_ready_family_increment"), 0, "ISU A2R1 model-ready increment"),
        ):
            _equal(actual, expected, label)
        _equal(source.get("counts", {}).get("support_qualified_development_families"), 5, "ISU A2R1 running support count")
        execution_evidence = source.get("ISU_A35R1_A2R1_execution")
        if not isinstance(execution_evidence, Mapping):
            raise CurrentStateConsistencyError("ISU A2R1 source execution status is missing")
        _equal(execution_evidence.get("computation_status"), "running", "ISU A2R1 source computation status")
        required_status_fragments = (
            "ISU A2R1 是在 MATR A2 完成后重新绑定状态的单次运行",
            "当前计算正在进行，尚无 ISU 终态或科学门结果",
            "当前支持合格来源 5 个，历史可比来源 3 个，校正后模型就绪来源 0 个，区间内部留出 0 个",
            "训练、预测承诺、留出数值访问和评分仍为 No-Go",
            "JCR Q1 仍未达到",
        )
    elif execution_status == "isu_a2r1_completed_source_inventory_pending":
        _equal(execution.get("in_flight_execution"), None, "ISU A2R1 completed in-flight slot")
        _equal(research.get("in_flight_execution"), None, "ISU A2R1 completed research slot")
        _equal(research.get("latest_completed_execution"), "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2R1", "ISU A2R1 completed run")
        _equal(research.get("next_fixed_source"), "D_LFPDATA_SOURCE_INVENTORY", "D LFPData next source")
        _equal(research.get("next_fixed_run_id"), "D_LFPDATA_SOURCE_INVENTORY_V0_20260826", "D LFPData next run")
        _equal(endpoint.get("endpoint_status"), "A35R1_three_source_support_complete_source_inventory_pending", "three-source endpoint status")
        source_status = endpoint.get("source_status")
        if not isinstance(source_status, Mapping):
            raise CurrentStateConsistencyError("three-source endpoint source status is invalid")
        isu = source_status.get("UCONN_ISU_ILCC_AGING")
        if not isinstance(isu, Mapping):
            raise CurrentStateConsistencyError("ISU A2R1 completed endpoint status is invalid")
        for actual, expected, label in (
            (isu.get("computation_status"), "completed", "ISU A2R1 completed computation"),
            (isu.get("scientific_support_gate_status"), "passed_support_gate", "ISU A2R1 completed support gate"),
            (isu.get("primary_at_risk"), 189, "ISU A2R1 at-risk count"),
            (isu.get("primary_interval_events"), 174, "ISU A2R1 event count"),
            (isu.get("primary_right_censored"), 15, "ISU A2R1 right-censor count"),
            (isu.get("analysis_eligible_comparable_family_increment"), 0, "ISU A2R1 comparable increment"),
            (isu.get("corrected_model_ready_family_increment"), 0, "ISU A2R1 model-ready increment"),
        ):
            _equal(actual, expected, label)
        _equal(source.get("counts", {}).get("support_qualified_development_families"), 6, "three-source support count")
        evidence = source.get("ISU_A35R1_A2R1_terminal_evidence")
        if not isinstance(evidence, Mapping):
            raise CurrentStateConsistencyError("ISU A2R1 terminal evidence is missing")
        for actual, expected, label in (
            (evidence.get("primary_at_risk"), 189, "source ISU A2R1 at-risk count"),
            (evidence.get("primary_interval_events"), 174, "source ISU A2R1 event count"),
            (evidence.get("primary_right_censored"), 15, "source ISU A2R1 right-censor count"),
            (evidence.get("analysis_eligible_comparable_family_increment"), 0, "source ISU A2R1 comparable increment"),
            (evidence.get("corrected_model_ready_family_increment"), 0, "source ISU A2R1 model-ready increment"),
        ):
            _equal(actual, expected, label)
        required_status_fragments = (
            "三来源支持计算完成",
            "ISU A2R1：189 at-risk、174 interval events、15 right-censored",
            "当前支持合格来源 6 个，历史可比来源 3 个，校正后模型就绪来源 0 个，区间内部留出 0 个",
            "下一步是对 D:/LFPData 做只读、无结局的来源库存与血缘盘点",
            "训练、预测承诺、留出数值访问和评分仍为 No-Go",
            "JCR Q1 仍未达到",
        )
    elif execution_status == "d_lfpdata_inventory_complete_source_selection_pending":
        _equal(execution.get("in_flight_execution"), None, "D LFPData inventory in-flight slot")
        _equal(research.get("in_flight_execution"), None, "D LFPData inventory research slot")
        _equal(research.get("latest_completed_execution"), "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2R1", "D LFPData latest completed run")
        _equal(research.get("next_fixed_source"), "D_LFPDATA_SOURCE_SELECTION", "D LFPData next source")
        _equal(research.get("next_fixed_run_id"), "D_LFPDATA_SOURCE_SELECTION_V0_20260826", "D LFPData next run")
        _equal(endpoint.get("endpoint_status"), "A35R1_three_source_support_complete_source_selection_pending", "D LFPData endpoint status")
        _equal(source.get("counts", {}).get("support_qualified_development_families"), 4, "D LFPData unique support count")
        _equal(source.get("counts", {}).get("unique_support_qualified_source_families"), 4, "D LFPData unique source-family count")
        _equal(source.get("counts", {}).get("current_generation_support_qualified_source_families"), 3, "D LFPData current-generation source-family count")
        _equal(source.get("counts", {}).get("support_qualification_attempt_count"), 3, "D LFPData support-attempt count")
        inventory = research.get("D_LFPDATA_outcome_free_inventory")
        ledger = research.get("D_LFPDATA_candidate_ledger")
        if not isinstance(inventory, Mapping) or inventory.get("payload_bytes_opened") is not False or not isinstance(ledger, Mapping) or ledger.get("support_or_model_count_increment") != 0:
            raise CurrentStateConsistencyError("D:/LFPData inventory boundary is invalid")
        required_status_fragments = (
            "三来源支持完成、D:/LFPData 盘点完成",
            "D:/LFPData` 已完成只读、无结局盘点",
            "候选项仍未资格化，科学来源增量 0",
            "当前唯一支持合格来源家族 4 个（MATR、ISU、Michigan、SDU）；A35R1 本代已完成支持计算的唯一家族 3 个",
            "ISU A1 执行失败的访问边界",
            "下一步是为选定候选建立新日期协议",
            "训练、预测承诺、留出数值访问和评分仍为 No-Go",
            "JCR Q1 仍未达到",
        )
    elif execution_status == "farasis_structure_complete_numeric_qualification_pending":
        _equal(execution.get("in_flight_execution"), None, "Farasis structure in-flight slot")
        _equal(research.get("in_flight_execution"), None, "Farasis structure research slot")
        _equal(research.get("latest_completed_execution"), "FARASIS_A37R2_STRUCTURE_AUDIT_V2_1_A1", "Farasis structure latest completed run")
        _equal(research.get("next_fixed_source"), "FARASIS_COMMERCIAL_NMC", "Farasis next source")
        _equal(research.get("next_fixed_run_id"), "FARASIS_A38_INTERVAL_QUALIFICATION_V2_1_A1", "Farasis next run")
        _equal(endpoint.get("endpoint_status"), "A35R1_farasis_structure_complete_numeric_qualification_pending", "Farasis endpoint status")
        _equal(source.get("counts", {}).get("support_qualified_development_families"), 4, "Farasis unique support count")
        _equal(source.get("counts", {}).get("current_generation_support_qualified_source_families"), 3, "Farasis current-generation support count")
        farasis = research.get("Farasis_A37R2_structure_evidence")
        if not isinstance(farasis, Mapping) or farasis.get("structure_run_id") != "FARASIS_A37R2_STRUCTURE_AUDIT_V2_1_A1" or farasis.get("parquet_row_values_read") is not False or farasis.get("support_or_model_count_increment") != 0:
            raise CurrentStateConsistencyError("Farasis structure evidence boundary is invalid")
        required_status_fragments = (
            "Farasis 结构审计完成、数值资格待开始",
            "Farasis A37R2：123 个成员、8 个 cell type",
            "support/comparable/model-ready 增量 0",
            "A37/A1、A37R1/A1 的路径合同执行失败保留为 immutable failure",
            "下一固定任务是新 run ID 的 Farasis 数值资格协议",
            "训练、预测承诺、留出访问和评分仍为 No-Go",
            "JCR Q1 仍未达到",
        )
    elif execution_status == "farasis_semantics_pilot_complete_coordinate_audit_pending":
        _equal(execution.get("in_flight_execution"), None, "Farasis semantics pilot in-flight slot")
        _equal(research.get("in_flight_execution"), None, "Farasis semantics pilot research slot")
        _equal(research.get("latest_completed_execution"), "FARASIS_A38_RAW_SEMANTICS_PILOT_V2_1_A1", "Farasis semantics pilot latest completed run")
        _equal(research.get("next_fixed_source"), "FARASIS_COMMERCIAL_NMC", "Farasis semantics next source")
        _equal(research.get("next_fixed_run_id"), "FARASIS_A39_COORDINATE_AUDIT_V2_1_A1", "Farasis semantics next run")
        _equal(endpoint.get("endpoint_status"), "A35R1_farasis_semantics_pilot_complete_coordinate_audit_pending", "Farasis semantics endpoint status")
        _equal(source.get("counts", {}).get("support_qualified_development_families"), 4, "Farasis semantics unique support count")
        _equal(source.get("counts", {}).get("current_generation_support_qualified_source_families"), 3, "Farasis semantics current-generation support count")
        pilot = research.get("Farasis_A38_semantics_pilot_evidence")
        if not isinstance(pilot, Mapping) or pilot.get("run_id") != "FARASIS_A38_RAW_SEMANTICS_PILOT_V2_1_A1" or pilot.get("individual_rows_persisted") is not False or pilot.get("support_or_model_count_increment") != 0:
            raise CurrentStateConsistencyError("Farasis semantics pilot evidence boundary is invalid")
        required_status_fragments = (
            "Farasis 语义试点完成、坐标审计待开始",
            "Farasis A38 语义试点：8 个 path-selected 代表文件",
            "未保存个体行，未生成 L80/事件，support/comparable/model-ready 增量 0",
            "下一固定任务是新的 Farasis 坐标审计协议",
            "训练、预测承诺、留出访问和评分仍为 No-Go",
            "JCR Q1 仍未达到",
        )
    elif execution_status == "farasis_a39_coordinate_audit_running":
        inflight = execution.get("in_flight_execution")
        if not isinstance(inflight, Mapping) or inflight.get("run_id") != "FARASIS_A39_COORDINATE_AUDIT_V2_1_A1" or inflight.get("status") != "running":
            raise CurrentStateConsistencyError("Farasis A39 running slot is invalid")
        _equal(research.get("in_flight_execution"), inflight, "Farasis A39 research in-flight slot")
        _equal(research.get("latest_completed_execution"), "FARASIS_A38_RAW_SEMANTICS_PILOT_V2_1_A1", "Farasis A39 latest completed run")
        _equal(research.get("next_fixed_run_id"), "FARASIS_A39_COORDINATE_AUDIT_V2_1_A1", "Farasis A39 next run")
        _equal(endpoint.get("endpoint_status"), "A35R1_farasis_a39_coordinate_audit_running", "Farasis A39 endpoint status")
        _equal(source.get("counts", {}).get("support_qualified_development_families"), 4, "Farasis A39 support count")
        evidence = source.get("Farasis_A39_coordinate_audit_execution")
        if not isinstance(evidence, Mapping) or evidence.get("computation_status") != "running" or evidence.get("support_or_model_count_increment") != 0:
            raise CurrentStateConsistencyError("Farasis A39 running evidence is invalid")
        required_status_fragments = (
            "Farasis A39 坐标审计运行中",
            "A39 不生成 p100/L80、风险集、事件、支持门或模型结果",
            "当前唯一支持合格来源家族 4 个",
            "训练、预测承诺、留出访问和留出评分仍为 No-Go",
            "JCR Q1 仍未达到",
        )
    elif execution_status == "farasis_coordinate_audit_complete_measurement_construct_pending":
        _equal(execution.get("in_flight_execution"), None, "Farasis A39 completed in-flight slot")
        _equal(research.get("in_flight_execution"), None, "Farasis A39 completed research slot")
        _equal(research.get("latest_completed_execution"), "FARASIS_A39_COORDINATE_AUDIT_V2_1_A1", "Farasis A39 completed run")
        _equal(research.get("next_fixed_run_id"), "FARASIS_A40_MEASUREMENT_CONSTRUCT_GATE_V2_1_A1", "Farasis A40 next run")
        _equal(endpoint.get("endpoint_status"), "A35R1_farasis_coordinate_audit_complete_measurement_construct_pending", "Farasis A39 completed endpoint status")
        _equal(source.get("counts", {}).get("support_qualified_development_families"), 4, "Farasis A39 completed support count")
        evidence = source.get("Farasis_A39_coordinate_audit_evidence")
        if not isinstance(evidence, Mapping) or evidence.get("run_id") != "FARASIS_A39_COORDINATE_AUDIT_V2_1_A1" or evidence.get("endpoint_events_created") is not False or evidence.get("support_or_model_count_increment") != 0:
            raise CurrentStateConsistencyError("Farasis A39 completed evidence is invalid")
        required_status_fragments = (
            "Farasis A39 坐标审计完成、测量构念门待开始",
            "A39 仅输出 8 个代表文件的聚合坐标诊断",
            "未生成 p100/L80、风险集或事件，support/comparable/model-ready 增量 0",
            "下一固定任务是 Farasis 测量构念门",
            "训练、预测承诺、留出访问和留出评分仍为 No-Go",
            "JCR Q1 仍未达到",
        )
    elif execution_status == "farasis_a40_measurement_construct_running":
        inflight = execution.get("in_flight_execution")
        if not isinstance(inflight, Mapping) or inflight.get("run_id") != "FARASIS_A40_MEASUREMENT_CONSTRUCT_GATE_V2_1_A1" or inflight.get("status") != "running":
            raise CurrentStateConsistencyError("Farasis A40 running slot is invalid")
        _equal(research.get("in_flight_execution"), inflight, "Farasis A40 research in-flight slot")
        _equal(research.get("latest_completed_execution"), "FARASIS_A39_COORDINATE_AUDIT_V2_1_A1", "Farasis A40 latest completed run")
        _equal(research.get("next_fixed_run_id"), "FARASIS_A40_MEASUREMENT_CONSTRUCT_GATE_V2_1_A1", "Farasis A40 next run")
        _equal(endpoint.get("endpoint_status"), "A35R1_farasis_a40_measurement_construct_running", "Farasis A40 endpoint status")
        evidence = source.get("Farasis_A40_measurement_construct_execution")
        if not isinstance(evidence, Mapping) or evidence.get("computation_status") != "running" or evidence.get("payload_access") is not False or evidence.get("support_or_model_count_increment") != 0:
            raise CurrentStateConsistencyError("Farasis A40 running evidence is invalid")
        required_status_fragments = (
            "Farasis A40 测量构念门运行中",
            "A40 只决定 physical-cycle/p100 路线、EFC/time 独立路线或排除",
            "support/comparable/model-ready 增量 0",
            "训练、预测承诺、留出访问和留出评分仍为 No-Go",
            "JCR Q1 仍未达到",
        )
    elif execution_status == "farasis_measurement_construct_gate_complete_p100_excluded":
        _equal(execution.get("in_flight_execution"), None, "Farasis A40 completed in-flight slot")
        _equal(research.get("in_flight_execution"), None, "Farasis A40 completed research slot")
        _equal(research.get("latest_completed_execution"), "FARASIS_A40_MEASUREMENT_CONSTRUCT_GATE_V2_1_A1", "Farasis A40 completed run")
        _equal(research.get("next_fixed_run_id"), "D_LFPDATA_SOURCE_SELECTION_V2_1_A1", "next D LFPData selection run")
        _equal(endpoint.get("endpoint_status"), "A35R1_farasis_measurement_construct_gate_complete_p100_excluded", "Farasis A40 completed endpoint status")
        evidence = source.get("Farasis_A40_measurement_construct_evidence")
        if not isinstance(evidence, Mapping) or evidence.get("run_id") != "FARASIS_A40_MEASUREMENT_CONSTRUCT_GATE_V2_1_A1" or evidence.get("physical_cycle_route") != "excluded_from_current_p100_main_analysis" or evidence.get("support_or_model_count_increment") != 0:
            raise CurrentStateConsistencyError("Farasis A40 completed evidence is invalid")
        required_status_fragments = (
            "Farasis 测量构念门完成、physical-cycle/p100 主路线排除",
            "A40 结论不是 Farasis 无寿命或零事件",
            "EFC/time 只能作为新的独立路线，当前未激活",
            "support/comparable/model-ready 增量 0",
            "下一步转向 D:/LFPData 的下一候选来源选择或模型就绪审计",
            "训练、预测承诺、留出访问和留出评分仍为 No-Go",
            "JCR Q1 仍未达到",
        )
    elif execution_status == "d_lfpdata_source_selection_complete_nasa_candidate":
        _equal(execution.get("in_flight_execution"), None, "A41 completed in-flight slot")
        _equal(research.get("in_flight_execution"), None, "A41 completed research slot")
        _equal(research.get("latest_completed_execution"), "D_LFPDATA_SOURCE_SELECTION_V2_1_A1", "A41 latest completed run")
        _equal(research.get("next_fixed_source"), "NASA_AMES_18650", "A41 next source")
        _equal(research.get("next_fixed_run_id"), "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42_V2_1_A1", "A41 next run")
        _equal(endpoint.get("endpoint_status"), "A35R1_d_lfpdata_source_selection_complete_nasa_candidate", "A41 endpoint status")
        _equal(source.get("execution_status"), execution_status, "A41 source execution status")
        evidence = research.get("D_LFPDATA_A41_source_selection_evidence")
        if not isinstance(evidence, Mapping):
            raise CurrentStateConsistencyError("A41 selection evidence is missing")
        for actual, expected, label in (
            (evidence.get("run_id"), "D_LFPDATA_SOURCE_SELECTION_V2_1_A1", "A41 evidence run"),
            (evidence.get("source_family_id"), "NASA_AMES_18650", "A41 evidence family"),
            (evidence.get("payload_bytes_opened"), False, "A41 payload boundary"),
            (evidence.get("individual_rows_opened"), False, "A41 individual-row boundary"),
            (evidence.get("numeric_or_endpoint_values_opened"), False, "A41 numeric boundary"),
            (evidence.get("support_or_model_count_increment"), 0, "A41 support increment"),
            (evidence.get("analysis_eligible_comparable_family_increment"), 0, "A41 comparable increment"),
            (evidence.get("model_ready_family_increment"), 0, "A41 model-ready increment"),
            (evidence.get("holdout_family_increment"), 0, "A41 holdout increment"),
        ):
            _equal(actual, expected, label)
        source_evidence = source.get("D_LFPDATA_A41_source_selection_evidence")
        if not isinstance(source_evidence, Mapping) or source_evidence.get("run_id") != evidence.get("run_id"):
            raise CurrentStateConsistencyError("A41 source evidence is missing or mismatched")
        _equal(source.get("counts", {}).get("support_qualified_development_families"), 4, "A41 unique support count")
        _equal(source.get("counts", {}).get("unique_support_qualified_source_families"), 4, "A41 unique family count")
        _equal(source.get("counts", {}).get("current_generation_support_qualified_source_families"), 3, "A41 current-generation support count")
        _equal(source.get("counts", {}).get("analysis_eligible_comparable_development_families"), 3, "A41 comparable count")
        _equal(source.get("counts", {}).get("corrected_endpoint_model_ready_development_families"), 0, "A41 model-ready count")
        required_status_fragments = (
            "D:/LFPData A41 只做元数据来源选择",
            "NASA_AMES_18650",
            "support/comparable/model-ready/holdout 增量均为 0",
            "下一步是新 run ID 的 NASA 坐标与端点协议",
            "训练、预测承诺、Tongji 个体真值访问和留出评分仍为 No-Go",
            "JCR Q1 仍未达到",
        )
    elif execution_status == "nasa_a42r1_crosswalk_complete_numeric_pending":
        _equal(execution.get("in_flight_execution"), None, "A42R1 completed in-flight slot")
        _equal(research.get("in_flight_execution"), None, "A42R1 completed research slot")
        _equal(research.get("latest_completed_execution"), "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42R1_V2_1_A1", "A42R1 latest completed run")
        _equal(research.get("next_fixed_source"), "NASA_AMES_18650", "A42R1 next source")
        _equal(research.get("next_fixed_run_id"), "NASA_AMES_RANDOM_WALK_NUMERIC_QUALIFICATION_A43_V2_1_A1", "A42R1 next run")
        _equal(endpoint.get("endpoint_status"), "A35R1_nasa_a42r1_crosswalk_complete_numeric_pending", "A42R1 endpoint status")
        _equal(source.get("execution_status"), execution_status, "A42R1 source execution status")
        evidence = research.get("NASA_A42R1_crosswalk_evidence")
        if not isinstance(evidence, Mapping):
            raise CurrentStateConsistencyError("A42R1 crosswalk evidence is missing")
        for actual, expected, label in (
            (evidence.get("run_id"), "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42R1_V2_1_A1", "A42R1 evidence run"),
            (evidence.get("source_family_id"), "NASA_AMES_18650", "A42R1 evidence family"),
            (evidence.get("chemistry_status"), "unknown_li_ion_not_lfp_confirmed", "A42R1 chemistry status"),
            (evidence.get("payload_bytes_opened"), False, "A42R1 payload boundary"),
            (evidence.get("numeric_values_opened"), False, "A42R1 numeric boundary"),
            (evidence.get("individual_rows_opened"), False, "A42R1 individual-row boundary"),
            (evidence.get("endpoint_events_created"), False, "A42R1 endpoint boundary"),
            (evidence.get("support_or_model_count_increment"), 0, "A42R1 support increment"),
            (evidence.get("analysis_eligible_comparable_family_increment"), 0, "A42R1 comparable increment"),
            (evidence.get("model_ready_family_increment"), 0, "A42R1 model-ready increment"),
            (evidence.get("holdout_family_increment"), 0, "A42R1 holdout increment"),
        ):
            _equal(actual, expected, label)
        _equal(source.get("counts", {}).get("support_qualified_development_families"), 4, "A42R1 unique support count")
        _equal(source.get("counts", {}).get("unique_support_qualified_source_families"), 4, "A42R1 unique family count")
        _equal(source.get("counts", {}).get("current_generation_support_qualified_source_families"), 3, "A42R1 current-generation support count")
        _equal(source.get("counts", {}).get("analysis_eligible_comparable_development_families"), 3, "A42R1 comparable count")
        _equal(source.get("counts", {}).get("corrected_endpoint_model_ready_development_families"), 0, "A42R1 model-ready count")
        required_status_fragments = (
            "A42R1 仅完成 D:/LFPData 的 outcome-free campaign–cell–coordinate–endpoint 交叉表",
            "NASA random-walk 与 ordinary-ageing 分开审计",
            "事件、删失、容量和端点均未读取",
            "support/comparable/model-ready/holdout 增量均为 0",
            "下一步必须先冻结并测试数值适配器",
            "JCR Q1 仍未达到",
        )
    elif execution_status == "nasa_a43r2_ready_not_started":
        _equal(execution.get("in_flight_execution"), None, "A43R2 ready in-flight slot")
        _equal(research.get("in_flight_execution"), None, "A43R2 ready research slot")
        _equal(research.get("latest_completed_execution"), "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42R1_V2_1_A1", "A43R2 parent latest completed run")
        _equal(research.get("next_fixed_source"), "NASA_AMES_18650", "A43R2 next source")
        _equal(research.get("next_fixed_run_id"), "NASA_AMES_ORDINARY_AGEING_OBSERVATION_DIAGNOSTIC_A43R2_V2_1_A1", "A43R2 next run")
        _equal(endpoint.get("endpoint_status"), "A35R1_nasa_a43r2_observation_diagnostic_ready_not_started", "A43R2 endpoint status")
        _equal(source.get("execution_status"), execution_status, "A43R2 source execution status")
        evidence = research.get("NASA_A43R2_observation_diagnostic")
        if not isinstance(evidence, Mapping):
            raise CurrentStateConsistencyError("A43R2 observation diagnostic evidence is missing")
        for actual, expected, label in (
            (evidence.get("run_id"), "NASA_AMES_ORDINARY_AGEING_OBSERVATION_DIAGNOSTIC_A43R2_V2_1_A1", "A43R2 evidence run"),
            (evidence.get("source_family_id"), "NASA_AMES_18650", "A43R2 evidence family"),
            (evidence.get("source_campaign_id"), "NASA_AMES_ORDINARY_AGEING", "A43R2 campaign"),
            (evidence.get("random_walk_campaign_excluded"), True, "A43R2 random walk exclusion"),
            (evidence.get("numeric_values_opened"), False, "A43R2 numeric boundary"),
            (evidence.get("individual_rows_opened"), False, "A43R2 individual-row boundary"),
            (evidence.get("endpoint_events_created"), False, "A43R2 endpoint boundary"),
            (evidence.get("support_or_model_count_increment"), 0, "A43R2 support increment"),
            (evidence.get("analysis_eligible_comparable_family_increment"), 0, "A43R2 comparable increment"),
            (evidence.get("model_ready_family_increment"), 0, "A43R2 model-ready increment"),
            (evidence.get("holdout_family_increment"), 0, "A43R2 holdout increment"),
            (evidence.get("physical_cycle_p100_claim"), False, "A43R2 physical-cycle boundary"),
        ):
            _equal(actual, expected, label)
        _equal(source.get("counts", {}).get("support_qualified_development_families"), 4, "A43R2 unique support count")
        _equal(source.get("counts", {}).get("unique_support_qualified_source_families"), 4, "A43R2 unique family count")
        _equal(source.get("counts", {}).get("current_generation_support_qualified_source_families"), 3, "A43R2 current-generation support count")
        _equal(source.get("counts", {}).get("analysis_eligible_comparable_development_families"), 3, "A43R2 comparable count")
        _equal(source.get("counts", {}).get("corrected_endpoint_model_ready_development_families"), 0, "A43R2 model-ready count")
        required_status_fragments = (
            "A43R1 在访问前因坐标估计对象冲突被 superseded",
            "A43R2 只审计",
            "不能证明 physical cycle 100",
            "support increment 固定为 0",
            "JCR Q1 仍未达到",
        )
    elif execution_status == "nasa_a43r2_observation_diagnostic_complete":
        _equal(execution.get("in_flight_execution"), None, "A43R2 complete in-flight slot")
        _equal(research.get("in_flight_execution"), None, "A43R2 complete research slot")
        _equal(research.get("latest_completed_execution"), "NASA_AMES_ORDINARY_AGEING_OBSERVATION_DIAGNOSTIC_A43R2_V2_1_A1", "A43R2 completed run")
        _equal(research.get("next_fixed_source"), None, "A43R2 next source")
        _equal(research.get("next_fixed_run_id"), None, "A43R2 next run")
        _equal(endpoint.get("endpoint_status"), "A35R1_nasa_a43r2_observation_diagnostic_complete_no_p100_support", "A43R2 endpoint status")
        _equal(source.get("execution_status"), execution_status, "A43R2 source execution status")
        evidence = research.get("NASA_A43R2_observation_diagnostic")
        if not isinstance(evidence, Mapping):
            raise CurrentStateConsistencyError("A43R2 complete evidence is missing")
        for actual, expected, label in (
            (evidence.get("run_id"), "NASA_AMES_ORDINARY_AGEING_OBSERVATION_DIAGNOSTIC_A43R2_V2_1_A1", "A43R2 completed evidence run"),
            (evidence.get("source_family_id"), "NASA_AMES_18650", "A43R2 completed family"),
            (evidence.get("source_campaign_id"), "NASA_AMES_ORDINARY_AGEING", "A43R2 completed campaign"),
            (evidence.get("numeric_values_opened"), True, "A43R2 numeric access"),
            (evidence.get("individual_rows_opened"), False, "A43R2 individual rows"),
            (evidence.get("endpoint_events_created"), False, "A43R2 endpoint boundary"),
            (evidence.get("support_or_model_count_increment"), 0, "A43R2 support increment"),
            (evidence.get("analysis_eligible_comparable_family_increment"), 0, "A43R2 comparable increment"),
            (evidence.get("model_ready_family_increment"), 0, "A43R2 model-ready increment"),
            (evidence.get("holdout_family_increment"), 0, "A43R2 holdout increment"),
            (evidence.get("physical_cycle_p100_claim"), False, "A43R2 physical cycle boundary"),
        ):
            _equal(actual, expected, label)
        _equal(source.get("counts", {}).get("support_qualified_development_families"), 4, "A43R2 complete unique support count")
        _equal(source.get("counts", {}).get("unique_support_qualified_source_families"), 4, "A43R2 complete unique family count")
        _equal(source.get("counts", {}).get("current_generation_support_qualified_source_families"), 3, "A43R2 complete current-generation count")
        _equal(source.get("counts", {}).get("analysis_eligible_comparable_development_families"), 3, "A43R2 complete comparable count")
        _equal(source.get("counts", {}).get("corrected_endpoint_model_ready_development_families"), 0, "A43R2 complete model-ready count")
        required_status_fragments = (
            "A43R2 读取了",
            "没有官方 cycle number 可用",
            "不声称 physical cycle 100",
            "A43R1 由于坐标估计对象冲突在数值访问前 superseded",
            "JCR Q1 仍未达到",
        )
    elif execution_status == "nasa_a43r2r1_coordinate_qc_complete":
        _equal(execution.get("in_flight_execution"), None, "A43R2R1 complete in-flight slot")
        _equal(research.get("in_flight_execution"), None, "A43R2R1 complete research slot")
        run_id = "NASA_AMES_ORDINARY_AGEING_COORDINATE_QC_A43R2R1_V2_1_A1"
        _equal(research.get("latest_completed_execution"), run_id, "A43R2R1 completed run")
        _equal(research.get("next_fixed_source"), None, "A43R2R1 next source")
        _equal(research.get("next_fixed_run_id"), None, "A43R2R1 next run")
        _equal(endpoint.get("endpoint_status"), "A35R1_nasa_a43r2r1_coordinate_qc_complete_no_scientific_increment", "A43R2R1 endpoint status")
        _equal(source.get("execution_status"), execution_status, "A43R2R1 source execution status")
        evidence = research.get("NASA_A43R2R1_coordinate_qc")
        if not isinstance(evidence, Mapping):
            raise CurrentStateConsistencyError("A43R2R1 coordinate QC evidence is missing")
        expected_evidence = (
            (evidence.get("run_id"), run_id, "A43R2R1 evidence run"),
            (evidence.get("source_family_id"), "NASA_AMES_18650", "A43R2R1 evidence family"),
            (evidence.get("source_campaign_id"), "NASA_AMES_ORDINARY_AGEING", "A43R2R1 campaign"),
            (evidence.get("numeric_values_opened"), True, "A43R2R1 numeric access"),
            (evidence.get("coordinate_qc_rows_exported"), True, "A43R2R1 coordinate QC rows"),
            (evidence.get("raw_to_discharge_mapping_exported"), True, "A43R2R1 mapping rows"),
            (evidence.get("individual_capacity_or_endpoint_rows_exported"), False, "A43R2R1 endpoint-row boundary"),
            (evidence.get("endpoint_events_created"), False, "A43R2R1 endpoint boundary"),
            (evidence.get("support_or_model_count_increment"), 0, "A43R2R1 support increment"),
            (evidence.get("analysis_eligible_comparable_family_increment"), 0, "A43R2R1 comparable increment"),
            (evidence.get("model_ready_family_increment"), 0, "A43R2R1 model-ready increment"),
            (evidence.get("holdout_family_increment"), 0, "A43R2R1 holdout increment"),
            (evidence.get("physical_cycle_p100_claim"), False, "A43R2R1 physical-cycle boundary"),
            (evidence.get("risk_entry_count"), 8, "A43R2R1 risk-entry count"),
            (evidence.get("any_first_crossing_count"), 4, "A43R2R1 first-crossing count"),
            (evidence.get("persistence_confirmed_count"), 3, "A43R2R1 persistent count"),
            (evidence.get("nonpersistent_single_crossing_count"), 1, "A43R2R1 nonpersistent count"),
            (evidence.get("right_censored_count"), 4, "A43R2R1 right-censored count"),
            (evidence.get("reference_incomplete_count"), 4, "A43R2R1 reference-incomplete count"),
            (evidence.get("landmark_unavailable_count"), 20, "A43R2R1 landmark-unavailable count"),
            (evidence.get("already_failed_before_diagnostic_index_count"), 2, "A43R2R1 pre-index failure count"),
        )
        for actual, expected, label in expected_evidence:
            _equal(actual, expected, label)
        for actual, expected, label in (
            (source.get("counts", {}).get("support_qualified_development_families"), 4, "A43R2R1 unique support count"),
            (source.get("counts", {}).get("unique_support_qualified_source_families"), 4, "A43R2R1 unique family count"),
            (source.get("counts", {}).get("current_generation_support_qualified_source_families"), 3, "A43R2R1 current-generation count"),
            (source.get("counts", {}).get("analysis_eligible_comparable_development_families"), 3, "A43R2R1 comparable count"),
            (source.get("counts", {}).get("corrected_endpoint_model_ready_development_families"), 0, "A43R2R1 model-ready count"),
        ):
            _equal(actual, expected, label)
        required_status_fragments = (
            "A43R2R1 保留 A43R2 原结果",
            "34 total → 8 risk-entry",
            "reference_incomplete 原因",
            "不声称 physical cycle 100/p100",
            "JCR Q1 仍未达到",
        )
    elif execution_status == "nasa_a43r2r2r1_persistence_status_erratum_complete":
        _equal(execution.get("in_flight_execution"), None, "A43R2R2R1 complete in-flight slot")
        _equal(research.get("in_flight_execution"), None, "A43R2R2R1 complete research slot")
        run_id = "NASA_AMES_ORDINARY_AGEING_PERSISTENCE_STATUS_CORRECTION_A43R2R2R1_V2_1_A1"
        _equal(research.get("latest_completed_execution"), run_id, "A43R2R2R1 completed run")
        _equal(research.get("next_fixed_source"), None, "A43R2R2R1 next source")
        _equal(research.get("next_fixed_run_id"), None, "A43R2R2R1 next run")
        _equal(endpoint.get("endpoint_status"), "A35R1_nasa_a43r2r2r1_persistence_status_erratum_complete_no_scientific_increment", "A43R2R2R1 endpoint status")
        _equal(source.get("execution_status"), execution_status, "A43R2R2R1 source execution status")
        evidence = research.get("NASA_A43R2R2R1_persistence_status_erratum")
        if not isinstance(evidence, Mapping):
            raise CurrentStateConsistencyError("A43R2R2R1 persistence erratum evidence is missing")
        _equal(evidence.get("run_id"), run_id, "A43R2R2R1 evidence run")
        _equal(evidence.get("source_family_id"), "NASA_AMES_18650", "A43R2R2R1 evidence family")
        _equal(evidence.get("individual_capacity_or_endpoint_rows_exported"), False, "A43R2R2R1 endpoint-row boundary")
        _equal(evidence.get("endpoint_events_created"), False, "A43R2R2R1 endpoint boundary")
        _equal(evidence.get("persistence_confirmation_status_counts"), {"confirmed_low": 3, "confirmed_recovery": 0, "no_next_valid_observation": 1, "not_applicable": 30}, "A43R2R2R1 persistence cross-tab")
        _equal(evidence.get("recovery_after_confirmed_crossing_count"), 1, "A43R2R2R1 recovery count")
        for actual, expected, label in (
            (evidence.get("support_or_model_count_increment"), 0, "A43R2R1 support increment"),
            (evidence.get("analysis_eligible_comparable_family_increment"), 0, "A43R2R1 comparable increment"),
            (evidence.get("model_ready_family_increment"), 0, "A43R2R1 model-ready increment"),
            (evidence.get("holdout_family_increment"), 0, "A43R2R1 holdout increment"),
            (evidence.get("physical_cycle_p100_claim"), False, "A43R2R1 physical-cycle boundary"),
        ):
            _equal(actual, expected, label)
        for actual, expected, label in (
            (source.get("counts", {}).get("support_qualified_development_families"), 4, "A43R2R1 unique support count"),
            (source.get("counts", {}).get("unique_support_qualified_source_families"), 4, "A43R2R1 unique family count"),
            (source.get("counts", {}).get("current_generation_support_qualified_source_families"), 3, "A43R2R1 current-generation count"),
            (source.get("counts", {}).get("analysis_eligible_comparable_development_families"), 3, "A43R2R1 comparable count"),
            (source.get("counts", {}).get("corrected_endpoint_model_ready_development_families"), 0, "A43R2R1 model-ready count"),
        ):
            _equal(actual, expected, label)
        required_status_fragments = (
            "A43R2R2R1 前向更正",
            "3 persistence-confirmed",
            "1 persistence-unconfirmed",
            "B0054 无下一条有效观察",
            "JCR Q1 仍未达到",
        )
    elif execution_status == "a44r1_source_comparability_audit_complete":
        _equal(execution.get("in_flight_execution"), None, "A44R1 complete in-flight slot")
        _equal(research.get("in_flight_execution"), None, "A44R1 complete research slot")
        run_id = "SOURCE_COMPARABILITY_AUDIT_A44R1_V2_1_A1"
        _equal(research.get("latest_completed_execution"), run_id, "A44R1 completed run")
        _equal(research.get("next_fixed_source"), None, "A44R1 next source")
        _equal(research.get("next_fixed_run_id"), None, "A44R1 next run")
        _equal(endpoint.get("endpoint_status"), "A35R1_a44r1_source_comparability_audit_complete_no_scientific_increment", "A44R1 endpoint status")
        _equal(source.get("execution_status"), execution_status, "A44R1 source execution status")
        evidence = research.get("A44R1_source_comparability_audit")
        if not isinstance(evidence, Mapping):
            raise CurrentStateConsistencyError("A44R1 source comparability evidence is missing")
        _equal(evidence.get("run_id"), run_id, "A44R1 evidence run")
        _equal(evidence.get("source_family_ids"), ["MATR_A123_FASTCHARGE", "MICHIGAN_BATTERY_LAB_NMC", "UCONN_ISU_ILCC_AGING"], "A44R1 evidence families")
        _equal(evidence.get("planned_schedule_established_all"), False, "A44R1 planned schedule boundary")
        _equal(evidence.get("car_established_all"), False, "A44R1 CAR boundary")
        _equal(evidence.get("common_schedule_sensitivity_executed_all"), False, "A44R1 common schedule boundary")
        _equal(evidence.get("measurement_and_coordinate_classes_interchangeable"), False, "A44R1 construct boundary")
        _equal(evidence.get("individual_capacity_or_endpoint_rows_exported"), False, "A44R1 endpoint-row boundary")
        _equal(evidence.get("endpoint_events_created"), False, "A44R1 endpoint boundary")
        for actual, expected, label in (
            (evidence.get("support_or_model_count_increment"), 0, "A44R1 support increment"),
            (evidence.get("analysis_eligible_comparable_family_increment"), 0, "A44R1 comparable increment"),
            (evidence.get("model_ready_family_increment"), 0, "A44R1 model-ready increment"),
            (evidence.get("holdout_family_increment"), 0, "A44R1 holdout increment"),
        ):
            _equal(actual, expected, label)
        expected_flows = {
            "MATR_A123_FASTCHARGE": {"at_risk": 134, "interval_events": 83, "right_censored": 51},
            "MICHIGAN_BATTERY_LAB_NMC": {"at_risk": 40, "interval_events": 40, "right_censored": 0},
            "UCONN_ISU_ILCC_AGING": {"at_risk": 189, "interval_events": 174, "right_censored": 15},
        }
        _equal(evidence.get("flows"), expected_flows, "A44R1 source flows")
        for actual, expected, label in (
            (source.get("counts", {}).get("support_qualified_development_families"), 4, "A44R1 unique support count"),
            (source.get("counts", {}).get("unique_support_qualified_source_families"), 4, "A44R1 unique family count"),
            (source.get("counts", {}).get("current_generation_support_qualified_source_families"), 3, "A44R1 current-generation count"),
            (source.get("counts", {}).get("analysis_eligible_comparable_development_families"), 3, "A44R1 comparable count"),
            (source.get("counts", {}).get("corrected_endpoint_model_ready_development_families"), 0, "A44R1 model-ready count"),
        ):
            _equal(actual, expected, label)
        required_status_fragments = (
            "A44R1 完成",
            "planned schedule 未建立",
            "CAR/非信息性巡检未证明",
            "JCR Q1 仍未达到",
        )
    elif execution_status == "a44r2_current_comparable_semantics_erratum_complete":
        _equal(execution.get("in_flight_execution"), None, "A44R2 complete in-flight slot")
        _equal(research.get("in_flight_execution"), None, "A44R2 complete research slot")
        run_id = "SOURCE_COMPARABILITY_AUDIT_A44R1_V2_1_A1"
        _equal(research.get("latest_completed_execution"), run_id, "A44R2 parent completed run")
        _equal(research.get("next_fixed_source"), None, "A44R2 next source")
        _equal(research.get("next_fixed_run_id"), None, "A44R2 next run")
        _equal(endpoint.get("endpoint_status"), "A35R1_a44r2_current_comparable_semantics_erratum_complete_no_scientific_increment", "A44R2 endpoint status")
        _equal(source.get("execution_status"), execution_status, "A44R2 source execution status")
        evidence = research.get("A44R2_current_comparable_semantics_erratum")
        if not isinstance(evidence, Mapping):
            raise CurrentStateConsistencyError("A44R2 comparable semantics evidence is missing")
        _equal(evidence.get("historical_analysis_eligible_comparable_development_families"), 3, "A44R2 historical comparable count")
        _equal(evidence.get("current_analysis_eligible_comparable_development_families"), 0, "A44R2 current comparable count")
        _equal(evidence.get("corrected_endpoint_model_ready_development_families"), 0, "A44R2 model-ready count")
        _equal(evidence.get("source_comparability_status"), "blocked", "A44R2 comparability status")
        for actual, expected, label in (
            (source.get("counts", {}).get("historical_analysis_eligible_comparable_development_families"), 3, "A44R2 source historical comparable count"),
            (source.get("counts", {}).get("analysis_eligible_comparable_development_families"), 0, "A44R2 source current comparable count"),
            (source.get("counts", {}).get("corrected_endpoint_model_ready_development_families"), 0, "A44R2 source model-ready count"),
            (source.get("counts", {}).get("support_qualified_development_families"), 4, "A44R2 unique support count"),
            (source.get("counts", {}).get("unique_support_qualified_source_families"), 4, "A44R2 unique family count"),
            (source.get("counts", {}).get("current_generation_support_qualified_source_families"), 3, "A44R2 current-generation count"),
        ):
            _equal(actual, expected, label)
        required_status_fragments = (
            "A44R2 前向拆分证据等级",
            "analysis-eligible comparable 候选 3",
            "analysis-eligible comparable 0",
            "corrected model-ready 0",
            "JCR Q1 仍未达到",
        )
    elif execution_status == "a72r2_rwth_holdout_score_complete":
        _equal(execution.get("in_flight_execution"), None, "A72R2 in-flight slot")
        _equal(research.get("in_flight_execution"), None, "A72R2 research slot")
        run_id = "A72R2_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_A1_20260828"
        _equal(research.get("latest_completed_execution"), run_id, "A72R2 latest completed run")
        _equal(research.get("latest_terminal_attempt"), run_id, "A72R2 latest terminal run")
        _equal(endpoint.get("endpoint_status"), "A72R2_rwth_process_sealed_internal_holdout_score_complete", "A72R2 endpoint status")
        _equal(source.get("execution_status"), execution_status, "A72R2 source execution status")
        source_counts = source.get("counts", {})
        for actual, expected, label in (
            (source_counts.get("support_qualified_development_families"), 4, "A72R2 unique support count"),
            (source_counts.get("unique_support_qualified_source_families"), 4, "A72R2 unique family count"),
            (source_counts.get("current_generation_support_qualified_source_families"), 3, "A72R2 current-generation support count"),
            (source_counts.get("historical_analysis_eligible_comparable_development_families"), 3, "A72R2 historical comparable count"),
            (source_counts.get("analysis_eligible_comparable_development_families"), 0, "A72R2 current comparable count"),
            (source_counts.get("corrected_endpoint_model_ready_development_families"), 0, "A72R2 model-ready count"),
            (source_counts.get("interval_recertified_process_sealed_internal_holdout_families"), 1, "A72R2 holdout count"),
        ):
            _equal(actual, expected, label)
        evidence = research.get("A72R2_RWTH_holdout_score")
        if not isinstance(evidence, Mapping):
            raise CurrentStateConsistencyError("A72R2 holdout evidence is missing")
        for actual, expected, label in (
            (evidence.get("run_id"), run_id, "A72R2 evidence run"),
            (evidence.get("total_cells"), 48, "A72R2 total cells"),
            (evidence.get("at_risk_count"), 48, "A72R2 at-risk count"),
            (evidence.get("interval_event_count"), 48, "A72R2 event count"),
            (evidence.get("right_censored_count"), 0, "A72R2 right-censor count"),
            (evidence.get("accepted_pair_count"), 818, "A72R2 accepted pair count"),
            (evidence.get("identifiable_pair_count"), 603, "A72R2 identifiable pair count"),
            (evidence.get("physical_cycle_coordinate_established"), False, "A72R2 physical coordinate boundary"),
            (evidence.get("external_or_blinded_validation"), False, "A72R2 external/blinded boundary"),
        ):
            _equal(actual, expected, label)
        required_status_fragments = (
            "A72R2",
            "RWTH 前向内部留出",
            "48/48",
            "603",
            "0 个外部或盲法验证来源",
            "当前绝对 L80 可比来源 0",
            "JCR Q1 仍未达到",
        )
    elif execution_status == "nasa_a43r1_ready_not_started":
        _equal(execution.get("in_flight_execution"), None, "A43R1 ready in-flight slot")
        _equal(research.get("in_flight_execution"), None, "A43R1 ready research slot")
        _equal(research.get("latest_completed_execution"), "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42R1_V2_1_A1", "A43R1 parent latest completed run")
        _equal(research.get("next_fixed_source"), "NASA_AMES_18650", "A43R1 next source")
        _equal(research.get("next_fixed_run_id"), "NASA_AMES_ORDINARY_AGEING_NUMERIC_QUALIFICATION_A43R1_V2_1_A1", "A43R1 next run")
        _equal(endpoint.get("endpoint_status"), "A35R1_nasa_a43r1_numeric_qualification_ready_not_started", "A43R1 endpoint status")
        _equal(source.get("execution_status"), execution_status, "A43R1 source execution status")
        evidence = research.get("NASA_A43R1_numeric_qualification")
        if not isinstance(evidence, Mapping):
            raise CurrentStateConsistencyError("A43R1 numeric qualification evidence is missing")
        for actual, expected, label in (
            (evidence.get("run_id"), "NASA_AMES_ORDINARY_AGEING_NUMERIC_QUALIFICATION_A43R1_V2_1_A1", "A43R1 evidence run"),
            (evidence.get("source_family_id"), "NASA_AMES_18650", "A43R1 evidence family"),
            (evidence.get("source_campaign_id"), "NASA_AMES_ORDINARY_AGEING", "A43R1 campaign"),
            (evidence.get("random_walk_campaign_excluded"), True, "A43R1 random walk exclusion"),
            (evidence.get("numeric_values_opened"), False, "A43R1 numeric boundary"),
            (evidence.get("individual_rows_opened"), False, "A43R1 individual-row boundary"),
            (evidence.get("endpoint_events_created"), False, "A43R1 endpoint boundary"),
            (evidence.get("support_or_model_count_increment"), 0, "A43R1 support increment"),
            (evidence.get("analysis_eligible_comparable_family_increment"), 0, "A43R1 comparable increment"),
            (evidence.get("model_ready_family_increment"), 0, "A43R1 model-ready increment"),
            (evidence.get("holdout_family_increment"), 0, "A43R1 holdout increment"),
        ):
            _equal(actual, expected, label)
        _equal(source.get("counts", {}).get("support_qualified_development_families"), 4, "A43R1 unique support count")
        _equal(source.get("counts", {}).get("unique_support_qualified_source_families"), 4, "A43R1 unique family count")
        _equal(source.get("counts", {}).get("current_generation_support_qualified_source_families"), 3, "A43R1 current-generation support count")
        _equal(source.get("counts", {}).get("analysis_eligible_comparable_development_families"), 3, "A43R1 comparable count")
        _equal(source.get("counts", {}).get("corrected_endpoint_model_ready_development_families"), 0, "A43R1 model-ready count")
        required_status_fragments = (
            "A43R1 已在数值访问前冻结",
            "ordinary-ageing",
            "随机负载 campaign 保持排除",
            "ready_not_started",
            "JCR Q1 仍未达到",
        )
    else:
        raise CurrentStateConsistencyError(
            f"unknown A35R1 execution status: {execution_status!r}"
        )

    source_counts = source.get("counts", {})
    for actual, expected, label in (
        (
            research.get("support_qualified_development_families"),
            source_counts.get(
                "interval_support_qualified_development_families",
                source_counts.get("support_qualified_development_families"),
            ),
            "support-qualified family count",
        ),
        (
            research.get(
                "historical_interval_analysis_eligible_comparable_"
                "development_families"
            ),
            source_counts.get(
                "historical_analysis_eligible_comparable_development_families",
                source_counts.get(
                    "interval_analysis_eligible_comparable_development_families",
                    source_counts.get("analysis_eligible_comparable_development_families"),
                ),
            ),
            "historical comparable family count",
        ),
        (
            research.get("corrected_endpoint_model_ready_development_families"),
            source_counts.get("corrected_endpoint_model_ready_development_families"),
            "corrected model-ready family count",
        ),
        (
            research.get("interval_internal_holdout_families"),
            source_counts.get(
                "interval_recertified_process_sealed_internal_holdout_families",
                source_counts.get("interval_internal_holdout_families"),
            ),
            "interval internal holdout count",
        ),
        (
            endpoint.get("corrected_endpoint_model_ready_development_families"),
            research.get("corrected_endpoint_model_ready_development_families"),
            "endpoint model-ready count",
        ),
        (
            endpoint.get("interval_internal_holdout_families"),
            research.get("interval_internal_holdout_families"),
            "endpoint holdout count",
        ),
    ):
        _equal(actual, expected, label)

    for current, key, label in (
        (protocol, "training_authorized", "protocol training"),
        (execution, "training_authorized", "execution training"),
        (research, "training_authorized", "research training"),
        (endpoint, "training_authorized", "endpoint training"),
        (source, "formal_training_authorized", "source training"),
        (protocol, "holdout_numeric_access_or_scoring_authorized", "protocol holdout"),
        (execution, "holdout_numeric_access_authorized", "execution holdout access"),
        (execution, "holdout_scoring_authorized", "execution holdout scoring"),
        (research, "holdout_numeric_access_authorized", "research holdout access"),
        (research, "holdout_scoring_authorized", "research holdout scoring"),
        (endpoint, "holdout_numeric_access_authorized", "endpoint holdout access"),
        (endpoint, "holdout_scoring_authorized", "endpoint holdout scoring"),
    ):
        _equal(current.get(key), False, f"{label} gate")
    for current, label in (
        (protocol, "protocol"),
        (execution, "execution"),
        (research, "research"),
        (endpoint, "endpoint"),
    ):
        _equal(
            current.get("source_endpoint_recertification_execution_authorized"),
            True,
            f"{label} recertification authorization",
        )

    for fragment in required_status_fragments:
        if fragment not in current_status_text:
            raise CurrentStateConsistencyError(
                f"CURRENT_STATUS missing A35R1 fragment: {fragment}"
            )
    for fragment in (
        "q1_v2_protocol = effective_v2_1_a28",
        "q1_v2_current_effective_protocol = a31_",
        "q1_v2_current_effective_protocol = a32_",
        "q1_v2_current_effective_protocol = a33_",
        "q1_v2_in_flight_execution = a34_a1_running",
    ):
        if fragment in current_status_text:
            raise CurrentStateConsistencyError(
                f"CURRENT_STATUS retains stale pre-A35R1 fragment: {fragment}"
            )


def validate_deliverables_pointer(
    workspace_root: Path,
    *,
    research_state: Mapping[str, Any],
    current_status_text: str,
) -> dict[str, Any]:
    """Validate the current report pointer without upgrading science evidence."""

    root = workspace_root.resolve()
    pointer = _load_json(root / DELIVERABLE_POINTER)
    for role, artifact in pointer.get("artifacts", {}).items():
        path = artifact.get("path")
        expected = artifact.get("sha256")
        if not isinstance(path, str) or not isinstance(expected, str):
            raise CurrentStateConsistencyError(
                f"deliverable pointer is incomplete for {role}"
            )
        _equal(_sha256(root / path), expected, f"deliverable {role} SHA-256")
    boundary = pointer.get("evidence_boundary", {})
    docx = pointer.get("artifacts", {}).get("docx", {})
    pdf = pointer.get("artifacts", {}).get("pdf", {})
    for actual, expected, label in (
        (docx.get("openxml_validation_errors"), 0, "deliverable OpenXML errors"),
        (docx.get("embedded_image_count"), 6, "deliverable embedded image count"),
        (docx.get("raw_latex_control_string_count"), 0, "deliverable raw LaTeX count"),
        (docx.get("A31_current_label_count"), 0, "deliverable stale A31 label count"),
        (pdf.get("page_count"), 62, "deliverable PDF page count"),
        (pdf.get("page_size"), "A4", "deliverable PDF page size"),
        (
            boundary.get("six_core_figures_embedded"),
            True,
            "deliverable six-figure integration",
        ),
        (
            boundary.get("illustrated_successor_pending"),
            False,
            "deliverable illustrated successor status",
        ),
    ):
        _equal(actual, expected, label)
    research_gate = _research_gate_view(research_state)
    pointed_model_ready = boundary.get(
        "corrected_endpoint_model_ready_development_families"
    )
    if pointed_model_ready is None:
        pointed_model_ready = boundary.get(
            "A32_corrected_endpoint_model_ready_development_families"
        )
    _equal(
        pointed_model_ready,
        research_gate.get("corrected_endpoint_model_ready_development_families"),
        "deliverable model-ready family count",
    )
    _equal(
        boundary.get("interval_internal_holdout_families"),
        research_gate.get("interval_internal_holdout_families"),
        "deliverable holdout family count",
    )
    version = pointer.get("current_report_version")
    separate_pointer_mode = (
        research_state.get("effective_protocol_id") == A35R1_PROTOCOL_ID
    )
    if not isinstance(version, str) or (
        not separate_pointer_mode and version not in current_status_text
    ):
        raise CurrentStateConsistencyError(
            "CURRENT_STATUS does not name the current report version"
        )
    if pointer.get("scientific_evidence_increased_by_pointer_or_document_validation"):
        raise CurrentStateConsistencyError(
            "deliverable pointer overclaims scientific evidence"
        )
    return {
        "current_report_version": version,
        "artifact_count": len(pointer.get("artifacts", {})),
        "scientific_evidence_increased": False,
    }


def _validate_formal_artifact(
    root: Path,
    artifact: Mapping[str, Any],
    label: str,
) -> Path:
    target = _workspace_path(root, artifact.get("path"), label)
    expected_hash = artifact.get("sha256")
    if not isinstance(expected_hash, str):
        raise CurrentStateConsistencyError(f"{label} SHA-256 is missing")
    _equal(_sha256(target), expected_hash, f"{label} SHA-256")
    expected_bytes = artifact.get("bytes")
    if expected_bytes is not None:
        _equal(target.stat().st_size, expected_bytes, f"{label} byte count")
    return target


def validate_formal_reports_pointer(
    workspace_root: Path,
    *,
    research_state: Mapping[str, Any],
    current_status_text: str,
) -> dict[str, Any]:
    """Validate the three-stage report pointer without upgrading science evidence."""

    root = workspace_root.resolve()
    pointer_path = root / FORMAL_REPORT_POINTER
    pointer = _load_json(pointer_path)
    _equal(
        pointer.get("schema_version"),
        "lifetwin.current_formal_reports_pointer.v1",
        "formal report pointer schema",
    )
    reports = pointer.get("reports")
    if not isinstance(reports, Mapping):
        raise CurrentStateConsistencyError("formal report roles are missing")
    _equal(
        set(reports),
        {"opening", "midterm", "closeout_learning_report"},
        "formal report roles",
    )

    rendered_versions: dict[str, str] = {}
    for role in ("opening", "midterm"):
        report = reports.get(role)
        if not isinstance(report, Mapping):
            raise CurrentStateConsistencyError(f"formal {role} report is invalid")
        _equal(report.get("source_version"), "R4_20260824", f"{role} source version")
        _equal(
            report.get("rendered_delivery_version"),
            "R4R1_20260824",
            f"{role} rendered version",
        )
        _equal(
            report.get("temporal_attribute"),
            "retrospective_reconstruction_noncontemporaneous_not_backdated",
            f"{role} temporal boundary",
        )
        for artifact_role in ("content_source", "docx", "pdf", "validation_record"):
            artifact = report.get(artifact_role)
            if not isinstance(artifact, Mapping):
                raise CurrentStateConsistencyError(
                    f"formal {role} {artifact_role} is invalid"
                )
            _validate_formal_artifact(root, artifact, f"formal {role} {artifact_role}")
        docx = report["docx"]
        pdf = report["pdf"]
        for actual, expected, label in (
            (docx.get("openxml_validation_errors"), 0, "OpenXML errors"),
            (
                docx.get("docx_toolkit_business_validation"),
                "passed",
                "business validation",
            ),
            (docx.get("absolute_local_user_path_count"), 0, "absolute user paths"),
            (docx.get("embedded_image_count"), 0, "embedded image count"),
            (pdf.get("page_size"), "A4", "PDF page size"),
            (pdf.get("word_rendered"), True, "Word render status"),
            (pdf.get("all_pages_visual_QA"), True, "all-page QA status"),
        ):
            _equal(actual, expected, f"formal {role} {label}")
        page_count = pdf.get("page_count")
        if not isinstance(page_count, int) or page_count <= 0:
            raise CurrentStateConsistencyError(
                f"formal {role} PDF page count is invalid"
            )
        rendered_versions[role] = str(report["rendered_delivery_version"])

    closeout = reports.get("closeout_learning_report")
    if not isinstance(closeout, Mapping):
        raise CurrentStateConsistencyError("formal closeout report is invalid")
    subpointer = closeout.get("subpointer")
    if not isinstance(subpointer, Mapping):
        raise CurrentStateConsistencyError("formal closeout subpointer is invalid")
    subpointer_path = _workspace_path(
        root, subpointer.get("path"), "formal closeout subpointer"
    )
    _equal(
        _sha256(subpointer_path),
        subpointer.get("sha256"),
        "formal closeout subpointer SHA-256",
    )
    closeout_pointer = _load_json(subpointer_path)
    _equal(
        closeout.get("current_version"),
        closeout_pointer.get("current_report_version"),
        "formal closeout version",
    )
    for formal_key, subpointer_key in (
        ("docx", "docx"),
        ("pdf", "pdf"),
        ("validation_record", "validation_record"),
    ):
        formal_artifact = closeout.get(formal_key)
        pointer_artifact = closeout_pointer.get("artifacts", {}).get(subpointer_key)
        if not isinstance(formal_artifact, Mapping) or not isinstance(
            pointer_artifact, Mapping
        ):
            raise CurrentStateConsistencyError(
                f"formal closeout {formal_key} is incomplete"
            )
        _equal(
            formal_artifact.get("path"),
            pointer_artifact.get("path"),
            f"formal closeout {formal_key} path",
        )
        _equal(
            formal_artifact.get("sha256"),
            pointer_artifact.get("sha256"),
            f"formal closeout {formal_key} SHA-256",
        )
        _validate_formal_artifact(
            root, formal_artifact, f"formal closeout {formal_key}"
        )

    research_gate = _research_gate_view(research_state)
    scientific = pointer.get("authoritative_scientific_status", {})
    _equal(
        scientific.get("corrected_endpoint_model_ready_development_families"),
        research_gate.get("corrected_endpoint_model_ready_development_families"),
        "formal pointer model-ready family count",
    )
    _equal(
        scientific.get("interval_internal_holdout_families"),
        research_gate.get("interval_internal_holdout_families"),
        "formal pointer holdout family count",
    )
    expected_v2_results = (
        research_state.get("execution_status")
        == "a72r2_rwth_holdout_score_complete"
    )
    _equal(
        scientific.get("V2_model_or_strong_baseline_results_exist"),
        expected_v2_results,
        "formal pointer V2 result boundary",
    )
    _equal(
        scientific.get("JCR_Q1_readiness"),
        "not_reached",
        "formal pointer Q1 boundary",
    )

    boundary = pointer.get("evidence_boundary", {})
    for key in (
        "opening_and_midterm_are_contemporaneous_submissions",
        "A34_intermediate_progress_is_scientific_result",
        "V1_historical_results_are_current_V2_performance",
        "Tongji_is_external_blinded_or_independent_validation",
        "document_validation_increases_scientific_evidence",
    ):
        _equal(boundary.get(key), False, f"formal report evidence boundary {key}")

    pointer_hash = _sha256(pointer_path)
    status_fragment = (
        "current_formal_reports_pointer = CURRENT_FORMAL_REPORTS_POINTER.json_"
        f"sha256_{pointer_hash}"
    )
    separate_pointer_mode = (
        research_state.get("effective_protocol_id") == A35R1_PROTOCOL_ID
    )
    if not separate_pointer_mode and status_fragment not in current_status_text:
        raise CurrentStateConsistencyError(
            "CURRENT_STATUS does not bind the current formal-report pointer hash"
        )
    for required in (
        "R4R1_retrospective_noncontemporaneous",
        "LifeTwin_科研项目开题报告_回顾性重建稿_R4R1_20260824.docx",
        "LifeTwin_科研项目中期报告_回顾性重建稿_R4R1_20260824.docx",
    ):
        if not separate_pointer_mode and required not in current_status_text:
            raise CurrentStateConsistencyError(
                f"CURRENT_STATUS missing formal-report fragment: {required}"
            )
    return {
        "pointer_sha256": pointer_hash,
        "rendered_versions": rendered_versions,
        "closeout_version": closeout.get("current_version"),
        "scientific_evidence_increased": False,
    }


def _validate_a35r1_current_state(
    root: Path,
    protocol: Mapping[str, Any],
) -> dict[str, Any]:
    """Validate the committed A35R1 activation and its compact current views."""

    for field, hash_field in (
        ("receipt", "receipt_sha256"),
        ("effective_manifest", "effective_manifest_sha256"),
        ("implementation_lock", "implementation_lock_sha256"),
    ):
        target = root / PROTOCOLS / str(protocol.get(field, ""))
        _equal(_sha256(target), protocol.get(hash_field), f"protocol {field} hash")

    protocol_id = protocol.get("effective_protocol_id")
    chain = protocol.get("effective_protocol_chain_sha256")
    manifest = _load_json(root / PROTOCOLS / str(protocol["effective_manifest"]))
    _equal(manifest.get("protocol_id"), protocol_id, "effective manifest protocol")
    _equal(
        manifest.get("effective_protocol_chain_sha256"),
        chain,
        "effective manifest chain",
    )

    commit_pointer_path = root / OUTPUTS / "CURRENT_STATE_TRANSACTION_POINTER.json"
    commit = _load_json(commit_pointer_path)
    _equal(commit.get("commit_status"), "committed", "activation commit status")
    _equal(commit.get("protocol_id"), protocol_id, "activation protocol id")
    _equal(commit.get("effective_protocol_chain_sha256"), chain, "activation chain")
    _equal(
        commit.get("activation_commit_token"),
        protocol.get("activation_commit_token"),
        "activation commit token",
    )
    _equal(commit.get("commit_pointer_written_last"), True, "commit-last marker")
    lock_path = root / str(commit.get("activation_lock_path", ""))
    if lock_path.exists():
        raise CurrentStateConsistencyError("A35R1 activation lock still exists")

    transaction_path = root / OUTPUTS / str(commit.get("transaction_manifest", ""))
    _equal(
        _sha256(transaction_path),
        commit.get("transaction_manifest_sha256"),
        "A35R1 transaction manifest hash",
    )
    transaction = _load_json(transaction_path)
    for actual, expected, label in (
        (transaction.get("protocol_id"), protocol_id, "transaction protocol"),
        (
            transaction.get("effective_protocol_chain_sha256"),
            chain,
            "transaction chain",
        ),
        (
            transaction.get("activation_commit_token"),
            commit.get("activation_commit_token"),
            "transaction commit token",
        ),
        (
            transaction.get("source_gate_pointer_sha256"),
            commit.get("source_gate_pointer_sha256"),
            "transaction source pointer hash",
        ),
    ):
        _equal(actual, expected, label)

    current_hashes = commit.get("current_files_sha256")
    if not isinstance(current_hashes, Mapping):
        raise CurrentStateConsistencyError("A35R1 current-file hash map is missing")
    _equal(
        transaction.get("current_pointer_candidate_sha256"),
        current_hashes,
        "transaction current-file hash map",
    )
    for relative, expected in current_hashes.items():
        target = _workspace_path(root, relative, "A35R1 current file")
        _equal(_sha256(target), expected, f"A35R1 current file {relative}")

    source_pointer_path = root / OUTPUTS / "SOURCE_GATE_CURRENT_POINTER.json"
    _equal(
        _sha256(source_pointer_path),
        commit.get("source_gate_pointer_sha256"),
        "A35R1 source-gate pointer hash",
    )
    immutable_hashes = transaction.get("immutable_output_sha256")
    if not isinstance(immutable_hashes, Mapping):
        raise CurrentStateConsistencyError("A35R1 immutable-output hash map is missing")
    for relative, expected in immutable_hashes.items():
        target = _workspace_path(root, relative, "A35R1 immutable output")
        _equal(_sha256(target), expected, f"A35R1 immutable output {relative}")

    execution_pointer = _load_json(
        root / OUTPUTS / "EXECUTION_STATUS_CURRENT_POINTER.json"
    )
    research_pointer = _load_json(
        root / OUTPUTS / "CURRENT_RESEARCH_STATE_POINTER.json"
    )
    endpoint_pointer = _load_json(
        root / OUTPUTS / "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json"
    )
    source_pointer = _load_json(source_pointer_path)
    execution = _target_from_pointer(
        root, execution_pointer, OUTPUTS, "current_status_json"
    )
    research = _target_from_pointer(
        root, research_pointer, OUTPUTS, "current_state_json"
    )
    endpoint = _target_from_pointer(
        root, endpoint_pointer, OUTPUTS, "current_status_json"
    )
    source = _target_from_pointer(root, source_pointer, OUTPUTS, "current_status_json")
    for pointer, key in (
        (execution_pointer, "current_status_markdown"),
        (research_pointer, "current_state_markdown"),
        (endpoint_pointer, "current_status_markdown"),
        (source_pointer, "current_status_markdown"),
    ):
        _target_from_pointer(root, pointer, OUTPUTS, key)

    current_status = (root / RESEARCH / "CURRENT_STATUS.md").read_text(
        encoding="utf-8"
    )
    validate_cross_state(
        protocol=protocol,
        execution=execution,
        research=research,
        endpoint=endpoint,
        source=source,
        current_status_text=current_status,
    )
    deliverables = validate_deliverables_pointer(
        root,
        research_state=research,
        current_status_text=current_status,
    )
    formal_reports = validate_formal_reports_pointer(
        root,
        research_state=research,
        current_status_text=current_status,
    )
    gate = _research_gate_view(research)
    return {
        "validation_status": "passed",
        "protocol_id": protocol_id,
        "effective_protocol_chain_sha256": chain,
        "latest_completed_execution": research.get("latest_completed_execution"),
        "in_flight_execution": research.get("in_flight_execution"),
        "corrected_endpoint_model_ready_development_families": gate.get(
            "corrected_endpoint_model_ready_development_families"
        ),
        "interval_internal_holdout_families": gate.get(
            "interval_internal_holdout_families"
        ),
        "scientific_evidence_increased_by_validation": False,
        "current_report_version": deliverables["current_report_version"],
        "current_formal_report_versions": formal_reports["rendered_versions"],
        "activation_lock_present": False,
    }


def validate_current_state(workspace_root: Path) -> dict[str, Any]:
    """Validate target hashes and cross-file status consistency."""

    root = workspace_root.resolve()
    protocol_pointer_path = root / PROTOCOLS / "PROTOCOL_CURRENT_POINTER.json"
    protocol = _load_json(protocol_pointer_path)
    if protocol.get("effective_protocol_id") == A35R1_PROTOCOL_ID:
        return _validate_a35r1_current_state(root, protocol)
    for field, hash_field in (
        ("receipt", "receipt_sha256"),
        ("effective_manifest", "effective_manifest_sha256"),
        ("implementation_lock", "implementation_lock_sha256"),
        ("engineering_validation_receipt", "engineering_validation_receipt_sha256"),
    ):
        target = root / PROTOCOLS / protocol[field]
        _equal(_sha256(target), protocol[hash_field], f"protocol {field} hash")

    a30_directory = OUTPUTS / "stanford_numeric_qc_interval_support_v2_1_a30_a1"
    a30_complete_path = root / a30_directory / "COMPLETE.json"
    a30_manifest_path = root / a30_directory / "manifest.json"
    a30_result_path = (
        root / a30_directory / "stanford_numeric_interval_support_audit.json"
    )
    a30_complete = _load_json(a30_complete_path)
    a30_manifest = _load_json(a30_manifest_path)
    a30_result = _load_json(a30_result_path)
    latest = protocol["latest_completed_execution"]
    a30_reference = latest
    if latest.get("run_id") != "STANFORD_NUMERIC_QC_INTERVAL_SUPPORT_V2_1_A30_A1":
        a30_reference = protocol.get("prior_completed_execution", {})
    _equal(
        a30_reference.get("run_id"),
        "STANFORD_NUMERIC_QC_INTERVAL_SUPPORT_V2_1_A30_A1",
        "A30 historical completed run",
    )
    _equal(
        _sha256(a30_complete_path),
        a30_reference["completion_marker_sha256"],
        "A30 COMPLETE hash",
    )
    _equal(
        _sha256(a30_manifest_path),
        a30_reference["manifest_sha256"],
        "A30 manifest hash",
    )
    _equal(
        _sha256(a30_result_path),
        a30_reference["result_sha256"],
        "A30 result hash",
    )
    _equal(
        a30_complete["manifest_sha256"],
        a30_reference["manifest_sha256"],
        "A30 COMPLETE-to-manifest hash",
    )
    _equal(
        a30_complete["result_sha256"],
        a30_reference["result_sha256"],
        "A30 COMPLETE-to-result hash",
    )
    _equal(
        a30_manifest["result_sha256"],
        a30_reference["result_sha256"],
        "A30 manifest-to-result hash",
    )
    aggregate = a30_result["numeric_interval_support_audit"]["aggregate"]
    for key, expected in {
        "completed_member_count": 181,
        "prefix_release_row_count": 0,
        "endpoint_release_row_count": 181,
        "semantic_QC_pass_member_count": 0,
        "semantic_QC_failure_member_count": 181,
        "scientific_support_gate_status": "failed",
        "measurement_comparability_status": "not_evaluated_blocked",
        "support_qualified_provisional_development_increment": 0,
        "analysis_eligible_comparable_development_increment": 0,
    }.items():
        _equal(aggregate.get(key), expected, f"A30 aggregate {key}")

    a33_directory = OUTPUTS / (
        "stanford_positional_prefix_suffix_firewall_interval_support_v2_1_a33_a1"
    )
    a33_failure_path = root / a33_directory / "FAILED.json"
    a33_closure_path = root / a33_directory / "CLOSURE.md"
    terminal = protocol["latest_terminal_attempt"]
    if terminal.get("run_id") != (
        "STANFORD_POSITIONAL_PREFIX_SUFFIX_FIREWALL_INTERVAL_SUPPORT_V2_1_A33_A1"
    ):
        terminal = protocol.get("prior_terminal_attempt", {})
    _equal(
        terminal.get("run_id"),
        "STANFORD_POSITIONAL_PREFIX_SUFFIX_FIREWALL_INTERVAL_SUPPORT_V2_1_A33_A1",
        "A33 historical terminal run",
    )
    _equal(_sha256(a33_failure_path), terminal["failure_sha256"], "A33 failure hash")
    _equal(_sha256(a33_closure_path), terminal["closure_sha256"], "A33 closure hash")
    a33_failure = _load_json(a33_failure_path)
    _equal(
        a33_failure.get("computation_status"),
        "interrupted_during_restricted_member_processing",
        "A33 terminal computation status",
    )
    _equal(
        a33_failure.get("scientific_gate_status"),
        "not_evaluated",
        "A33 scientific gate boundary",
    )
    _equal(
        a33_failure.get("A33_same_run_id_will_not_be_retried_or_resumed"),
        True,
        "A33 no-retry boundary",
    )
    _equal(
        a33_failure.get("COMPLETE_or_manifest_or_result_created"),
        False,
        "A33 no-result boundary",
    )
    if protocol.get("A34_numeric_access_started") is not True:
        raise CurrentStateConsistencyError("A34 numeric-access state is absent")
    a34_terminal_current = (
        protocol.get("effective_protocol_id") == "LIFETWIN_Q1_V2_1_A34_20260824"
        and protocol.get("latest_terminal_attempt", {}).get("run_id")
        == "STANFORD_POSITIONAL_PREFIX_SUFFIX_FIREWALL_INTERVAL_SUPPORT_V2_1_A34_A1"
        and protocol.get("in_flight_execution") is None
    )
    if a34_terminal_current:
        from lifetwin.experiments.stanford_a34_closeout import (
            validate_a34_closeout_commit,
        )

        validate_a34_closeout_commit(root)
    else:
        a34_in_flight = protocol.get("in_flight_execution", {})
        _equal(
            a34_in_flight.get("run_id"),
            "STANFORD_POSITIONAL_PREFIX_SUFFIX_FIREWALL_INTERVAL_SUPPORT_V2_1_A34_A1",
            "A34 in-flight run id",
        )
        _equal(
            a34_in_flight.get("inprogress_directory_is_result"),
            False,
            "A34 in-progress evidence boundary",
        )
    limitation = protocol.get("known_A34_execution_limitation", {})
    _equal(
        limitation.get("any_sibling_inprogress_directory_is_mechanically_rejected"),
        False,
        "A34 residual-directory guard limitation",
    )
    _equal(
        limitation.get("same_run_id_may_be_reused_after_interruption"),
        False,
        "A34 no-retry policy",
    )

    execution_pointer = _load_json(
        root / OUTPUTS / "EXECUTION_STATUS_CURRENT_POINTER.json"
    )
    research_pointer = _load_json(
        root / OUTPUTS / "CURRENT_RESEARCH_STATE_POINTER.json"
    )
    endpoint_pointer = _load_json(
        root / OUTPUTS / "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json"
    )
    source_pointer = _load_json(root / OUTPUTS / "SOURCE_GATE_CURRENT_POINTER.json")
    execution = _target_from_pointer(
        root, execution_pointer, OUTPUTS, "current_status_json"
    )
    research = _target_from_pointer(
        root, research_pointer, OUTPUTS, "current_state_json"
    )
    endpoint = _target_from_pointer(
        root, endpoint_pointer, OUTPUTS, "current_status_json"
    )
    source = _target_from_pointer(root, source_pointer, OUTPUTS, "current_status_json")
    a32_failure_path = (
        root
        / OUTPUTS
        / (
            "stanford_positional_prefix_suffix_firewall_interval_support_v2_1_"
            "a32_a1/FAILED.json"
        )
    )
    a32_failure = _load_json(a32_failure_path)
    prior_terminal = execution.get("prior_terminal_attempt", {})
    if prior_terminal.get("run_id") != (
        "STANFORD_POSITIONAL_PREFIX_SUFFIX_FIREWALL_INTERVAL_SUPPORT_V2_1_A32_A1"
    ):
        prior_terminal = execution.get("earlier_terminal_attempt", {})
    _equal(
        _sha256(a32_failure_path),
        prior_terminal.get("failure_sha256"),
        "A32 prior failure hash",
    )
    _equal(
        a32_failure.get("computation_status"),
        "failed_before_main",
        "A32 failure computation status",
    )
    _equal(
        a32_failure.get("Stanford_archive_or_member_bytes_read_by_A32_attempt"),
        False,
        "A32 pre-access failure boundary",
    )
    for pointer, key in (
        (execution_pointer, "current_status_markdown"),
        (research_pointer, "current_state_markdown"),
        (endpoint_pointer, "current_status_markdown"),
        (source_pointer, "current_status_markdown"),
    ):
        _target_from_pointer(root, pointer, OUTPUTS, key)

    current_status = (root / RESEARCH / "CURRENT_STATUS.md").read_text(encoding="utf-8")
    validate_cross_state(
        protocol=protocol,
        execution=execution,
        research=research,
        endpoint=endpoint,
        source=source,
        current_status_text=current_status,
    )
    deliverables = validate_deliverables_pointer(
        root,
        research_state=research,
        current_status_text=current_status,
    )
    formal_reports = validate_formal_reports_pointer(
        root,
        research_state=research,
        current_status_text=current_status,
    )
    return {
        "validation_status": "passed",
        "protocol_id": protocol["effective_protocol_id"],
        "effective_protocol_chain_sha256": protocol["effective_protocol_chain_sha256"],
        "latest_completed_execution": protocol["latest_completed_execution"]["run_id"],
        "in_flight_execution": _optional_run_id(protocol.get("in_flight_execution")),
        "corrected_endpoint_model_ready_development_families": _research_gate_view(
            research
        )["corrected_endpoint_model_ready_development_families"],
        "interval_internal_holdout_families": _research_gate_view(research)[
            "interval_internal_holdout_families"
        ],
        "scientific_evidence_increased_by_validation": False,
        "current_report_version": deliverables["current_report_version"],
        "current_formal_report_versions": formal_reports["rendered_versions"],
    }
