"""Run the frozen A61 interval-identifiable pairwise family LODO benchmark."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import sys
from typing import Any

import numpy
import sklearn

from lifetwin.experiments import a61_interval_pairwise_lodo as a61
from lifetwin.experiments.run_reservation import (
    finalize_run,
    reserve_run,
    verify_finalized_run,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A61_INTERVAL_PAIRWISE_LODO_20260827.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A61_INTERVAL_PAIRWISE_LODO_IMPLEMENTATION_LOCK_20260827.json"
)
RUN_ID = "A61_INTERVAL_PAIRWISE_LODO_A1_20260827"
RUN_BASENAME = "a61_interval_pairwise_lodo_a1"


def _sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _canonical(value: object) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")


def _jsonable(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    if hasattr(value, "item"):
        return _jsonable(value.item())
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("non-finite A61 payload value")
    return value


def _write_json(path: Path, payload: Any) -> None:
    data = _canonical(_jsonable(payload))
    with path.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("xb") as stream:
        for row in rows:
            stream.write(
                (
                    json.dumps(_jsonable(row), ensure_ascii=False, sort_keys=True)
                    + "\n"
                ).encode("utf-8")
            )
        stream.flush()
        os.fsync(stream.fileno())


def _write_text(path: Path, value: str) -> None:
    with path.open("xb") as stream:
        stream.write(value.encode("utf-8"))
        stream.flush()
        os.fsync(stream.fileno())


def _runtime() -> dict[str, str]:
    return {
        "python": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "python_executable_name": Path(sys.executable).name,
        "numpy": numpy.__version__,
        "scikit_learn": sklearn.__version__,
    }


def _bundle_hash(
    bindings: dict[str, Any], exact: dict[str, Any], runtime: dict[str, Any]
) -> str:
    return hashlib.sha256(
        _canonical({"bindings": bindings, "exact_inputs": exact, "runtime": runtime})
    ).hexdigest()


def _validate_implementation(
    root: Path, protocol: dict[str, Any], lock: dict[str, Any]
) -> dict[str, Any]:
    expected_id = "LIFETWIN_Q1_V2_1_A61_INTERVAL_PAIRWISE_LODO_20260827"
    if protocol.get("protocol_id") != expected_id:
        raise RuntimeError("A61 protocol id drift")
    if protocol.get("scientific_scope", {}).get("execution_authorized") is not True:
        raise RuntimeError("A61 development execution is not authorized")
    if protocol.get("scientific_scope", {}).get("tongji_truth_accessed") is not False:
        raise RuntimeError("A61 protocol does not preserve the Tongji truth firewall")
    if lock.get("protocol_id") != expected_id:
        raise RuntimeError("A61 lock protocol id drift")
    if lock.get("protocol_sha256") != _sha(root / PROTOCOL_REL):
        raise RuntimeError("A61 protocol hash drift")
    bindings = lock.get("bindings")
    exact = lock.get("exact_input_bindings")
    runtime = lock.get("runtime")
    if not isinstance(bindings, dict) or not isinstance(exact, dict):
        raise RuntimeError("A61 lock bindings are malformed")
    if runtime != _runtime():
        raise RuntimeError("A61 runtime version drift")
    if _bundle_hash(bindings, exact, runtime) != lock.get(
        "implementation_bundle_sha256"
    ):
        raise RuntimeError("A61 implementation bundle drift")
    for role, item in bindings.items():
        path = root / item["path"]
        if not path.is_file() or _sha(path) != item["sha256"]:
            raise RuntimeError(f"A61 implementation binding drift: {role}")
    if set(exact) != set(protocol["exact_input_bindings"]):
        raise RuntimeError("A61 exact-input source set drift")
    for source, item in exact.items():
        contract = protocol["exact_input_bindings"][source]
        for path_key, hash_key in (
            ("prefix_path", "prefix_sha256"),
            ("endpoint_path", "endpoint_sha256"),
        ):
            if item.get(path_key) != str(contract[path_key]).replace("\\", "/"):
                raise RuntimeError(f"A61 input path contract drift: {source}/{path_key}")
            if item.get(hash_key) != contract[hash_key]:
                raise RuntimeError(f"A61 input hash contract drift: {source}/{path_key}")
    return exact


def _verify_exact_inputs(root: Path, exact: dict[str, Any]) -> None:
    for source, item in exact.items():
        for path_key, hash_key in (
            ("prefix_path", "prefix_sha256"),
            ("endpoint_path", "endpoint_sha256"),
        ):
            path = root / item[path_key]
            if not path.is_file() or _sha(path) != item[hash_key]:
                raise RuntimeError(f"A61 exact input drift after reservation: {source}/{path_key}")


def _report(result: dict[str, Any]) -> str:
    lines = [
        "# A61 interval-identifiable pairwise source-family LODO benchmark",
        "",
        "Post-result, development-only LODO diagnostic. The target is relative order under each source's frozen observation-defined threshold endpoint, not physical L80 or common absolute remaining life. Tongji prefix and truth were not accessed.",
        "",
        "| Held-out source | Identifiable pairs | Unidentified pairs | Model | Pair AUC | Accuracy | Log loss |",
        "|---|---:|---:|---|---:|---:|---:|",
    ]
    for fold in result["folds"]:
        source = fold["held_out_source"]
        for model in fold["models"]:
            lines.append(
                f"| {source} | {result['pair_count_by_source'][source]} | "
                f"{result['unidentified_pair_count_by_source'][source]} | "
                f"{model['model_id']} | {model['pair_auc']:.6f} | "
                f"{model['pair_accuracy']:.6f} | {model['pair_log_loss']:.6f} |"
            )
    lines.extend(
        [
            "",
            "## Equal-family macro metrics",
            "",
            "| Model | Pair AUC | Accuracy | Log loss |",
            "|---|---:|---:|---:|",
        ]
    )
    for model_id, metrics in result["family_macro_metrics"].items():
        lines.append(
            f"| {model_id} | {metrics['pair_auc']:.6f} | "
            f"{metrics['pair_accuracy']:.6f} | {metrics['pair_log_loss']:.6f} |"
        )
    gate = result["advance_gate"]
    lines.extend(
        [
            "",
            "## Forward advance gate",
            "",
            f"Gate passed: **{str(gate['passed']).lower()}**.",
            "",
        ]
    )
    for name, passed in gate["checks"].items():
        lines.append(f"- {name}: {str(passed).lower()}")
    lines.extend(
        [
            "",
            "Pair rows share cells, so these are point estimates rather than independent-pair confidence intervals. Passing would only justify a separate final-model and prediction-commitment protocol; it does not authorize Tongji truth access or change A44R2.",
            "",
            "Scientific increments remain source=0, comparable=0, model-ready=0, holdout=0.",
        ]
    )
    return "\n".join(lines) + "\n"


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
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a61_stdout.log",
    )
    parser.add_argument(
        "--stderr-path",
        type=Path,
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a61_stderr.log",
    )
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    protocol = json.loads((root / PROTOCOL_REL).read_text(encoding="utf-8"))
    lock = json.loads((root / LOCK_REL).read_text(encoding="utf-8"))
    exact = _validate_implementation(root, protocol, lock)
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
        _verify_exact_inputs(root, exact)
        rows_by_source = {}
        qc_by_source = {}
        all_features: list[dict[str, Any]] = []
        for source, item in exact.items():
            rows, qc = a61.load_rows(
                root / item["prefix_path"], root / item["endpoint_path"], source
            )
            rows_by_source[source] = rows
            qc_by_source[source] = qc
            all_features.extend(a61.feature_records(rows))
        result = a61.run_lodo(rows_by_source, qc_by_source)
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
        _write_json(
            reservation.inprogress_directory / "aggregate_pairwise_lodo.json",
            aggregate,
        )
        _write_jsonl(
            reservation.inprogress_directory / "pair_predictions.jsonl", predictions
        )
        _write_jsonl(
            reservation.inprogress_directory / "feature_records.jsonl", all_features
        )
        _write_text(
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
                "source_gate_increment": 0,
                "analysis_eligible_comparable_increment": 0,
                "model_ready_increment": 0,
                "interval_holdout_increment": 0,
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
            _write_json(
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
