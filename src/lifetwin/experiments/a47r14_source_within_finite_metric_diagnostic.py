"""A47R14 finite-metric and strict-identity source-within diagnostic.

This is a post-result forward correction of A47R13.  It is intentionally non-current:
the run may produce source-specific diagnostics, but it cannot change the A44R2 state
or create LODO, holdout, or model-ready evidence.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from lifetwin.experiments import a47r9_source_within_censor_aware_runner as r9
from lifetwin.experiments.a47r11_source_within_censor_aware_runner import _load_rows_strict


PROJECT_ROOT = r9.PROJECT_ROOT
PROTOCOL_PATH = PROJECT_ROOT / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A47R14_SOURCE_WITHIN_FINITE_METRIC_DIAGNOSTIC_20260826.json"
PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A47R14_20260826"
RUN_ID = "A47R14_SOURCE_WITHIN_FINITE_METRIC_DIAGNOSTIC_A1_20260826"
_ORIGINAL_RUN_SOURCE_MODEL = r9._run_source_model


class A47R14ContractError(ValueError):
    pass


_CRITICAL_SCALAR_KEYS = {
    "selected_penalty",
    "model_nll",
    "baseline_nll",
    "delta_nll_model_minus_baseline",
    "objective",
    "gradient_norm",
    "model_log_probability",
    "baseline_log_probability",
}


def _finite_metric_paths(value: Any, path: str = "") -> list[str]:
    """Return every malformed value on the frozen critical-metric paths.

    A critical field must be a finite JSON number (never Boolean, string, mapping,
    or null).  This check is intentionally stricter than JSON serialization: a
    value that becomes ``null`` is a contract failure, not a missing observation.
    """

    paths: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            child = f"{path}.{key}" if path else key
            if key in _CRITICAL_SCALAR_KEYS:
                if isinstance(item, bool) or not isinstance(item, (int, float)):
                    paths.append(child)
                elif not math.isfinite(float(item)):
                    paths.append(child)
            if key == "inner_nll_by_penalty":
                if not isinstance(item, dict):
                    paths.append(child)
                else:
                    for penalty, score in item.items():
                        score_path = f"{child}[{penalty!r}]"
                        if isinstance(score, bool) or not isinstance(score, (int, float)):
                            paths.append(score_path)
                        elif not math.isfinite(float(score)):
                            paths.append(score_path)
            paths.extend(_finite_metric_paths(item, child))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            paths.extend(_finite_metric_paths(item, f"{path}[{index}]"))
    return list(dict.fromkeys(paths))


def _missing_critical_metric_paths(result: Any) -> list[str]:
    """Return required critical paths absent from a nominally complete result."""

    if not isinstance(result, dict):
        return ["result"]
    missing: list[str] = []
    for key in ("model_nll", "baseline_nll", "delta_nll_model_minus_baseline"):
        if key not in result:
            missing.append(key)
    folds = result.get("folds")
    if not isinstance(folds, list) or not folds:
        missing.append("folds")
    else:
        for index, fold in enumerate(folds):
            fold_path = f"folds[{index}]"
            if not isinstance(fold, dict):
                missing.append(fold_path)
                continue
            for role in ("model", "baseline"):
                role_path = f"{fold_path}.{role}"
                fit = fold.get(role)
                if not isinstance(fit, dict):
                    missing.append(role_path)
                    continue
                for key in ("selected_penalty", "inner_nll_by_penalty", "fit_diagnostics"):
                    if key not in fit:
                        missing.append(f"{role_path}.{key}")
                scores = fit.get("inner_nll_by_penalty")
                if isinstance(scores, dict) and not scores:
                    missing.append(f"{role_path}.inner_nll_by_penalty")
                diagnostics = fit.get("fit_diagnostics")
                starts = diagnostics.get("initializations") if isinstance(diagnostics, dict) else None
                if not isinstance(starts, list) or not starts:
                    missing.append(f"{role_path}.fit_diagnostics.initializations")
                else:
                    for start_index, start in enumerate(starts):
                        if not isinstance(start, dict):
                            missing.append(f"{role_path}.fit_diagnostics.initializations[{start_index}]")
                            continue
                        for key in ("objective", "gradient_norm"):
                            if key not in start:
                                missing.append(
                                    f"{role_path}.fit_diagnostics.initializations[{start_index}].{key}"
                                )
    oof_rows = result.get("oof_rows")
    if not isinstance(oof_rows, list) or not oof_rows:
        missing.append("oof_rows")
    else:
        for index, row in enumerate(oof_rows):
            if not isinstance(row, dict):
                missing.append(f"oof_rows[{index}]")
                continue
            for key in ("model_log_probability", "baseline_log_probability"):
                if key not in row:
                    missing.append(f"oof_rows[{index}].{key}")
    return missing


def _validate_strict_rows(source: str, rows: list[r9.base.Row]) -> None:
    seen: set[str] = set()
    for index, row in enumerate(rows):
        if row.source != source or not isinstance(row.source, str) or not row.source:
            raise A47R14ContractError(f"row {index} has source identity mismatch")
        if not isinstance(row.cell, str) or not row.cell:
            raise A47R14ContractError(f"row {index} has missing cell identity")
        if row.cell in seen:
            raise A47R14ContractError(f"duplicate cell identity: {row.cell}")
        seen.add(row.cell)


def _validate_raw_source_ids(prefix_path: Path, endpoint_path: Path, source: str) -> None:
    """Require source identity on the raw records before R11 can normalize it."""

    for path in (prefix_path, endpoint_path):
        for index, record in enumerate(r9.base._iter_json_objects(path)):
            identity = record.get("source_family_id")
            if not isinstance(identity, str) or not identity or identity != source:
                raise A47R14ContractError(
                    f"{path.name}[{index}] source_family_id must equal bound source"
                )


def _run_source_model_checked(source: str, kind: str, rows: list[r9.base.Row]) -> dict[str, Any]:
    try:
        result = _ORIGINAL_RUN_SOURCE_MODEL(source, kind, rows)
    except (ValueError, FloatingPointError, r9.base.A47R7ContractError) as exc:
        return {
            "status": "NA",
            "failure_stage": "source_model_execution",
            "metric_path": "source_model_execution",
            "nonfinite_reason": "predeclared_model_contract_exception",
            "failure_reason": f"{type(exc).__name__}: {exc}",
            "oof_rows": [],
            "oof_row_count": 0,
            "current_state_unchanged": True,
        }
    if isinstance(result, dict) and result.get("status") == "NA":
        bad_paths = _finite_metric_paths(result)
        return {
            "status": "NA",
            "failure_stage": "source_model_execution",
            "metric_path": bad_paths[0] if bad_paths else "source_model_execution",
            "nonfinite_reason": "predeclared_model_failure" if not bad_paths else "null_or_nonfinite_critical_metric",
            "failure_reason": str(result.get("failure_reason") or "source model returned NA"),
            "critical_metric_paths": bad_paths,
            "oof_rows": [],
            "oof_row_count": 0,
            "current_state_unchanged": True,
        }
    bad_paths = _finite_metric_paths(result)
    missing_paths = _missing_critical_metric_paths(result)
    if bad_paths or missing_paths:
        critical_paths = bad_paths + missing_paths
        first = critical_paths[0]
        return {
            "status": "NA",
            "failure_stage": "metric_validation_before_serialization",
            "metric_path": first,
            "nonfinite_reason": "null_or_nonfinite_or_missing_critical_metric",
            "failure_reason": f"critical metric is not finite: {first}",
            "critical_metric_paths": critical_paths,
            "oof_rows": [],
            "oof_row_count": 0,
            "current_state_unchanged": True,
        }
    if not isinstance(result, dict) or result.get("status") not in {"complete", "NA"}:
        raise A47R14ContractError(f"unexpected source-model status for {source}/{kind}")
    if result.get("status") == "NA" and not result.get("failure_reason"):
        raise A47R14ContractError(f"NA source-model lacks failure reason: {source}/{kind}")
    return result


def _load_rows_strict_source(prefix_path: Path, endpoint_path: Path, source: str):
    _validate_raw_source_ids(prefix_path, endpoint_path, source)
    rows, exclusions = _load_rows_strict(prefix_path, endpoint_path, source)
    _validate_strict_rows(source, rows)
    return rows, exclusions


def _validate_runtime_bindings(protocol: dict[str, Any]) -> None:
    if protocol.get("execution", {}).get("execution_authorized") is not True:
        raise A47R14ContractError("A47R14 execution is not authorized")
    bindings = protocol.get("implementation_bindings", {})
    receipt_path = PROJECT_ROOT / str(bindings.get("receipt_path", ""))
    if not receipt_path.is_file():
        raise A47R14ContractError("A47R14 receipt missing")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    if receipt.get("protocol_id") != protocol.get("protocol_id") or receipt.get("protocol_sha256") != r9.base._sha256(PROTOCOL_PATH):
        raise A47R14ContractError("A47R14 receipt protocol mismatch")
    for key, relative in (
        ("runner_sha256", bindings.get("runner_path")),
        ("test_sha256", bindings.get("test_path")),
        ("environment_sha256", bindings.get("environment_path")),
    ):
        path = PROJECT_ROOT / str(relative)
        if not path.is_file() or r9.base._sha256(path) != str(bindings.get(key)):
            raise A47R14ContractError(f"A47R14 binding drift: {path}")
    for relative, expected in dict(bindings.get("dependency_sha256", {})).items():
        path = PROJECT_ROOT / relative
        if not path.is_file() or r9.base._sha256(path) != str(expected):
            raise A47R14ContractError(f"A47R14 dependency drift: {path}")
    for source, item in dict(protocol.get("exact_input_bindings", {})).items():
        for path_key, hash_key in (("prefix_path", "prefix_sha256"), ("endpoint_path", "endpoint_sha256")):
            path = PROJECT_ROOT / str(item[path_key])
            if not path.is_file() or r9.base._sha256(path) != str(item[hash_key]):
                raise A47R14ContractError(f"A47R14 input drift: {source}/{path_key}")


def run(output_dir: Path | None = None) -> dict[str, Any]:
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    _validate_runtime_bindings(protocol)
    output_dir = output_dir or PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/a47r14_source_within_finite_metric_diagnostic_a1"
    if output_dir.exists() and any(output_dir.iterdir()):
        raise A47R14ContractError(f"refusing to overwrite output: {output_dir}")
    old = (
        r9.PROTOCOL_PATH,
        r9.PROTOCOL_ID,
        r9.RUN_ID,
        r9._load_rows_short_prefix_exclusion,
        r9._run_source_model,
    )
    r9.PROTOCOL_PATH, r9.PROTOCOL_ID, r9.RUN_ID = PROTOCOL_PATH, PROTOCOL_ID, RUN_ID
    r9._load_rows_short_prefix_exclusion = _load_rows_strict_source
    r9._run_source_model = _run_source_model_checked
    try:
        return r9.run(output_dir)
    finally:
        r9.PROTOCOL_PATH, r9.PROTOCOL_ID, r9.RUN_ID, r9._load_rows_short_prefix_exclusion, r9._run_source_model = old


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
