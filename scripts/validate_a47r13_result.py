"""Independent finite-metric and identity audit for the completed A47R13 payload.

This validator is deliberately read-only. It does not reinterpret the diagnostic as
model-ready evidence; it only checks that a completed source-within result has either
finite critical metrics or an explicit, structured NA reason. JSON null is not
silently accepted for a critical metric.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_AGGREGATE = ROOT / "research/early_cycle_shift/q1_v2_outputs/a47r13_source_within_censor_aware_diagnostic_a1/aggregate_source_within_censor_aware.json"
EXPECTED_SOURCES = (
    "MATR_A123_FASTCHARGE",
    "UCONN_ISU_ILCC_AGING",
    "MICHIGAN_BATTERY_LAB_NMC",
)
EXPECTED_MODELS = ("lognormal", "weibull")


class A47R13ResultError(ValueError):
    """Raised when a critical result field is absent, non-finite, or misbound."""


def _finite(value: Any, path: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise A47R13ResultError(f"{path}: expected finite number, got {value!r}")
    number = float(value)
    if not math.isfinite(number):
        raise A47R13ResultError(f"{path}: nonfinite number")
    return number


def _text(value: Any, path: str) -> str:
    if not isinstance(value, str) or not value:
        raise A47R13ResultError(f"{path}: expected non-empty string")
    return value


def _validate_na(model: dict[str, Any], path: str) -> dict[str, Any]:
    if model.get("status") != "NA":
        raise A47R13ResultError(f"{path}.status: expected NA")
    reason = _text(model.get("failure_reason"), f"{path}.failure_reason")
    if model.get("model_nll") is not None or model.get("baseline_nll") is not None or model.get("delta_nll_model_minus_baseline") is not None:
        raise A47R13ResultError(f"{path}: NA model has a critical metric")
    rows = model.get("oof_rows")
    if rows != []:
        raise A47R13ResultError(f"{path}.oof_rows: NA model must have no OOF rows")
    return {"status": "NA", "failure_reason": reason, "oof_row_count": 0}


def _validate_complete(model: dict[str, Any], path: str, source: str) -> dict[str, Any]:
    if model.get("status") != "complete":
        raise A47R13ResultError(f"{path}.status: expected complete or NA")
    model_nll = _finite(model.get("model_nll"), f"{path}.model_nll")
    baseline_nll = _finite(model.get("baseline_nll"), f"{path}.baseline_nll")
    delta = _finite(model.get("delta_nll_model_minus_baseline"), f"{path}.delta_nll_model_minus_baseline")
    if abs(delta - (model_nll - baseline_nll)) > 1e-10:
        raise A47R13ResultError(f"{path}.delta_nll_model_minus_baseline: not paired difference")
    rows = model.get("oof_rows")
    if not isinstance(rows, list) or not rows:
        raise A47R13ResultError(f"{path}.oof_rows: expected non-empty list")
    declared_count = model.get("oof_row_count")
    if declared_count != len(rows):
        raise A47R13ResultError(f"{path}.oof_row_count: {declared_count!r} != {len(rows)}")
    for index, row in enumerate(rows):
        row_path = f"{path}.oof_rows[{index}]"
        if not isinstance(row, dict):
            raise A47R13ResultError(f"{row_path}: expected object")
        if row.get("source_family_id") != source:
            raise A47R13ResultError(f"{row_path}.source_family_id: identity mismatch")
        _text(row.get("anonymous_cell_key"), f"{row_path}.anonymous_cell_key")
        _finite(row.get("model_log_probability"), f"{row_path}.model_log_probability")
        _finite(row.get("baseline_log_probability"), f"{row_path}.baseline_log_probability")
        _text(row.get("imputer_parameter_sha256"), f"{row_path}.imputer_parameter_sha256")
    folds = model.get("folds")
    if not isinstance(folds, list) or not folds:
        raise A47R13ResultError(f"{path}.folds: missing")
    for fold_index, fold in enumerate(folds):
        fold_path = f"{path}.folds[{fold_index}]"
        if not isinstance(fold, dict):
            raise A47R13ResultError(f"{fold_path}: expected object")
        if fold.get("failure_reason") is not None:
            raise A47R13ResultError(f"{fold_path}.failure_reason: complete model has failure")
        for role in ("model", "baseline"):
            fit = fold.get(role)
            role_path = f"{fold_path}.{role}"
            if not isinstance(fit, dict):
                raise A47R13ResultError(f"{role_path}: missing")
            _finite(fit.get("selected_penalty"), f"{role_path}.selected_penalty")
            scores = fit.get("inner_nll_by_penalty")
            if not isinstance(scores, dict) or not scores:
                raise A47R13ResultError(f"{role_path}.inner_nll_by_penalty: missing")
            for penalty, score in scores.items():
                _finite(score, f"{role_path}.inner_nll_by_penalty[{penalty!r}]")
            if fit.get("fit_ok") is not True:
                raise A47R13ResultError(f"{role_path}.fit_ok: expected true")
            diagnostics = fit.get("fit_diagnostics", {})
            starts = diagnostics.get("initializations") if isinstance(diagnostics, dict) else None
            if not isinstance(starts, list) or not starts:
                raise A47R13ResultError(f"{role_path}.fit_diagnostics.initializations: missing")
            for start_index, start in enumerate(starts):
                start_path = f"{role_path}.fit_diagnostics.initializations[{start_index}]"
                if not isinstance(start, dict):
                    raise A47R13ResultError(f"{start_path}: expected object")
                if start.get("failure_reason") not in (None, ""):
                    raise A47R13ResultError(f"{start_path}.failure_reason: {start['failure_reason']!r}")
                _finite(start.get("objective"), f"{start_path}.objective")
                _finite(start.get("gradient_norm"), f"{start_path}.gradient_norm")
    return {
        "status": "complete",
        "oof_row_count": len(rows),
        "model_nll": model_nll,
        "baseline_nll": baseline_nll,
        "delta_nll": delta,
    }


def validate_aggregate(path: Path = DEFAULT_AGGREGATE) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    sources = payload.get("sources")
    if not isinstance(sources, dict) or tuple(sources) != EXPECTED_SOURCES:
        raise A47R13ResultError(f"sources: expected {EXPECTED_SOURCES}, got {tuple(sources or {})}")
    if payload.get("scientific_evidence_increment") != 0 or payload.get("model_ready_increment") != 0 or payload.get("holdout_accessed") is not False:
        raise A47R13ResultError("result boundary fields are not zero/no-holdout")
    summary: dict[str, Any] = {"aggregate": str(path), "sources": {}, "critical_null_count": 0}
    for source in EXPECTED_SOURCES:
        item = sources[source]
        if item.get("source_family_id") != source:
            raise A47R13ResultError(f"sources[{source}].source_family_id: mismatch")
        for key in ("n_at_risk", "n_interval_events", "n_right_censored"):
            if not isinstance(item.get(key), int) or item[key] < 0:
                raise A47R13ResultError(f"sources[{source}].{key}: invalid count")
        if item["n_at_risk"] != item["n_interval_events"] + item["n_right_censored"]:
            raise A47R13ResultError(f"sources[{source}]: flow not conserved")
        models = item.get("models")
        if not isinstance(models, dict) or tuple(models) != EXPECTED_MODELS:
            raise A47R13ResultError(f"sources[{source}].models: expected {EXPECTED_MODELS}")
        model_summary: dict[str, Any] = {}
        for kind in EXPECTED_MODELS:
            model = models[kind]
            model_path = f"sources[{source}].models[{kind!r}]"
            if model.get("status") == "NA":
                model_summary[kind] = _validate_na(model, model_path)
            else:
                model_summary[kind] = _validate_complete(model, model_path, source)
        summary["sources"][source] = {
            "n_at_risk": item["n_at_risk"],
            "n_interval_events": item["n_interval_events"],
            "n_right_censored": item["n_right_censored"],
            "models": model_summary,
        }
    return summary


def audit_aggregate(path: Path = DEFAULT_AGGREGATE) -> dict[str, Any]:
    """Return a machine-readable audit outcome without hiding contract failures."""

    payload = json.loads(path.read_text(encoding="utf-8"))
    null_paths: list[str] = []

    def collect_critical_nulls(value: Any, current_path: str) -> None:
        if isinstance(value, dict):
            for key, item in value.items():
                child = f"{current_path}.{key}" if current_path else key
                if key == "inner_nll_by_penalty" and isinstance(item, dict):
                    for penalty, score in item.items():
                        if score is None:
                            null_paths.append(f"{child}[{penalty!r}]")
                collect_critical_nulls(item, child)
        elif isinstance(value, list):
            for index, item in enumerate(value):
                collect_critical_nulls(item, f"{current_path}[{index}]")

    collect_critical_nulls(payload, "")
    try:
        summary = validate_aggregate(path)
    except A47R13ResultError as exc:
        return {
            "audit_status": "failed_contract",
            "aggregate": str(path),
            "error_type": type(exc).__name__,
            "error": str(exc),
            "critical_null_paths": null_paths,
            "scientific_evidence_increment": 0,
            "current_state_unchanged": True,
        }
    return {
        "audit_status": "passed",
        "scientific_evidence_increment": 0,
        "current_state_unchanged": True,
        **summary,
    }


if __name__ == "__main__":
    print(json.dumps(audit_aggregate(), indent=2, ensure_ascii=False))
