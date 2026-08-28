"""Run the A61R1 bounded-probability pairwise family LODO benchmark."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import run_a61_interval_pairwise_lodo as base

from lifetwin.experiments import a61r1_interval_pairwise_lodo as a61r1
from lifetwin.experiments.run_reservation import (
    finalize_run,
    reserve_run,
    verify_finalized_run,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A61R1_INTERVAL_PAIRWISE_LODO_20260827.json"
)
PARENT_PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A61_INTERVAL_PAIRWISE_LODO_20260827.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A61R1_INTERVAL_PAIRWISE_LODO_IMPLEMENTATION_LOCK_20260827.json"
)
RUN_ID = "A61R1_INTERVAL_PAIRWISE_LODO_A1_20260827"
RUN_BASENAME = "a61r1_interval_pairwise_lodo_a1"


def _validate_implementation(
    root: Path,
    protocol: dict[str, Any],
    parent: dict[str, Any],
    lock: dict[str, Any],
) -> dict[str, Any]:
    expected_id = "LIFETWIN_Q1_V2_1_A61R1_INTERVAL_PAIRWISE_LODO_20260827"
    if protocol.get("protocol_id") != expected_id:
        raise RuntimeError("A61R1 protocol id drift")
    if protocol.get("scientific_scope", {}).get("execution_authorized") is not True:
        raise RuntimeError("A61R1 development execution is not authorized")
    if protocol.get("scientific_scope", {}).get("tongji_truth_accessed") is not False:
        raise RuntimeError("A61R1 does not preserve the Tongji truth firewall")
    parent_binding = protocol.get("parent_protocol", {})
    if parent_binding.get("path") != PARENT_PROTOCOL_REL.as_posix():
        raise RuntimeError("A61R1 parent protocol path drift")
    if parent_binding.get("sha256") != base._sha(root / PARENT_PROTOCOL_REL):
        raise RuntimeError("A61R1 parent protocol hash drift")
    if parent.get("protocol_id") != protocol.get("supersedes_protocol_id"):
        raise RuntimeError("A61R1 supersession lineage drift")
    if lock.get("protocol_id") != expected_id:
        raise RuntimeError("A61R1 lock protocol id drift")
    if lock.get("protocol_sha256") != base._sha(root / PROTOCOL_REL):
        raise RuntimeError("A61R1 protocol hash drift")
    bindings = lock.get("bindings")
    exact = lock.get("exact_input_bindings")
    runtime = lock.get("runtime")
    if not isinstance(bindings, dict) or not isinstance(exact, dict):
        raise RuntimeError("A61R1 lock bindings are malformed")
    if runtime != base._runtime():
        raise RuntimeError("A61R1 runtime version drift")
    if base._bundle_hash(bindings, exact, runtime) != lock.get(
        "implementation_bundle_sha256"
    ):
        raise RuntimeError("A61R1 implementation bundle drift")
    for role, item in bindings.items():
        path = root / item["path"]
        if not path.is_file() or base._sha(path) != item["sha256"]:
            raise RuntimeError(f"A61R1 implementation binding drift: {role}")
    if exact != lock.get("exact_input_bindings"):
        raise RuntimeError("A61R1 exact input binding malformed")
    if set(exact) != set(parent["exact_input_bindings"]):
        raise RuntimeError("A61R1 exact-input source set drift")
    for source, item in exact.items():
        parent_item = parent["exact_input_bindings"][source]
        for path_key, hash_key in (
            ("prefix_path", "prefix_sha256"),
            ("endpoint_path", "endpoint_sha256"),
        ):
            if item.get(path_key) != str(parent_item[path_key]).replace("\\", "/"):
                raise RuntimeError(
                    f"A61R1 parent input path drift: {source}/{path_key}"
                )
            if item.get(hash_key) != parent_item[hash_key]:
                raise RuntimeError(
                    f"A61R1 parent input hash drift: {source}/{path_key}"
                )
    return exact


def _report(result: dict[str, Any]) -> str:
    report = base._report(result).replace(
        "# A61 interval-identifiable", "# A61R1 interval-identifiable", 1
    )
    note = [
        "",
        "## Numerical forward correction",
        "",
        "A61 failed before producing metrics because finite logistic decisions saturated to exact 0/1 probabilities. A61R1 clips finite probabilities to [1e-12, 1-1e-12] before log loss and reports every inner/outer clipped count; labels, pairs, models, thresholds, and Tongji boundaries are unchanged.",
        "",
    ]
    return report + "\n".join(note)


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
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a61r1_stdout.log",
    )
    parser.add_argument(
        "--stderr-path",
        type=Path,
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a61r1_stderr.log",
    )
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    protocol = json.loads((root / PROTOCOL_REL).read_text(encoding="utf-8"))
    parent = json.loads((root / PARENT_PROTOCOL_REL).read_text(encoding="utf-8"))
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
            rows, qc = a61r1.load_rows(
                root / item["prefix_path"], root / item["endpoint_path"], source
            )
            rows_by_source[source] = rows
            qc_by_source[source] = qc
            all_features.extend(a61r1.feature_records(rows))
        result = a61r1.run_lodo(rows_by_source, qc_by_source)
        predictions = result.pop("pair_predictions")
        aggregate = {
            "schema_version": 1,
            "protocol_id": protocol["protocol_id"],
            "run_id": RUN_ID,
            "computation_status": "completed_post_result_pairwise_source_family_lodo",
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
            reservation.inprogress_directory / "aggregate_pairwise_lodo.json",
            aggregate,
        )
        base._write_jsonl(
            reservation.inprogress_directory / "pair_predictions.jsonl", predictions
        )
        base._write_jsonl(
            reservation.inprogress_directory / "feature_records.jsonl", all_features
        )
        base._write_text(
            reservation.inprogress_directory / "pairwise_lodo_report.md",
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
