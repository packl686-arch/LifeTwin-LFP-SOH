"""Run the frozen A62 selective pairwise family LODO benchmark."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import run_a61_interval_pairwise_lodo as base

from lifetwin.experiments import a62_selective_pairwise_lodo as a62
from lifetwin.experiments.run_reservation import (
    finalize_run,
    reserve_run,
    verify_finalized_run,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A62_SELECTIVE_PAIRWISE_LODO_20260827.json"
)
A61_PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A61_INTERVAL_PAIRWISE_LODO_20260827.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A62_SELECTIVE_PAIRWISE_LODO_IMPLEMENTATION_LOCK_20260827.json"
)
RUN_ID = "A62_SELECTIVE_PAIRWISE_LODO_A1_20260827"
RUN_BASENAME = "a62_selective_pairwise_lodo_a1"


def _validate_implementation(
    root: Path,
    protocol: dict[str, Any],
    parent: dict[str, Any],
    lock: dict[str, Any],
) -> dict[str, Any]:
    expected_id = "LIFETWIN_Q1_V2_1_A62_SELECTIVE_PAIRWISE_LODO_20260827"
    if protocol.get("protocol_id") != expected_id:
        raise RuntimeError("A62 protocol id drift")
    if protocol.get("scientific_scope", {}).get("execution_authorized") is not True:
        raise RuntimeError("A62 development execution is not authorized")
    if protocol.get("scientific_scope", {}).get("tongji_truth_accessed") is not False:
        raise RuntimeError("A62 does not preserve the Tongji truth firewall")
    if lock.get("protocol_id") != expected_id:
        raise RuntimeError("A62 implementation lock id drift")
    if lock.get("protocol_sha256") != base._sha(root / PROTOCOL_REL):
        raise RuntimeError("A62 protocol hash drift")
    bindings = lock.get("bindings")
    exact = lock.get("exact_input_bindings")
    runtime = lock.get("runtime")
    if not isinstance(bindings, dict) or not isinstance(exact, dict):
        raise RuntimeError("A62 bindings are malformed")
    if runtime != base._runtime():
        raise RuntimeError("A62 runtime version drift")
    if base._bundle_hash(bindings, exact, runtime) != lock.get(
        "implementation_bundle_sha256"
    ):
        raise RuntimeError("A62 implementation bundle drift")
    for role, item in bindings.items():
        path = root / item["path"]
        if not path.is_file() or base._sha(path) != item["sha256"]:
            raise RuntimeError(f"A62 implementation binding drift: {role}")
    if set(exact) != set(parent["exact_input_bindings"]):
        raise RuntimeError("A62 exact-input source set drift")
    for source, item in exact.items():
        parent_item = parent["exact_input_bindings"][source]
        for path_key, hash_key in (
            ("prefix_path", "prefix_sha256"),
            ("endpoint_path", "endpoint_sha256"),
        ):
            if item.get(path_key) != str(parent_item[path_key]).replace("\\", "/"):
                raise RuntimeError(f"A62 input path drift: {source}/{path_key}")
            if item.get(hash_key) != parent_item[hash_key]:
                raise RuntimeError(f"A62 input hash drift: {source}/{path_key}")
    return exact


def _report(result: dict[str, Any]) -> str:
    lines = [
        "# A62 selective pairwise source-family LODO development benchmark",
        "",
        "This is a post-A61R1, result-informed development experiment. The early10 expert, C=0.01, margin grid, primary margin 0.10, and family coverage rule were chosen after exposure to A61R1 development results. Tongji prefix and truth were not accessed.",
        "",
        "| Held-out source | Identifiable pairs | Unselective accuracy | Primary coverage | Primary accuracy | Primary AUC | Family decision |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for fold in result["folds"]:
        primary = fold["primary_selective_metrics"]
        primary_accuracy = (
            "NA" if primary["pair_accuracy"] is None else f"{primary['pair_accuracy']:.6f}"
        )
        primary_auc = "NA" if primary["pair_auc"] is None else f"{primary['pair_auc']:.6f}"
        lines.append(
            f"| {fold['held_out_source']} | {fold['identifiable_pair_count']} | "
            f"{fold['unselective_metrics']['pair_accuracy']:.6f} | "
            f"{primary['coverage']:.6f} | {primary_accuracy} | {primary_auc} | "
            f"{fold['source_family_decision']} |"
        )
    lines.extend(
        [
            "",
            "## Fixed risk-coverage grid",
            "",
            "| Held-out source | Margin | Coverage | Accuracy | AUC | Selective risk |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for fold in result["folds"]:
        for margin, metrics in fold["risk_coverage_by_minimum_margin"].items():
            values = [
                "NA" if metrics[key] is None else f"{metrics[key]:.6f}"
                for key in ("pair_accuracy", "pair_auc", "selective_risk")
            ]
            lines.append(
                f"| {fold['held_out_source']} | {margin} | {metrics['coverage']:.6f} | "
                f"{values[0]} | {values[1]} | {values[2]} |"
            )
    lines.extend(
        [
            "",
            f"Forward development gate passed: **{str(result['advance_gate']['passed']).lower()}**.",
            "",
        ]
    )
    for name, passed in result["advance_gate"]["checks"].items():
        lines.append(f"- {name}: {str(passed).lower()}")
    lines.extend(
        [
            "",
            "Passing only permits a separately frozen final-model and prefix-only prediction-commitment protocol. It does not authorize Tongji truth access or change current comparable/model-ready/holdout counts.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, default=ROOT)
    parser.add_argument(
        "--output-root",
        type=Path,
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs",
    )
    parser.add_argument(
        "--stdout-path",
        type=Path,
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a62_stdout.log",
    )
    parser.add_argument(
        "--stderr-path",
        type=Path,
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a62_stderr.log",
    )
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    protocol = json.loads((root / PROTOCOL_REL).read_text(encoding="utf-8"))
    parent = json.loads((root / A61_PROTOCOL_REL).read_text(encoding="utf-8"))
    lock = json.loads((root / LOCK_REL).read_text(encoding="utf-8"))
    exact = _validate_implementation(root, protocol, parent, lock)
    reservation = reserve_run(
        args.output_root.resolve(),
        basename=RUN_BASENAME,
        run_id=RUN_ID,
        implementation_sha256=lock["implementation_bundle_sha256"],
        protocol_sha256=lock["protocol_sha256"],
        stdout_path=args.stdout_path,
        stderr_path=args.stderr_path,
        cwd=root,
    )
    try:
        base._verify_exact_inputs(root, exact)
        rows_by_source = {}
        qc_by_source = {}
        all_features: list[dict[str, Any]] = []
        for source, item in exact.items():
            rows, qc = a62.load_rows(
                root / item["prefix_path"], root / item["endpoint_path"], source
            )
            rows_by_source[source] = rows
            qc_by_source[source] = qc
            all_features.extend(a62.feature_records(rows))
        result = a62.run_selective_lodo(rows_by_source, qc_by_source)
        predictions = result.pop("pair_predictions")
        aggregate = {
            "schema_version": 1,
            "protocol_id": protocol["protocol_id"],
            "run_id": RUN_ID,
            "computation_status": "completed_post_result_selective_pairwise_lodo",
            **result,
            "source_gate_increment": 0,
            "analysis_eligible_comparable_increment": 0,
            "model_ready_increment": 0,
            "interval_holdout_increment": 0,
            "current_pointer_unchanged": "A44R2",
            "development_model_training_performed": True,
            "prediction_commitment_created": False,
            "tongji_prefix_accessed": False,
            "tongji_truth_accessed": False,
        }
        base._write_json(
            reservation.inprogress_directory / "aggregate_selective_pairwise_lodo.json",
            aggregate,
        )
        base._write_jsonl(
            reservation.inprogress_directory / "selective_pair_predictions.jsonl",
            predictions,
        )
        base._write_jsonl(
            reservation.inprogress_directory / "feature_records.jsonl", all_features
        )
        base._write_text(
            reservation.inprogress_directory / "selective_pairwise_lodo_report.md",
            _report(aggregate),
        )
        terminal = finalize_run(
            reservation,
            status="COMPLETE",
            details={
                "computation_status": aggregate["computation_status"],
                "advance_gate_passed": aggregate["advance_gate"]["passed"],
                "scientific_evidence_increment": 0,
                "current_state_unchanged": True,
                "development_model_training_performed": True,
                "prediction_commitment_created": False,
                "tongji_prefix_accessed": False,
                "tongji_truth_accessed": False,
            },
        )
        verify_finalized_run(terminal.parent)
        print(terminal)
        return 0
    except Exception as error:
        if not reservation.final_directory.exists():
            base._write_json(
                reservation.inprogress_directory / "failure_report.json",
                {
                    "schema_version": 1,
                    "run_id": RUN_ID,
                    "computation_status": "failed_closed",
                    "exception_type": type(error).__name__,
                    "exception_message": str(error),
                    "scientific_evidence_increment": 0,
                    "current_state_unchanged": True,
                    "tongji_prefix_accessed": False,
                    "tongji_truth_accessed": False,
                },
            )
            finalize_run(
                reservation,
                status="FAILED",
                details={
                    "computation_status": "failed_closed",
                    "scientific_evidence_increment": 0,
                    "current_state_unchanged": True,
                    "tongji_prefix_accessed": False,
                    "tongji_truth_accessed": False,
                },
            )
        raise


if __name__ == "__main__":
    raise SystemExit(main())
