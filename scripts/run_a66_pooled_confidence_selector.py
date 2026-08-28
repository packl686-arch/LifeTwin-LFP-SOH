"""Run the locked A66 confidence selector over immutable A65 OOF pairs."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from typing import Any

from lifetwin.experiments.a66_pooled_confidence_selector import (
    evaluate_fixed_selector,
    load_pair_rows,
)
from lifetwin.experiments.run_reservation import (
    finalize_run,
    reserve_run,
    verify_finalized_run,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A66_POOLED_CONFIDENCE_SELECTOR_20260828.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A66_POOLED_CONFIDENCE_SELECTOR_IMPLEMENTATION_LOCK_20260828.json"
)
RUN_ID = "A66_POOLED_CONFIDENCE_SELECTOR_A1_20260828"
RUN_BASENAME = "a66_pooled_confidence_selector_a1"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _canonical(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def _write_json(path: Path, value: object) -> None:
    payload = _canonical(value)
    with path.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(
                json.dumps(
                    row,
                    ensure_ascii=False,
                    sort_keys=True,
                    separators=(",", ":"),
                    allow_nan=False,
                )
            )
            stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def _write_text(path: Path, text: str) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text.rstrip() + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def _validate(root: Path, protocol: dict[str, Any], lock: dict[str, Any]) -> Path:
    expected = "LIFETWIN_Q1_V2_1_A66_POOLED_CONFIDENCE_SELECTOR_20260828"
    if protocol.get("protocol_id") != expected or lock.get("protocol_id") != expected:
        raise RuntimeError("A66 protocol/lock identity drift")
    if protocol.get("status") != "post_a65_result_informed_fixed_selector_preexecution":
        raise RuntimeError("A66 protocol status drift")
    if protocol.get("scientific_scope", {}).get("execution_authorized") is not True:
        raise RuntimeError("A66 execution is not authorized")
    if lock.get("protocol_sha256") != _sha256(root / PROTOCOL_REL):
        raise RuntimeError("A66 protocol hash drift")
    for role, item in lock.get("bindings", {}).items():
        path = root / item["path"]
        if not path.is_file() or _sha256(path) != item["sha256"]:
            raise RuntimeError(f"A66 implementation binding drift: {role}")
    parent = protocol["parent_A65"]
    for path_key, hash_key in (
        ("COMPLETE_path", "COMPLETE_sha256"),
        ("PAYLOAD_MANIFEST_path", "PAYLOAD_MANIFEST_sha256"),
        ("pair_predictions_path", "pair_predictions_sha256"),
    ):
        path = root / parent[path_key]
        if not path.is_file() or _sha256(path) != parent[hash_key]:
            raise RuntimeError(f"A66 parent binding drift: {path_key}")
    return root / parent["pair_predictions_path"]


def _report(result: dict[str, Any]) -> str:
    lines = [
        "# A66 fixed pooled-confidence development selector",
        "",
        "> Post-A65 result-informed development result. The 0.10 margin was chosen after inspecting A65 development behavior. This is not preregistered, external, independent, or confirmatory evidence.",
        "",
        f"- Advance gate: **{'PASS' if result['advance_gate']['passed'] else 'FAIL'}**",
        f"- Issued families: {', '.join(result['issued_source_families']) or 'none'}",
        f"- Rejected families: {', '.join(result['rejected_source_families']) or 'none'}",
        "",
        "| Held-out family | Decision | Pairs | Accepted | Coverage | Accuracy | AUC | Log loss | Unselective accuracy |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for fold in result["folds"]:
        primary = fold["primary_pooled_logistic"]
        unselective = fold["unselective_pooled_logistic"]
        def fmt(value: Any) -> str:
            return "NA" if value is None else f"{value:.4f}"
        lines.append(
            f"| {fold['held_out_source']} | {fold['family_decision']} | {fold['identifiable_pair_count']} | {fold['accepted_pair_count']} | {fold['coverage']:.4f} | {fmt(primary['pair_accuracy'])} | {fmt(primary['pair_auc'])} | {fmt(primary['pair_log_loss'])} | {fmt(unselective['pair_accuracy'])} |"
        )
    lines.extend(
        [
            "",
            "## Issued-family macro metrics on identical accepted pairs",
            "",
            "| Model | Accuracy | AUC | Log loss |",
            "|---|---:|---:|---:|",
        ]
    )
    for model, metrics in result["issued_family_macro_metrics_on_same_accepted_pairs"].items():
        lines.append(
            f"| {model} | {metrics['pair_accuracy']:.4f} | {metrics['pair_auc']:.4f} | {metrics['pair_log_loss']:.4f} |"
        )
    lines.extend(
        [
            "",
            "## Boundary",
            "",
            "A66 is a positive development result, not the paper's independent validation. Tongji remains a consumed failed holdout and was not reused. RWTH was not read. Passing can only authorize a new immutable four-source final model and a prediction commitment generated before one-time RWTH truth scoring.",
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
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a66_stdout.log",
    )
    parser.add_argument(
        "--stderr-path",
        type=Path,
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a66_stderr.log",
    )
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    protocol = json.loads((root / PROTOCOL_REL).read_text(encoding="utf-8"))
    lock = json.loads((root / LOCK_REL).read_text(encoding="utf-8"))
    input_path = _validate(root, protocol, lock)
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
        rows = load_pair_rows(input_path)
        result = evaluate_fixed_selector(rows)
        decisions = result.pop("pair_decisions")
        aggregate = {
            "schema_version": "lifetwin.a66.pooled_confidence_selector.aggregate.v1",
            "protocol_id": protocol["protocol_id"],
            "run_id": RUN_ID,
            "computation_status": "completed_post_result_positive_development_selector",
            **result,
            "current_source_gate_increment": 0,
            "current_comparable_increment": 0,
            "current_model_ready_increment": 0,
            "interval_holdout_increment": 0,
            "current_pointer_unchanged": "A44R2",
            "development_model_refit_performed": False,
            "A65_frozen_OOF_predictions_reused": True,
            "tongji_any_access": False,
            "rwth_any_access": False,
        }
        _write_json(reservation.inprogress_directory / "aggregate_confidence_selector.json", aggregate)
        _write_jsonl(reservation.inprogress_directory / "pair_decisions.jsonl", decisions)
        _write_text(reservation.inprogress_directory / "confidence_selector_report.md", _report(aggregate))
        terminal = finalize_run(
            reservation,
            status="COMPLETE",
            details={
                "computation_status": aggregate["computation_status"],
                "advance_gate_passed": aggregate["advance_gate"]["passed"],
                "scientific_evidence_increment": 0,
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
