"""A47R11 strict input contract and source-by-model failure isolation.

A47R10 is preserved as a failed run.  This version does not change the
likelihood; it prevents malformed endpoint booleans/identities from being
silently excluded and records a predeclared numerical NA per source/model.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from lifetwin.experiments import a47r9_source_within_censor_aware_runner as r9


PROJECT_ROOT = r9.PROJECT_ROOT
PROTOCOL_PATH = PROJECT_ROOT / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A47R11_SOURCE_WITHIN_CENSOR_AWARE_DIAGNOSTIC_20260826.json"
PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A47R11_20260826"
RUN_ID = "A47R11_SOURCE_WITHIN_CENSOR_AWARE_DIAGNOSTIC_A1_20260826"


class A47R11ContractError(ValueError):
    pass


def _load_rows_strict(prefix_path: Path, endpoint_path: Path, source: str):
    prefix_records: dict[str, dict[str, Any]] = {}
    for record in r9.base._iter_json_objects(prefix_path):
        cell = record.get("anonymous_cell_key")
        if not isinstance(cell, str) or not cell or cell in prefix_records:
            raise A47R11ContractError("prefix identity missing, invalid, or duplicated")
        if record.get("source_family_id") not in (None, source):
            raise A47R11ContractError("prefix source_family_id mismatch")
        observations = record.get("prefix_observations")
        if not isinstance(observations, list):
            raise A47R11ContractError("prefix observations must be a list")
        prefix_records[cell] = record

    primary: dict[str, dict[str, Any]] = {}
    non_primary = 0
    for record in r9.base._iter_json_objects(endpoint_path):
        if record.get("endpoint_variant_id") != "primary_80":
            non_primary += 1
            continue
        cell = record.get("anonymous_cell_key")
        if not isinstance(cell, str) or not cell or cell in primary:
            raise A47R11ContractError("primary endpoint identity missing, invalid, or duplicated")
        if record.get("source_family_id") not in (None, source):
            raise A47R11ContractError("endpoint source_family_id mismatch")
        if not isinstance(record.get("at_risk"), bool) or not isinstance(record.get("event_observed"), bool):
            raise A47R11ContractError("at_risk and event_observed must be JSON booleans")
        primary[cell] = record

    if set(primary) != set(prefix_records):
        raise A47R11ContractError("prefix and primary endpoint identities are not an exact set match")

    exclusions = {"prefix_short_nonrisk_candidate": 0, "prefix_reference_missing_nonrisk_candidate": 0, "non_primary_variant": non_primary, "not_at_risk": 0, "retained_partial_feature_rows": 0}
    rows: list[r9.base.Row] = []
    for cell, record in primary.items():
        if record["at_risk"] is not True:
            exclusions["not_at_risk"] += 1
            prefix = prefix_records[cell]
            if len(prefix["prefix_observations"]) < 10:
                exclusions["prefix_short_nonrisk_candidate"] += 1
            elif prefix.get("reference_capacity_Ah") is None:
                exclusions["prefix_reference_missing_nonrisk_candidate"] += 1
            continue
        prefix = prefix_records[cell]
        if len(prefix["prefix_observations"]) < 10:
            raise A47R11ContractError("primary at-risk endpoint has short prefix")
        try:
            _, values = r9.base._feature_record(prefix, source)
        except Exception as exc:
            raise A47R11ContractError("primary at-risk feature contract failed") from exc
        if any(value is None for value in values.values()):
            exclusions["retained_partial_feature_rows"] += 1
        entry = r9.base._finite_number(record.get("entry_remaining_coordinate"), name="entry_remaining_coordinate")
        if record["event_observed"]:
            left = r9.base._finite_number(record.get("left_bound_coordinate"), name="left_bound_coordinate") - r9.base.LANDMARK
            right = r9.base._finite_number(record.get("right_bound_coordinate"), name="right_bound_coordinate") - r9.base.LANDMARK
            if not entry <= left < right or left <= 0.0:
                raise A47R11ContractError("event endpoint ordering is invalid")
            rows.append(r9.base.Row(source, cell, tuple(float("nan") if value is None else float(value) for value in values.values()), entry, left, right, None, True))
        else:
            censor = r9.base._finite_number(record.get("right_censor_bound"), name="right_censor_bound") - r9.base.LANDMARK
            if censor <= 0.0 or censor < entry:
                raise A47R11ContractError("right-censor endpoint ordering is invalid")
            rows.append(r9.base.Row(source, cell, tuple(float("nan") if value is None else float(value) for value in values.values()), entry, None, None, censor, False))
    if not rows:
        raise A47R11ContractError(f"{source} produced no primary at-risk rows")
    return rows, exclusions


def _run_source_model_isolated(source: str, kind: str, rows: list[r9.base.Row]) -> dict[str, Any]:
    try:
        return r9._run_source_model(source, kind, rows)
    except (ValueError, FloatingPointError, r9.base.A47R7ContractError) as exc:
        return {"status": "NA", "failure_reason": f"{type(exc).__name__}: {exc}", "oof_rows": [], "oof_row_count": 0, "current_state_unchanged": True}


def _validate_runtime_bindings(protocol: dict[str, Any]) -> None:
    if protocol.get("execution", {}).get("execution_authorized") is not True:
        raise A47R11ContractError("A47R11 execution is not authorized")
    bindings = protocol.get("implementation_bindings", {})
    receipt_path = PROJECT_ROOT / str(bindings.get("receipt_path", ""))
    if not receipt_path.is_file():
        raise A47R11ContractError("A47R11 receipt missing")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    if receipt.get("protocol_id") != protocol.get("protocol_id") or receipt.get("protocol_sha256") != r9.base._sha256(PROTOCOL_PATH):
        raise A47R11ContractError("A47R11 receipt protocol mismatch")
    for key, relative in (("runner_sha256", bindings.get("runner_path")), ("test_sha256", bindings.get("test_path")), ("environment_sha256", bindings.get("environment_path"))):
        path = PROJECT_ROOT / str(relative)
        if not path.is_file() or r9.base._sha256(path) != str(bindings.get(key)):
            raise A47R11ContractError(f"A47R11 binding drift: {path}")
    for relative, expected in dict(bindings.get("dependency_sha256", {})).items():
        path = PROJECT_ROOT / relative
        if not path.is_file() or r9.base._sha256(path) != str(expected):
            raise A47R11ContractError(f"A47R11 dependency drift: {path}")


def run(output_dir: Path | None = None) -> dict[str, Any]:
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    _validate_runtime_bindings(protocol)
    output_dir = output_dir or PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/a47r11_source_within_censor_aware_diagnostic_a1"
    if output_dir.exists() and any(output_dir.iterdir()):
        raise A47R11ContractError(f"refusing to overwrite output: {output_dir}")
    old = (r9.PROTOCOL_PATH, r9.PROTOCOL_ID, r9.RUN_ID, r9._load_rows_short_prefix_exclusion, r9._run_source_model)
    r9.PROTOCOL_PATH, r9.PROTOCOL_ID, r9.RUN_ID = PROTOCOL_PATH, PROTOCOL_ID, RUN_ID
    r9._load_rows_short_prefix_exclusion = _load_rows_strict
    r9._run_source_model = _run_source_model_isolated
    try:
        return r9.run(output_dir)
    finally:
        r9.PROTOCOL_PATH, r9.PROTOCOL_ID, r9.RUN_ID, r9._load_rows_short_prefix_exclusion, r9._run_source_model = old


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
