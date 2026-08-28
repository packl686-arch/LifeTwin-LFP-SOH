"""Run the locked A65 four-source pairwise LODO/OOD development benchmark."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from typing import Any

from lifetwin.experiments.a65_four_source_pairwise_ood_lodo import (
    feature_records,
    load_farasis_common_rows,
    load_p100_common_rows,
    run_four_source_lodo,
)
from lifetwin.experiments.run_reservation import (
    finalize_run,
    reserve_run,
    verify_finalized_run,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A65_FOUR_SOURCE_PAIRWISE_OOD_LODO_20260828.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A65_FOUR_SOURCE_PAIRWISE_OOD_LODO_IMPLEMENTATION_LOCK_20260828.json"
)
RUN_ID = "A65_FOUR_SOURCE_PAIRWISE_OOD_LODO_A1_20260828"
RUN_BASENAME = "a65_four_source_pairwise_ood_lodo_a1"
FARASIS_SOURCE = "FARASIS_COMMERCIAL_NMC"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _canonical(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode(
        "utf-8"
    )


def _write_json(path: Path, value: object) -> None:
    payload = _canonical(value)
    with path.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
            stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def _write_text(path: Path, text: str) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text.rstrip() + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def _validate_lock(root: Path, protocol: dict[str, Any], lock: dict[str, Any]) -> None:
    expected_id = "LIFETWIN_Q1_V2_1_A65_FOUR_SOURCE_PAIRWISE_OOD_LODO_20260828"
    if protocol.get("protocol_id") != expected_id:
        raise RuntimeError("A65 protocol id drift")
    if protocol.get("status") != "post_a64_result_informed_four_source_development_lock_preexecution":
        raise RuntimeError("A65 protocol status drift")
    scope = protocol.get("scientific_scope", {})
    if scope.get("execution_authorized") is not True:
        raise RuntimeError("A65 development execution is not authorized")
    if scope.get("tongji_truth_accessed") is not False or scope.get("rwth_truth_access_authorized") is not False:
        raise RuntimeError("A65 holdout firewall drift")
    if lock.get("protocol_id") != expected_id:
        raise RuntimeError("A65 lock protocol id drift")
    if lock.get("protocol_sha256") != _sha256(root / PROTOCOL_REL):
        raise RuntimeError("A65 protocol hash drift")
    bindings = lock.get("bindings")
    if not isinstance(bindings, dict):
        raise RuntimeError("A65 lock bindings are malformed")
    for role, item in bindings.items():
        path = root / item["path"]
        if not path.is_file() or _sha256(path) != item["sha256"]:
            raise RuntimeError(f"A65 implementation binding drift: {role}")


def _verify_inputs(root: Path, exact: dict[str, Any]) -> None:
    if set(exact) != {
        "MATR_A123_FASTCHARGE",
        "MICHIGAN_BATTERY_LAB_NMC",
        "UCONN_ISU_ILCC_AGING",
        FARASIS_SOURCE,
    }:
        raise RuntimeError("A65 exact source-family set drift")
    for source, item in exact.items():
        if source == FARASIS_SOURCE:
            path = Path(item["archive_path"])
            if not path.is_file() or path.stat().st_size != item["archive_size_bytes"]:
                raise RuntimeError("A65 Farasis archive identity drift")
            if _sha256(path) != item["archive_sha256"]:
                raise RuntimeError("A65 Farasis archive hash drift")
            continue
        for path_key, hash_key in (
            ("prefix_path", "prefix_sha256"),
            ("endpoint_path", "endpoint_sha256"),
        ):
            path = root / item[path_key]
            if not path.is_file() or _sha256(path) != item[hash_key]:
                raise RuntimeError(f"A65 exact input drift: {source}/{path_key}")


def _report(result: dict[str, Any]) -> str:
    lines = [
        "# A65 four-source pairwise LODO/OOD development benchmark",
        "",
        "> Development-only, post-A64 result-informed evidence. Tongji is consumed and was not reused; RWTH remained unopened. This is not external or confirmatory validation.",
        "",
        "## Outcome",
        "",
        f"- Advance gate: **{'PASS' if result['advance_gate']['passed'] else 'FAIL'}**",
        f"- Issued held-out families: {', '.join(result['issued_source_families']) or 'none'}",
        f"- Rejected held-out families: {', '.join(result['rejected_source_families']) or 'none'}",
        "",
        "## Held-out source-family results",
        "",
        "| Held-out family | At-risk cells | Identifiable pairs | Decision | Accepted | Coverage | Accuracy | AUC | Log loss | Unselective accuracy |",
        "|---|---:|---:|---|---:|---:|---:|---:|---:|---:|",
    ]
    for fold in result["folds"]:
        primary = fold["primary_selective_metrics"]
        unselective = fold["unselective_expert_metrics"]
        def fmt(value: Any) -> str:
            return "NA" if value is None else f"{value:.4f}"
        lines.append(
            "| {source} | {cells} | {pairs} | {decision} | {accepted} | {coverage} | {accuracy} | {auc} | {loss} | {unselected} |".format(
                source=fold["held_out_source"],
                cells=fold["at_risk_row_count"],
                pairs=fold["identifiable_pair_count"],
                decision=fold["family_decision"],
                accepted=primary["accepted_pair_count"],
                coverage=fmt(primary["coverage"]),
                accuracy=fmt(primary["pair_accuracy"]),
                auc=fmt(primary["pair_auc"]),
                loss=fmt(primary["pair_log_loss"]),
                unselected=fmt(unselective["pair_accuracy"]),
            )
        )
    lines.extend(
        [
            "",
            "## Strong baseline family-macro results",
            "",
            "| Model | Accuracy | AUC | Log loss |",
            "|---|---:|---:|---:|",
        ]
    )
    for model_id, metrics in result["strong_baseline_family_macro_metrics"].items():
        lines.append(
            f"| {model_id} | {metrics['pair_accuracy']:.4f} | {metrics['pair_auc']:.4f} | {metrics['pair_log_loss']:.4f} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation boundary",
            "",
            "All pair labels are identified within a source using interval/right-censor bounds. Lifetime-coordinate magnitudes are never pooled. Pair rows share physical cells and are not independent inferential replicates. Passing can only justify a separately frozen final-model and RWTH prediction commitment; it never authorizes direct RWTH truth access.",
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
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a65_stdout.log",
    )
    parser.add_argument(
        "--stderr-path",
        type=Path,
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a65_stderr.log",
    )
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    protocol = json.loads((root / PROTOCOL_REL).read_text(encoding="utf-8"))
    lock = json.loads((root / LOCK_REL).read_text(encoding="utf-8"))
    _validate_lock(root, protocol, lock)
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
        exact = protocol["exact_input_bindings"]
        _verify_inputs(root, exact)
        rows_by_source: dict[str, list[Any]] = {}
        qc_by_source: dict[str, Any] = {}
        all_features: list[dict[str, Any]] = []
        for source, item in exact.items():
            if source == FARASIS_SOURCE:
                rows, qc = load_farasis_common_rows(Path(item["archive_path"]))
            else:
                rows, qc = load_p100_common_rows(
                    root / item["prefix_path"], root / item["endpoint_path"], source
                )
            rows_by_source[source] = rows
            qc_by_source[source] = qc
            all_features.extend(feature_records(rows))
        result = run_four_source_lodo(rows_by_source, qc_by_source)
        predictions = result.pop("pair_predictions")
        aggregate = {
            "schema_version": "lifetwin.a65.four_source_pairwise_ood_lodo.aggregate.v1",
            "protocol_id": protocol["protocol_id"],
            "run_id": RUN_ID,
            "computation_status": "completed_post_a64_four_source_development_lodo",
            **result,
            "current_source_gate_increment": 0,
            "current_comparable_increment": 0,
            "current_model_ready_increment": 0,
            "interval_holdout_increment": 0,
            "current_pointer_unchanged": "A44R2",
            "development_model_training_performed": True,
            "prediction_commitment_created": False,
            "tongji_any_access": False,
            "rwth_any_access": False,
        }
        _write_json(reservation.inprogress_directory / "aggregate_four_source_lodo.json", aggregate)
        _write_jsonl(reservation.inprogress_directory / "pair_predictions.jsonl", predictions)
        _write_jsonl(reservation.inprogress_directory / "feature_records.jsonl", all_features)
        _write_text(reservation.inprogress_directory / "four_source_lodo_report.md", _report(aggregate))
        terminal = finalize_run(
            reservation,
            status="COMPLETE",
            details={
                "computation_status": aggregate["computation_status"],
                "advance_gate_passed": aggregate["advance_gate"]["passed"],
                "scientific_evidence_increment": 0,
                "development_model_training_performed": True,
                "tongji_any_access": False,
                "rwth_any_access": False,
                "current_state_unchanged": True,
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
                    "tongji_any_access": False,
                    "rwth_any_access": False,
                    "current_state_unchanged": True,
                },
            )
            finalize_run(
                reservation,
                status="FAILED",
                details={
                    "computation_status": "failed_closed",
                    "scientific_evidence_increment": 0,
                    "tongji_any_access": False,
                    "rwth_any_access": False,
                    "current_state_unchanged": True,
                },
            )
        raise


if __name__ == "__main__":
    raise SystemExit(main())
