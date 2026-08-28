"""Post-result, source-within uncertainty addendum for A47R14 OOF rows.

This module deliberately does not fit a model.  It re-aggregates already frozen
paired OOF log probabilities and uses a physical-cell bootstrap to quantify
uncertainty in the exploratory within-source model--baseline difference.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np


class A51ContractError(ValueError):
    """Raised when the frozen A51 input or output contract is violated."""


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def _finite_number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise A51ContractError(f"{field} must be a numeric non-boolean")
    number = float(value)
    if not np.isfinite(number):
        raise A51ContractError(f"{field} must be finite")
    return number


def _percentile(values: np.ndarray, q: float) -> float:
    result = float(np.percentile(values, q, method="linear"))
    if not np.isfinite(result):
        raise A51ContractError("bootstrap percentile is not finite")
    return result


def _bootstrap(rows: list[dict[str, Any]], reps: int, seed: int) -> dict[str, Any]:
    if not rows:
        raise A51ContractError("cannot bootstrap an empty OOF row set")
    model = np.asarray([r["model_log_probability"] for r in rows], dtype=float)
    baseline = np.asarray([r["baseline_log_probability"] for r in rows], dtype=float)
    delta = baseline - model
    n = len(rows)
    rng = np.random.default_rng(seed)
    sampled = rng.integers(0, n, size=(reps, n))
    delta_means = delta[sampled].mean(axis=1)
    model_means = model[sampled].mean(axis=1)
    baseline_means = baseline[sampled].mean(axis=1)
    return {
        "bootstrap_replicates": reps,
        "bootstrap_seed": seed,
        "bootstrap_failed_reps": 0,
        "model_nll_ci_95": [_percentile(-model_means, 2.5), _percentile(-model_means, 97.5)],
        "baseline_nll_ci_95": [
            _percentile(-baseline_means, 2.5),
            _percentile(-baseline_means, 97.5),
        ],
        "delta_nll_ci_95": [
            _percentile(delta_means, 2.5),
            _percentile(delta_means, 97.5),
        ],
        "delta_bootstrap_sd": float(np.std(delta_means, ddof=1))
        if reps > 1
        else 0.0,
    }


def _validate_rows(
    rows: Any, source: str, model_name: str
) -> list[dict[str, Any]]:
    if not isinstance(rows, list) or not rows:
        raise A51ContractError(f"{source}/{model_name} has no OOF rows")
    validated: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise A51ContractError(f"{source}/{model_name} row {index} is not an object")
        if row.get("source_family_id") != source:
            raise A51ContractError(f"{source}/{model_name} row {index} has wrong source")
        if row.get("model") != model_name:
            raise A51ContractError(f"{source}/{model_name} row {index} has wrong model")
        cell = row.get("anonymous_cell_key")
        if not isinstance(cell, str) or not cell:
            raise A51ContractError(f"{source}/{model_name} row {index} has invalid cell key")
        if cell in seen:
            raise A51ContractError(f"{source}/{model_name} has duplicate cell {cell}")
        seen.add(cell)
        fold = row.get("outer_fold")
        if isinstance(fold, bool) or not isinstance(fold, int) or fold < 0:
            raise A51ContractError(f"{source}/{model_name} row {index} has invalid outer_fold")
        validated.append(
            {
                "source_family_id": source,
                "anonymous_cell_key": cell,
                "outer_fold": fold,
                "model_log_probability": _finite_number(
                    row.get("model_log_probability"),
                    "model_log_probability",
                ),
                "baseline_log_probability": _finite_number(
                    row.get("baseline_log_probability"),
                    "baseline_log_probability",
                ),
                "model": model_name,
            }
        )
    return validated


def _finite_metrics(rows: list[dict[str, Any]]) -> dict[str, float]:
    model = np.asarray([r["model_log_probability"] for r in rows], dtype=float)
    baseline = np.asarray([r["baseline_log_probability"] for r in rows], dtype=float)
    model_nll = float(-np.mean(model))
    baseline_nll = float(-np.mean(baseline))
    delta_nll = float(np.mean(baseline - model))
    for name, value in {
        "model_nll": model_nll,
        "baseline_nll": baseline_nll,
        "delta_nll": delta_nll,
    }.items():
        if not np.isfinite(value):
            raise A51ContractError(f"{name} is not finite")
    return {
        "model_nll": model_nll,
        "baseline_nll": baseline_nll,
        "delta_nll": delta_nll,
        # A lower NLL is better, so model improvement is model log-probability
        # greater than baseline log-probability (equivalently delta_nll < 0).
        "model_better_fraction": float(np.mean((model - baseline) > 0.0)),
    }


def render_report(output: dict[str, Any]) -> str:
    """Render the human-readable report directly from the canonical output object."""
    lines = [
        "# Source-within OOF uncertainty addendum",
        "",
        "Status: **completed exploratory diagnostic; post-result; no current-state effect**.",
        "",
        "This addendum re-aggregates already frozen paired OOF rows from A47R14. It does not refit a model, access D:/LFPData or Tongji, create a holdout, or rank different source families. Because campaign/protocol/batch identifiers are not available in the parent OOF rows, the uncertainty interval is a physical-cell bootstrap and is explicitly a source-within diagnostic rather than a claim of independent cluster-level generalisation.",
        "",
        "The estimand is `delta_nll = model_nll - baseline_nll`; negative values favour the model. NLLs are row-pooled over the same paired OOF cells. The 95% interval is the linear-percentile interval from 2,000 bootstrap replicates with seed 20260826. Non-complete parent units remain structured NA and are not ranked.",
        "",
        "| Source / model | OOF cells | Model NLL | Baseline NLL | Delta NLL (95% cell-bootstrap CI) | Model-better fraction |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    display_sources = {
        "MATR_A123_FASTCHARGE": "MATR",
        "UCONN_ISU_ILCC_AGING": "ISU",
        "MICHIGAN_BATTERY_LAB_NMC": "Michigan",
    }
    for source, source_data in output["sources"].items():
        for model_name, result in source_data["models"].items():
            label = f"{display_sources.get(source, source)} / {model_name}"
            if result["status"] != "complete":
                reason = result.get("failure_reason", "parent unit is not complete")
                lines.append(f"| {label} | 0 | NA ({reason}) | NA | NA | NA |")
                continue
            metrics = result["metrics"]
            ci = result["bootstrap"]["delta_nll_ci_95"]
            lines.append(
                f"| {label} | {result['n_oof_rows']} | {metrics['model_nll']:.10f} | {metrics['baseline_nll']:.10f} | {metrics['delta_nll']:.10f} [{ci[0]:.10f}, {ci[1]:.10f}] | {metrics['model_better_fraction']:.10f} |"
            )
    lines.extend(
        [
            "",
            "These intervals describe paired OOF rows within each already exposed source and model unit. They are not cross-source rankings: the A49 observation-process audit found different coordinate and inspection mechanisms (including sparse ISU RPT intervals), and the current A44R2 state therefore remains `current_comparable=0`, `model_ready=0`, `interval_holdout=0`. The addendum does not change any source-family count or training authorization.",
            "",
            "This run is the canonical interpretation. A51, A51R1 and A51R2 are retained as immutable superseded attempts; the underlying parent OOF rows were unchanged.",
            "",
        ]
    )
    return "\n".join(lines)


def run_a51(
    protocol_path: Path,
    input_path: Path,
    output_dir: Path,
) -> dict[str, Any]:
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    expected_hash = protocol["input"]["sha256"]
    observed_hash = sha256_file(input_path)
    if observed_hash != expected_hash:
        raise A51ContractError(
            f"input hash mismatch: expected {expected_hash}, observed {observed_hash}"
        )
    output_dir.mkdir(parents=True, exist_ok=False)
    (output_dir / "RUN_STARTED.json").write_text(
        json.dumps(
            {
                "schema_version": "lifetwin.run_started.v1",
                "run_id": protocol["run_id"],
                "protocol_id": protocol["protocol_id"],
                "started_at": datetime.now().astimezone().isoformat(),
                "input_sha256": observed_hash,
                "execution_mode": "module_api",
                "model_refit": False,
                "holdout_accessed": False,
                "status": "started_before_source_rows_loaded",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    reps = protocol["bootstrap"]["replicates"]
    seed = protocol["bootstrap"]["seed"]
    if isinstance(reps, bool) or not isinstance(reps, int) or reps < 100:
        raise A51ContractError("bootstrap replicates must be an integer >= 100")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise A51ContractError("bootstrap seed must be an integer")

    source_data = json.loads(input_path.read_text(encoding="utf-8"))["sources"]
    results: dict[str, Any] = {}
    for source in protocol["sources"]:
        if source not in source_data:
            raise A51ContractError(f"missing source {source}")
        models_out: dict[str, Any] = {}
        for model_name in protocol["models"]:
            model_input = source_data[source]["models"].get(model_name)
            if not isinstance(model_input, dict):
                raise A51ContractError(f"missing model {source}/{model_name}")
            if model_input.get("status") != "complete":
                models_out[model_name] = {
                    "status": "NA",
                    "failure_reason": model_input.get(
                        "failure_reason", "parent unit is not complete"
                    ),
                    "n_oof_rows": 0,
                    "bootstrap": None,
                }
                continue
            rows = _validate_rows(model_input.get("oof_rows"), source, model_name)
            metrics = _finite_metrics(rows)
            bootstrap = _bootstrap(rows, reps=reps, seed=seed)
            models_out[model_name] = {
                "status": "complete",
                "n_oof_rows": len(rows),
                "n_unique_cells": len({r["anonymous_cell_key"] for r in rows}),
                "metrics": metrics,
                "bootstrap": bootstrap,
            }
        results[source] = {
            "source_family_id": source,
            "models": models_out,
            "cross_source_ranking_performed": False,
        }

    output = {
        "schema_version": "lifetwin.a51.source_within_oof_uncertainty.v1",
        "protocol_id": protocol["protocol_id"],
        "run_id": protocol["run_id"],
        "parent_run_id": protocol["parent_run_id"],
        "analysis_role": "post_result_exploratory_source_within_paired_oof_uncertainty",
        "input": {"path": str(input_path), "sha256": observed_hash},
        "bootstrap": {
            "sampling_unit": "anonymous_physical_cell",
            "cluster_bootstrap_available": False,
            "replicates": reps,
            "seed": seed,
            "percentile_method": "linear",
            "confidence_level": 0.95,
        },
        "scientific_evidence_increment": 0,
        "source_gate_increment": 0,
        "comparable_family_increment": 0,
        "model_ready_increment": 0,
        "holdout_accessed": False,
        "tongji_accessed": False,
        "cross_source_ranking_performed": False,
        "sources": results,
    }
    out_path = output_dir / "aggregate_oof_uncertainty.json"
    out_path.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (output_dir / "source_within_oof_uncertainty_report.md").write_text(
        render_report(output), encoding="utf-8"
    )
    return output


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    run_a51(args.protocol, args.input, args.output_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
