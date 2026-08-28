"""A47R13 serializes numerical NA diagnostics without emitting JSON infinities."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from lifetwin.experiments import a47r9_source_within_censor_aware_runner as r9
from lifetwin.experiments.a47r11_source_within_censor_aware_runner import _load_rows_strict


PROJECT_ROOT = r9.PROJECT_ROOT
PROTOCOL_PATH = PROJECT_ROOT / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A47R13_SOURCE_WITHIN_CENSOR_AWARE_DIAGNOSTIC_20260826.json"
PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A47R13_20260826"
RUN_ID = "A47R13_SOURCE_WITHIN_CENSOR_AWARE_DIAGNOSTIC_A1_20260826"
_ORIGINAL_RUN_SOURCE_MODEL = r9._run_source_model
_ORIGINAL_JSON_DUMPS = json.dumps


class A47R13ContractError(ValueError):
    pass


def _json_safe(value: Any) -> Any:
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    if isinstance(value, tuple):
        return [_json_safe(item) for item in value]
    return value


def _safe_json_dumps(value: Any, *args: Any, **kwargs: Any) -> str:
    return _ORIGINAL_JSON_DUMPS(_json_safe(value), *args, **kwargs)


def _run_source_model_isolated(source: str, kind: str, rows: list[r9.base.Row]) -> dict[str, Any]:
    try:
        return _ORIGINAL_RUN_SOURCE_MODEL(source, kind, rows)
    except (ValueError, FloatingPointError, r9.base.A47R7ContractError) as exc:
        return {"status": "NA", "failure_reason": f"{type(exc).__name__}: {exc}", "oof_rows": [], "oof_row_count": 0, "current_state_unchanged": True}


def _validate_runtime_bindings(protocol: dict[str, Any]) -> None:
    if protocol.get("execution", {}).get("execution_authorized") is not True:
        raise A47R13ContractError("A47R13 execution is not authorized")
    bindings = protocol.get("implementation_bindings", {})
    receipt_path = PROJECT_ROOT / str(bindings.get("receipt_path", ""))
    if not receipt_path.is_file():
        raise A47R13ContractError("A47R13 receipt missing")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    if receipt.get("protocol_id") != protocol.get("protocol_id") or receipt.get("protocol_sha256") != r9.base._sha256(PROTOCOL_PATH):
        raise A47R13ContractError("A47R13 receipt protocol mismatch")
    for key, relative in (("runner_sha256", bindings.get("runner_path")), ("test_sha256", bindings.get("test_path")), ("environment_sha256", bindings.get("environment_path"))):
        path = PROJECT_ROOT / str(relative)
        if not path.is_file() or r9.base._sha256(path) != str(bindings.get(key)):
            raise A47R13ContractError(f"A47R13 binding drift: {path}")
    for relative, expected in dict(bindings.get("dependency_sha256", {})).items():
        path = PROJECT_ROOT / relative
        if not path.is_file() or r9.base._sha256(path) != str(expected):
            raise A47R13ContractError(f"A47R13 dependency drift: {path}")


def run(output_dir: Path | None = None) -> dict[str, Any]:
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    _validate_runtime_bindings(protocol)
    output_dir = output_dir or PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/a47r13_source_within_censor_aware_diagnostic_a1"
    if output_dir.exists() and any(output_dir.iterdir()):
        raise A47R13ContractError(f"refusing to overwrite output: {output_dir}")
    old = (r9.PROTOCOL_PATH, r9.PROTOCOL_ID, r9.RUN_ID, r9._load_rows_short_prefix_exclusion, r9._run_source_model, r9.json.dumps)
    r9.PROTOCOL_PATH, r9.PROTOCOL_ID, r9.RUN_ID = PROTOCOL_PATH, PROTOCOL_ID, RUN_ID
    r9._load_rows_short_prefix_exclusion = _load_rows_strict
    r9._run_source_model = _run_source_model_isolated
    r9.json.dumps = _safe_json_dumps
    try:
        return r9.run(output_dir)
    finally:
        r9.PROTOCOL_PATH, r9.PROTOCOL_ID, r9.RUN_ID, r9._load_rows_short_prefix_exclusion, r9._run_source_model, r9.json.dumps = old


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
