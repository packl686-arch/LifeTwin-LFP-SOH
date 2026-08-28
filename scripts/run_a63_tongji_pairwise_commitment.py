"""Fit the frozen final experts, then open Tongji p100 prefix and commit predictions."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import run_a61_interval_pairwise_lodo as base

from lifetwin.experiments import a63_tongji_pairwise_commitment as a63
from lifetwin.experiments.run_reservation import (
    finalize_run,
    reserve_run,
    verify_finalized_run,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A63_TONGJI_PAIRWISE_PREDICTION_COMMITMENT_20260827.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A63_TONGJI_PAIRWISE_PREDICTION_COMMITMENT_IMPLEMENTATION_LOCK_20260827.json"
)
RUN_ID = "A63_TONGJI_PAIRWISE_PREDICTION_COMMITMENT_A1_20260827"
RUN_BASENAME = "a63_tongji_pairwise_prediction_commitment_a1"


def _bundle_hash(lock: dict[str, Any]) -> str:
    payload = {
        "bindings": lock["bindings"],
        "development_inputs": lock["development_input_bindings"],
        "sealed_prefix_expected": lock["sealed_prefix_expected"],
        "runtime": lock["runtime"],
    }
    return hashlib.sha256(base._canonical(payload)).hexdigest()


def _validate_preaccess(
    root: Path, protocol: dict[str, Any], lock: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, str]]:
    expected_id = (
        "LIFETWIN_Q1_V2_1_A63_TONGJI_PAIRWISE_PREDICTION_COMMITMENT_20260827"
    )
    if protocol.get("protocol_id") != expected_id or lock.get("protocol_id") != expected_id:
        raise RuntimeError("A63 protocol/lock identity drift")
    if protocol.get("status") != "final_model_and_tongji_prefix_commitment_lock_preaccess":
        raise RuntimeError("A63 protocol status drift")
    scope = protocol.get("scientific_scope", {})
    if scope.get("tongji_prefix_p100_open_authorized_after_implementation_lock") is not True:
        raise RuntimeError("A63 prefix opening is not authorized")
    if scope.get("tongji_truth_open_authorized_by_a63") is not False:
        raise RuntimeError("A63 truth firewall is not closed")
    if lock.get("protocol_sha256") != base._sha(root / PROTOCOL_REL):
        raise RuntimeError("A63 protocol hash drift")
    if lock.get("runtime") != base._runtime():
        raise RuntimeError("A63 runtime drift")
    if _bundle_hash(lock) != lock.get("implementation_bundle_sha256"):
        raise RuntimeError("A63 implementation bundle drift")
    for role, item in lock.get("bindings", {}).items():
        path = root / item["path"]
        if not path.is_file() or base._sha(path) != item["sha256"]:
            raise RuntimeError(f"A63 implementation/evidence binding drift: {role}")
    sealed = lock.get("sealed_prefix_expected", {})
    if sealed.get("actual_hash_read_during_freeze") is not False:
        raise RuntimeError("A63 lock falsely reports prefix preaccess")
    if sealed.get("path") != protocol["tongji_prefix_binding"]["prefix_path"]:
        raise RuntimeError("A63 sealed prefix path drift")
    if sealed.get("expected_sha256") != protocol["tongji_prefix_binding"]["prefix_sha256"]:
        raise RuntimeError("A63 sealed prefix expected hash drift")
    return lock["development_input_bindings"], sealed


def _report(summary: dict[str, Any], qc: dict[str, Any]) -> str:
    return "\n".join(
        [
            "# A63 Tongji pairwise prediction commitment",
            "",
            "The final three source-specific early10 experts were fitted and written before the Tongji p100 prefix bytes were opened. The package contains no outcomes. Tongji truth, L80, follow-up, censoring status, and scores were not accessed.",
            "",
            f"- p100 prefix cells: {summary['target_cell_count']}",
            f"- all unordered committed pairs: {summary['all_unordered_pair_count']}",
            f"- accepted pairs at unanimous margin 0.10: {summary['accepted_pair_count']}",
            f"- prefix-only coverage: {summary['prefix_only_pair_coverage']:.6f}",
            f"- family decision: **{summary['source_family_decision']}**",
            f"- chemistry counts: {json.dumps(qc['chemistry_cell_counts'], ensure_ascii=False, sort_keys=True)}",
            "",
            "This is a prediction commitment, not a validation result. A separate custody scorer may open truth only if the family decision is `issue_selected_pairs`, and only under the scoring rules already frozen in A63.",
            "",
        ]
    )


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
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a63_stdout.log",
    )
    parser.add_argument(
        "--stderr-path",
        type=Path,
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a63_stderr.log",
    )
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    protocol = json.loads((root / PROTOCOL_REL).read_text(encoding="utf-8"))
    lock = json.loads((root / LOCK_REL).read_text(encoding="utf-8"))
    development_inputs, sealed_prefix = _validate_preaccess(root, protocol, lock)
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
        base._verify_exact_inputs(root, development_inputs)
        rows_by_source = {}
        development_qc = {}
        for source, item in development_inputs.items():
            rows, qc = a63.load_development_rows(
                root / item["prefix_path"], root / item["endpoint_path"], source
            )
            rows_by_source[source] = rows
            development_qc[source] = qc
        model_records, fitted_experts = a63.fit_final_experts(rows_by_source)
        model_payload = {
            "schema_version": 1,
            "protocol_id": protocol["protocol_id"],
            "run_id": RUN_ID,
            "model_id": "A63_THREE_SOURCE_EARLY10_PAIRWISE_EXPERT_ENSEMBLE",
            "experts": model_records,
            "development_qc": development_qc,
            "fixed_c": 0.01,
            "primary_margin": 0.10,
            "minimum_family_coverage_to_issue": 0.20,
            "fit_completed_before_tongji_prefix_open": True,
            "tongji_prefix_accessed_at_model_write": False,
            "tongji_truth_accessed": False,
            "model_reselection_after_target_prefix": False,
        }
        model_path = reservation.inprogress_directory / "locked_final_model.json"
        base._write_json(model_path, model_payload)
        model_sha256 = base._sha(model_path)
        base._write_json(
            reservation.inprogress_directory / "MODEL_FIT_BEFORE_PREFIX_ACCESS.json",
            {
                "schema_version": 1,
                "run_id": RUN_ID,
                "locked_final_model_path": "locked_final_model.json",
                "locked_final_model_sha256": model_sha256,
                "tongji_prefix_accessed": False,
                "tongji_truth_accessed": False,
            },
        )

        prefix_path = root / sealed_prefix["path"]
        if base._sha(prefix_path) != sealed_prefix["expected_sha256"]:
            raise RuntimeError("A63 Tongji prefix hash drift after RUN_STARTED/model fit")
        binding = protocol["tongji_prefix_binding"]
        prefixes, prefix_qc = a63.load_tongji_prefix(
            prefix_path,
            expected_rows=int(binding["expected_rows"]),
            expected_cells=int(binding["expected_cells"]),
        )
        summary, cell_rows, pair_rows = a63.create_commitment(
            prefixes, fitted_experts
        )
        cell_path = reservation.inprogress_directory / "cell_risk_scores.jsonl"
        pair_path = (
            reservation.inprogress_directory / "pairwise_prediction_commitment.jsonl"
        )
        base._write_jsonl(cell_path, cell_rows)
        base._write_jsonl(pair_path, pair_rows)
        commitment_payload = {
            "schema_version": 1,
            "commitment_id": "A63_TONGJI_P100_PAIRWISE_COMMITMENT_20260827",
            "protocol_id": protocol["protocol_id"],
            "run_id": RUN_ID,
            **summary,
            "locked_final_model": {
                "path": "locked_final_model.json",
                "sha256": model_sha256,
            },
            "cell_risk_scores": {
                "path": "cell_risk_scores.jsonl",
                "sha256": base._sha(cell_path),
            },
            "pairwise_predictions": {
                "path": "pairwise_prediction_commitment.jsonl",
                "sha256": base._sha(pair_path),
            },
            "tongji_prefix_binding": {
                "path": sealed_prefix["path"],
                "sha256": sealed_prefix["expected_sha256"],
                "package_manifest_sha256": binding["package_manifest_sha256"],
                "feature_schema_sha256": binding["feature_schema_sha256"],
            },
            "prefix_qc": prefix_qc,
            "model_reselection_after_prefix_open": False,
            "tongji_truth_accessed": False,
            "scoring_performed": False,
            "scientific_evidence_increment_before_score": 0,
        }
        base._write_json(
            reservation.inprogress_directory / "prediction_commitment.json",
            commitment_payload,
        )
        base._write_json(
            reservation.inprogress_directory / "prefix_access_receipt.json",
            {
                "schema_version": 1,
                "run_id": RUN_ID,
                "accessed_path": sealed_prefix["path"],
                "verified_sha256": sealed_prefix["expected_sha256"],
                "fields_accessed": list(a63.PREFIX_COLUMNS),
                "outcome_or_followup_fields_accessed": False,
                "tongji_truth_accessed": False,
                "model_fit_checkpoint_sha256": model_sha256,
            },
        )
        base._write_text(
            reservation.inprogress_directory / "prediction_commitment_report.md",
            _report(commitment_payload, prefix_qc),
        )
        truth_scoring_eligible = (
            summary["source_family_decision"] == "issue_selected_pairs"
        )
        terminal = finalize_run(
            reservation,
            status="COMPLETE",
            details={
                "computation_status": "completed_final_model_and_prefix_only_prediction_commitment",
                "prediction_commitment_created": True,
                "prefix_only_family_decision": summary["source_family_decision"],
                "truth_scoring_eligible_under_frozen_a63_rule": truth_scoring_eligible,
                "tongji_prefix_accessed": True,
                "tongji_truth_accessed": False,
                "scoring_performed": False,
                "scientific_evidence_increment": 0,
                "current_state_unchanged": True,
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
                    "tongji_truth_accessed": False,
                },
            )
            finalize_run(
                reservation,
                status="FAILED",
                details={
                    "computation_status": "failed_closed",
                    "scientific_evidence_increment": 0,
                    "tongji_truth_accessed": False,
                    "scoring_performed": False,
                    "current_state_unchanged": True,
                },
            )
        raise


if __name__ == "__main__":
    raise SystemExit(main())
