"""A47R10 loader correction after the A47R9 non-risk reference failure.

This module keeps A47R9's fitted likelihood and output machinery unchanged in
an isolated process, but classifies endpoint role before requiring a reference
capacity.  It is a development-only diagnostic and never updates current
source-gate state.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from lifetwin.experiments import a47r9_source_within_censor_aware_runner as base


PROJECT_ROOT = base.PROJECT_ROOT
PROTOCOL_PATH = PROJECT_ROOT / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A47R10_SOURCE_WITHIN_CENSOR_AWARE_DIAGNOSTIC_20260826.json"
PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A47R10_20260826"
RUN_ID = "A47R10_SOURCE_WITHIN_CENSOR_AWARE_DIAGNOSTIC_A1_20260826"


class A47R10ContractError(ValueError):
    pass


def _load_rows_reference_aware(prefix_path: Path, endpoint_path: Path, source: str):
    """Load endpoint-role first; non-risk prefix metadata cannot remove risk rows."""
    prefix_records: dict[str, dict[str, Any]] = {}
    exclusions = {
        "prefix_short_nonrisk_candidate": 0,
        "prefix_reference_missing_nonrisk_candidate": 0,
        "non_primary_variant": 0,
        "not_at_risk": 0,
        "retained_partial_feature_rows": 0,
    }
    for record in base.base._iter_json_objects(prefix_path):
        cell = record.get("anonymous_cell_key")
        if not isinstance(cell, str) or not cell:
            raise A47R10ContractError("prefix identity is missing or invalid")
        if cell in prefix_records:
            raise A47R10ContractError("duplicate prefix cell key")
        observations = record.get("prefix_observations")
        if not isinstance(observations, list):
            raise A47R10ContractError("prefix observations must be a list")
        prefix_records[cell] = record

    endpoint_records: list[dict[str, Any]] = []
    endpoint_keys: set[str] = set()
    for record in base.base._iter_json_objects(endpoint_path):
        if record.get("endpoint_variant_id") != "primary_80":
            exclusions["non_primary_variant"] += 1
            continue
        cell = record.get("anonymous_cell_key")
        if not isinstance(cell, str) or not cell:
            raise A47R10ContractError("endpoint identity is missing or invalid")
        if cell in endpoint_keys:
            raise A47R10ContractError("duplicate endpoint cell key")
        endpoint_keys.add(cell)
        endpoint_records.append(record)

    rows: list[base.base.Row] = []
    for record in endpoint_records:
        if record.get("at_risk") is not True:
            exclusions["not_at_risk"] += 1
            continue
        cell = record["anonymous_cell_key"]
        prefix = prefix_records.get(cell)
        if prefix is None:
            raise A47R10ContractError("primary at-risk endpoint has no prefix record")
        observations = prefix["prefix_observations"]
        if len(observations) < 10:
            raise A47R10ContractError("primary at-risk endpoint has a short prefix")
        try:
            _, feature_values = base.base._feature_record(prefix, source)
        except Exception as exc:
            raise A47R10ContractError("primary at-risk prefix failed feature contract") from exc
        if any(value is None for value in feature_values.values()):
            exclusions["retained_partial_feature_rows"] += 1
        entry = base.base._finite_number(record.get("entry_remaining_coordinate"), name="entry_remaining_coordinate")
        event = bool(record.get("event_observed"))
        if event:
            left = base.base._finite_number(record.get("left_bound_coordinate"), name="left_bound_coordinate") - base.base.LANDMARK
            right = base.base._finite_number(record.get("right_bound_coordinate"), name="right_bound_coordinate") - base.base.LANDMARK
            if not entry <= left < right or left <= 0.0:
                raise A47R10ContractError("event endpoint ordering is invalid")
            rows.append(base.base.Row(source, cell, tuple(float("nan") if value is None else float(value) for value in feature_values.values()), entry, left, right, None, True))
        else:
            censor = base.base._finite_number(record.get("right_censor_bound"), name="right_censor_bound") - base.base.LANDMARK
            if censor <= 0.0 or censor < entry:
                raise A47R10ContractError("right-censor endpoint ordering is invalid")
            rows.append(base.base.Row(source, cell, tuple(float("nan") if value is None else float(value) for value in feature_values.values()), entry, None, None, censor, False))

    referenced = {row.cell for row in rows}
    for cell, record in prefix_records.items():
        if cell in referenced:
            continue
        observations = record["prefix_observations"]
        if len(observations) < 10:
            exclusions["prefix_short_nonrisk_candidate"] += 1
        elif record.get("reference_capacity_Ah") is None:
            exclusions["prefix_reference_missing_nonrisk_candidate"] += 1
    if not rows:
        raise A47R10ContractError(f"{source} produced no primary at-risk rows")
    return rows, exclusions


def _validate_runtime_bindings(protocol: dict[str, Any]) -> None:
    """Reuse the A47R9 validator against the A47R10 protocol in this process."""
    if protocol.get("execution", {}).get("execution_authorized") is not True:
        raise A47R10ContractError("A47R10 execution is not authorized")
    bindings = protocol.get("implementation_bindings", {})
    receipt_path = PROJECT_ROOT / str(bindings.get("receipt_path", ""))
    if not receipt_path.is_file():
        raise A47R10ContractError("A47R10 receipt missing")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    if receipt.get("protocol_id") != protocol.get("protocol_id") or receipt.get("protocol_sha256") != base.base._sha256(PROTOCOL_PATH):
        raise A47R10ContractError("A47R10 receipt protocol mismatch")
    for key, relative in (("runner_sha256", bindings.get("runner_path")), ("test_sha256", bindings.get("test_path")), ("environment_sha256", bindings.get("environment_path"))):
        path = PROJECT_ROOT / str(relative)
        if not path.is_file() or base.base._sha256(path) != str(bindings.get(key)):
            raise A47R10ContractError(f"A47R10 binding drift: {path}")
    for relative, expected in dict(bindings.get("dependency_sha256", {})).items():
        path = PROJECT_ROOT / relative
        if not path.is_file() or base.base._sha256(path) != str(expected):
            raise A47R10ContractError(f"A47R10 dependency drift: {path}")
    for source, item in dict(protocol.get("exact_input_bindings", {})).items():
        for path_key, hash_key in (("prefix_path", "prefix_sha256"), ("endpoint_path", "endpoint_sha256")):
            path = PROJECT_ROOT / str(item[path_key])
            if not path.is_file() or base.base._sha256(path) != str(item[hash_key]):
                raise A47R10ContractError(f"A47R10 input drift: {source}/{path_key}")


def run(output_dir: Path | None = None) -> dict[str, Any]:
    """Run A47R9 machinery with an A47R10 loader in an isolated process."""
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    _validate_runtime_bindings(protocol)
    output_dir = output_dir or PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/a47r10_source_within_censor_aware_diagnostic_a1"
    if output_dir.exists() and any(output_dir.iterdir()):
        raise A47R10ContractError(f"refusing to overwrite output: {output_dir}")
    old_path, old_id, old_run, old_loader = base.PROTOCOL_PATH, base.PROTOCOL_ID, base.RUN_ID, base._load_rows_short_prefix_exclusion
    base.PROTOCOL_PATH, base.PROTOCOL_ID, base.RUN_ID = PROTOCOL_PATH, PROTOCOL_ID, RUN_ID
    base._load_rows_short_prefix_exclusion = _load_rows_reference_aware
    try:
        return base.run(output_dir)
    finally:
        base.PROTOCOL_PATH, base.PROTOCOL_ID, base.RUN_ID, base._load_rows_short_prefix_exclusion = old_path, old_id, old_run, old_loader


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
