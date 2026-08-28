"""A47R8 forward correction for non-risk short prefix records.

A47R7 is preserved as an engineering failure because it required ten prefix
positions before checking whether the member was in the primary risk set.  The
A47R8 loader first classifies short prefixes as predeclared non-risk exclusions;
all primary at-risk rows still require ten positions and are then processed by
the frozen A47R7 delayed-entry, paired OOF implementation.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from lifetwin.experiments import a47r7_source_within_censor_aware_runner as a47r7


PROJECT_ROOT = a47r7.PROJECT_ROOT
PROTOCOL_PATH = PROJECT_ROOT / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A47R8_SOURCE_WITHIN_CENSOR_AWARE_DIAGNOSTIC_20260826.json"
PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A47R8_20260826"
RUN_ID = "A47R8_SOURCE_WITHIN_CENSOR_AWARE_DIAGNOSTIC_A1_20260826"


class A47R8ContractError(ValueError):
    pass


def _load_rows_short_prefix_exclusion(prefix_path: Path, endpoint_path: Path, source: str):
    prefixes: dict[str, dict[str, object]] = {}
    exclusions = {"prefix_short_nonrisk_candidate": 0, "non_primary_variant": 0, "not_at_risk": 0, "retained_partial_feature_rows": 0}
    for record in a47r7._iter_json_objects(prefix_path):
        cell = record.get("anonymous_cell_key")
        if not isinstance(cell, str) or not cell:
            raise A47R8ContractError("prefix identity is missing or invalid")
        if cell in prefixes:
            raise A47R8ContractError("duplicate prefix cell key")
        observations = record.get("prefix_observations")
        if not isinstance(observations, list):
            raise A47R8ContractError("prefix observations must be a list")
        if len(observations) < 10:
            exclusions["prefix_short_nonrisk_candidate"] += 1
            continue
        _, features = a47r7._feature_record(record, source)
        prefixes[cell] = features

    endpoint_keys: set[str] = set()
    rows: list[a47r7.Row] = []
    for record in a47r7._iter_json_objects(endpoint_path):
        if record.get("endpoint_variant_id") != "primary_80":
            exclusions["non_primary_variant"] += 1
            continue
        if record.get("at_risk") is not True:
            exclusions["not_at_risk"] += 1
            continue
        cell = record.get("anonymous_cell_key")
        if not isinstance(cell, str) or not cell:
            raise A47R8ContractError("endpoint identity is missing or invalid")
        if cell in endpoint_keys:
            raise A47R8ContractError("duplicate endpoint cell key")
        endpoint_keys.add(cell)
        if cell not in prefixes:
            raise A47R8ContractError("primary at-risk endpoint has no complete ten-position prefix")
        feature_values = prefixes[cell]
        if any(value is None for value in feature_values.values()):
            exclusions["retained_partial_feature_rows"] += 1
        entry = a47r7._finite_number(record.get("entry_remaining_coordinate"), name="entry_remaining_coordinate")
        event = bool(record.get("event_observed"))
        if event:
            left = a47r7._finite_number(record.get("left_bound_coordinate"), name="left_bound_coordinate") - a47r7.LANDMARK
            right = a47r7._finite_number(record.get("right_bound_coordinate"), name="right_bound_coordinate") - a47r7.LANDMARK
            if not entry <= left < right or left <= 0.0:
                raise A47R8ContractError("event endpoint ordering is invalid")
            rows.append(a47r7.Row(source, cell, tuple(float("nan") if value is None else float(value) for value in feature_values.values()), entry, left, right, None, True))
        else:
            censor = a47r7._finite_number(record.get("right_censor_bound"), name="right_censor_bound") - a47r7.LANDMARK
            if censor <= 0.0 or censor < entry:
                raise A47R8ContractError("right-censor endpoint ordering is invalid")
            rows.append(a47r7.Row(source, cell, tuple(float("nan") if value is None else float(value) for value in feature_values.values()), entry, None, None, censor, False))
    if not rows:
        raise A47R8ContractError(f"{source} produced no primary at-risk rows")
    return rows, exclusions


def _validate_runtime_bindings(protocol: dict[str, Any]) -> None:
    execution = protocol.get("execution")
    if not isinstance(execution, dict) or execution.get("execution_authorized") is not True:
        raise A47R8ContractError("A47R8 execution is not authorized by its own protocol")
    bindings = protocol.get("implementation_bindings")
    if not isinstance(bindings, dict):
        raise A47R8ContractError("A47R8 implementation bindings are missing")
    receipt_path = PROJECT_ROOT / str(bindings.get("receipt_path", ""))
    if not receipt_path.is_file():
        raise A47R8ContractError("A47R8 implementation receipt is missing")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    if receipt.get("protocol_id") != protocol.get("protocol_id") or receipt.get("protocol_sha256") != a47r7._sha256(PROTOCOL_PATH):
        raise A47R8ContractError("A47R8 receipt protocol binding mismatch")
    for key, relative in (("runner_sha256", bindings.get("runner_path")), ("test_sha256", bindings.get("test_path")), ("environment_sha256", bindings.get("environment_path"))):
        path = PROJECT_ROOT / str(relative)
        if not path.is_file() or a47r7._sha256(path) != str(bindings.get(key)):
            raise A47R8ContractError(f"A47R8 runtime binding drift: {path}")
    for relative, expected in dict(bindings.get("dependency_sha256", {})).items():
        path = PROJECT_ROOT / relative
        if not path.is_file() or a47r7._sha256(path) != str(expected):
            raise A47R8ContractError(f"A47R8 dependency binding drift: {path}")
    for source, item in dict(protocol.get("exact_input_bindings", {})).items():
        for path_key, hash_key in (("prefix_path", "prefix_sha256"), ("endpoint_path", "endpoint_sha256")):
            path = PROJECT_ROOT / str(item[path_key])
            if not path.is_file() or a47r7._sha256(path) != str(item[hash_key]):
                raise A47R8ContractError(f"A47R8 input binding drift: {source}/{path_key}")


def run(output_dir: Path | None = None) -> dict[str, Any]:
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    _validate_runtime_bindings(protocol)
    output_dir = output_dir or PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/a47r8_source_within_censor_aware_diagnostic_a1"
    if output_dir.exists() and any(output_dir.iterdir()):
        raise A47R8ContractError(f"refusing to overwrite output: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "RUN_STARTED.json").write_text(json.dumps({"run_id": RUN_ID, "protocol_id": PROTOCOL_ID, "started_at": datetime.now(timezone.utc).isoformat(), "execution_authorized": True, "current_state_unchanged": True}, indent=2), encoding="utf-8")
    result: dict[str, Any] = {"schema_version": "lifetwin.a47r8.source_within_censor_aware.v0.1", "protocol_id": PROTOCOL_ID, "run_id": RUN_ID, "current_state_unchanged": True, "scientific_evidence_increment": 0, "source_gate_increment": 0, "comparable_family_increment": 0, "model_ready_increment": 0, "holdout_accessed": False, "tongji_accessed": False, "sources": {}}
    try:
        for source in protocol["source_scope"]:
            item = protocol["exact_input_bindings"][source]
            rows, exclusions = _load_rows_short_prefix_exclusion(PROJECT_ROOT / item["prefix_path"], PROJECT_ROOT / item["endpoint_path"], source)
            result["sources"][source] = {"source_family_id": source, "n_at_risk": len(rows), "n_interval_events": sum(row.event for row in rows), "n_right_censored": sum(not row.event for row in rows), "exclusions": exclusions, "models": {kind: a47r7._run_source_model(source, kind, rows) for kind in a47r7.MODEL_KINDS}}
        aggregate = output_dir / "aggregate_source_within_censor_aware.json"
        aggregate.write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
        report = output_dir / "diagnostic_report.md"
        lines = ["# A47R8 source-within delayed-entry interval-AFT diagnostic", "", "Short non-risk prefixes are counted as predeclared exclusions. The retained rows are a development-only source-within diagnostic, not pooled/LODO/holdout evidence.", "", "| source | retained at risk | events | right censored | short prefix exclusions | lognormal ΔNLL | Weibull ΔNLL |", "|---|---:|---:|---:|---:|---:|---:|"]
        for source, item in result["sources"].items():
            deltas = [item["models"][kind].get("delta_nll_model_minus_baseline") for kind in a47r7.MODEL_KINDS]
            lines.append(f"| {source} | {item['n_at_risk']} | {item['n_interval_events']} | {item['n_right_censored']} | {item['exclusions']['prefix_short_nonrisk_candidate']} | {deltas[0] if deltas[0] is not None else 'NA'} | {deltas[1] if deltas[1] is not None else 'NA'} |")
        lines.append("\nA44R2 still blocks cross-source measurement/inspection interchangeability; ΔNLL values must not be ranked across families.")
        report.write_text("\n".join(lines) + "\n", encoding="utf-8")
        manifest = output_dir / "PAYLOAD_MANIFEST.json"
        manifest.write_text(json.dumps({"schema_version": "lifetwin.a47r8.payload_manifest.v0.1", "run_id": RUN_ID, "payloads": {"aggregate_source_within_censor_aware.json": a47r7._sha256(aggregate), "diagnostic_report.md": a47r7._sha256(report), "protocol.json": a47r7._sha256(PROTOCOL_PATH)}, "scientific_evidence_increment": 0, "current_state_unchanged": True}, indent=2), encoding="utf-8")
        complete = output_dir / "COMPLETE.json"
        complete.write_text(json.dumps({"schema_version": "lifetwin.a47r8.complete.v0.1", "run_id": RUN_ID, "terminal_status": "completed_source_within_censor_aware_diagnostic", "aggregate_sha256": a47r7._sha256(aggregate), "payload_manifest_sha256": a47r7._sha256(manifest), "scientific_evidence_increment": 0, "model_ready_increment": 0, "holdout_accessed": False, "tongji_accessed": False}, indent=2), encoding="utf-8")
        return result
    except Exception as exc:
        (output_dir / "FAILED.json").write_text(json.dumps({"schema_version": "lifetwin.a47r8.failed.v0.1", "run_id": RUN_ID, "terminal_status": "failed_engineering_or_diagnostic", "exception_type": type(exc).__name__, "exception_message": str(exc), "scientific_evidence_increment": 0, "current_state_unchanged": True}, indent=2), encoding="utf-8")
        raise


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
