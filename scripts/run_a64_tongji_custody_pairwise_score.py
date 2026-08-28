"""Run the one-time A64 Tongji custody scorer and return aggregate evidence only."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import run_a61_interval_pairwise_lodo as base

from lifetwin.data.tongji_prefix_package import verify_tongji_snapshot
from lifetwin.experiments import a64_tongji_custody_pairwise_score as a64
from lifetwin.experiments.run_reservation import (
    finalize_run,
    reserve_run,
    verify_finalized_run,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A64_TONGJI_CUSTODY_PAIRWISE_SCORE_20260827.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A64_TONGJI_CUSTODY_PAIRWISE_SCORE_IMPLEMENTATION_LOCK_20260827.json"
)
RUN_ID = "A64_TONGJI_CUSTODY_PAIRWISE_SCORE_A1_20260827"
RUN_BASENAME = "a64_tongji_custody_pairwise_score_a1"


def _bundle_hash(lock: dict[str, Any]) -> str:
    payload = {
        "bindings": lock["bindings"],
        "evidence_bindings": lock["evidence_bindings"],
        "external_expected": lock["external_expected"],
        "runtime": lock["runtime"],
    }
    return hashlib.sha256(base._canonical(payload)).hexdigest()


def _validate_preaccess(
    root: Path, protocol: dict[str, Any], lock: dict[str, Any]
) -> None:
    expected = "LIFETWIN_Q1_V2_1_A64_TONGJI_CUSTODY_PAIRWISE_SCORE_20260827"
    if protocol.get("protocol_id") != expected or lock.get("protocol_id") != expected:
        raise RuntimeError("A64 protocol/lock identity drift")
    if protocol.get("status") != "one_time_process_sealed_truth_score_lock_preaccess":
        raise RuntimeError("A64 protocol status drift")
    authorization = protocol.get("execution_authorization", {})
    if authorization.get("A64_execution_authorized_after_implementation_lock_and_RUN_STARTED") is not True:
        raise RuntimeError("A64 execution is not authorized")
    if authorization.get("truth_open_before_A64_RUN_STARTED") is not False:
        raise RuntimeError("A64 truth firewall sequence changed")
    if lock.get("protocol_sha256") != base._sha(root / PROTOCOL_REL):
        raise RuntimeError("A64 protocol hash drift")
    if lock.get("runtime") != base._runtime():
        raise RuntimeError("A64 runtime drift")
    if _bundle_hash(lock) != lock.get("implementation_bundle_sha256"):
        raise RuntimeError("A64 implementation bundle drift")
    for group in ("bindings", "evidence_bindings"):
        for role, item in lock.get(group, {}).items():
            path = Path(item["path"])
            if not path.is_absolute():
                path = root / path
            if not path.is_file() or base._sha(path) != item["sha256"]:
                raise RuntimeError(f"A64 binding drift: {group}/{role}")


def _archive_rules(protocol: dict[str, Any]) -> tuple[dict[str, Any], dict[str, int]]:
    rule_path = ROOT / protocol["frozen_truth_sources"]["qualification_rule_path"]
    rule = json.loads(rule_path.read_text(encoding="utf-8"))
    strata = rule.get("archive_strata")
    if not isinstance(strata, dict) or len(strata) != 3:
        raise RuntimeError("Tongji qualification archive strata changed")
    chemistry_domains = {
        "Dataset_1_NCA_battery.zip": "nca",
        "Dataset_2_NCM_battery.zip": "ncm",
        "Dataset_3_NCM_NCA_battery.zip": "ncm_nca_blend",
    }
    archive_rules = {}
    for name, item in strata.items():
        archive_rules[name] = {
            **item,
            "chemistry_domain": chemistry_domains[name],
        }
    expected_counts = {
        "Dataset_1_NCA_battery.zip": 66,
        "Dataset_2_NCM_battery.zip": 55,
        "Dataset_3_NCM_NCA_battery.zip": 9,
    }
    return archive_rules, expected_counts


def _report(aggregate: dict[str, Any]) -> str:
    score = aggregate["score"]
    selective = score["selective_metrics"]
    unselective = score["unselective_metrics"]
    truth = aggregate["truth_qc"]
    gate = "PASSED" if score["advance_gate_passed"] else "FAILED"
    return "\n".join(
        [
            "# A64 Tongji process-sealed pairwise score",
            "",
            "This is a one-time, aggregate-exposed, process-sealed internal holdout score. It is not independent external or third-party blinded validation.",
            "",
            f"- committed p100 cells: {truth['truth_row_count']}",
            f"- observed threshold crossings: {truth['event_count']}",
            f"- right-censored cells: {truth['right_censored_count']}",
            f"- truth-identifiable pairs: {score['truth_identifiable_pair_count']}",
            f"- accepted identifiable pairs: {score['accepted_truth_identifiable_pair_count']}",
            f"- identifiable-pair coverage: {score['truth_identifiable_pair_coverage']:.6f}",
            f"- selective accuracy: {selective['accuracy']:.6f}" if selective else "- selective accuracy: NA",
            f"- selective AUC: {selective['auc']:.6f}" if selective and selective['auc'] is not None else "- selective AUC: NA",
            f"- selective log loss: {selective['log_loss']:.6f}" if selective else "- selective log loss: NA",
            f"- unselective accuracy: {unselective['accuracy']:.6f}",
            f"- unselective AUC: {unselective['auc']:.6f}" if unselective['auc'] is not None else "- unselective AUC: NA",
            f"- selective risk improvement: {score['selective_risk_improvement_vs_unselective']:.6f}" if score['selective_risk_improvement_vs_unselective'] is not None else "- selective risk improvement: NA",
            f"- frozen advance gate: **{gate}**",
            "",
            "No raw identity, individual truth, or pair truth label was exported to the modeling workspace. No model, threshold, or rejection rule was changed after truth access.",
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
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a64_stdout.log",
    )
    parser.add_argument(
        "--stderr-path",
        type=Path,
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a64_stderr.log",
    )
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    protocol = json.loads((root / PROTOCOL_REL).read_text(encoding="utf-8"))
    lock = json.loads((root / LOCK_REL).read_text(encoding="utf-8"))
    _validate_preaccess(root, protocol, lock)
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
    stage = "RUN_STARTED"
    truth_accessed = False
    restricted_truth_written = False
    try:
        commitment = protocol["immutable_A63_commitment"]
        a63_directory = root / commitment["directory"]
        verify_finalized_run(a63_directory)
        summary = json.loads(
            (root / commitment["commitment_summary_path"]).read_text(encoding="utf-8")
        )
        if summary.get("source_family_decision") != commitment["required_family_decision"]:
            raise RuntimeError("A63 family was not issued under the frozen prefix rule")
        if summary.get("scoring_performed") is not False or summary.get("tongji_truth_accessed") is not False:
            raise RuntimeError("A63 commitment truth boundary changed")

        stage = "raw_snapshot_and_custody_hash_verification"
        truth_source = protocol["frozen_truth_sources"]
        raw_root = Path(truth_source["raw_root"])
        verified_archives = verify_tongji_snapshot(
            raw_root, root / truth_source["snapshot_path"]
        )
        custody_manifest_path = Path(truth_source["custody_manifest_path"])
        if a64.sha256_file(custody_manifest_path) != truth_source["custody_manifest_sha256"]:
            raise RuntimeError("Tongji custody manifest hash changed")
        custody_manifest = json.loads(custody_manifest_path.read_text(encoding="utf-8"))
        if custody_manifest.get("opaque_id_map_sha256") != truth_source["opaque_map_expected_sha256"]:
            raise RuntimeError("Tongji custody manifest map binding changed")

        stage = "commitment_load"
        committed_pairs, committed_cells = a64.load_committed_pairs(
            root / commitment["pair_commitment_path"],
            expected_pair_count=int(commitment["all_unordered_pair_count"]),
            expected_accepted_count=int(commitment["accepted_pair_count"]),
        )
        if len(committed_cells) != int(commitment["target_cell_count"]):
            raise RuntimeError("A63 committed cell count changed")

        stage = "custody_map_and_raw_truth_access"
        truth_accessed = True
        custody_map = a64.load_custody_map(
            Path(truth_source["custody_directory"])
            / truth_source["opaque_map_filename"],
            expected_sha256=truth_source["opaque_map_expected_sha256"],
        )
        archive_rules, expected_counts = _archive_rules(protocol)
        archive_paths = {name: raw_root / name for name in archive_rules}
        truth_rows, truth_qc = a64.derive_truth_rows(
            archive_paths=archive_paths,
            archive_rules=archive_rules,
            expected_member_counts=expected_counts,
            custody_map=custody_map,
            committed_cells=committed_cells,
        )
        prior = truth_source["known_prior_aggregate_exposure"]
        if (
            truth_qc["truth_row_count"] != int(prior["p100_at_risk_cells"])
            or truth_qc["event_count"] != int(prior["p100_observed_events"])
            or truth_qc["right_censored_count"] != int(prior["p100_right_censored"])
        ):
            raise RuntimeError("A64 truth counts disagree with prior aggregate qualification")

        stage = "restricted_truth_write"
        truth_receipt = a64.write_restricted_truth_package(
            Path(truth_source["restricted_truth_output_directory"]),
            truth_rows=truth_rows,
            provenance={
                "protocol_id": protocol["protocol_id"],
                "run_id": RUN_ID,
                "A63_commitment_sha256": commitment["commitment_summary_sha256"],
                "A63_pair_commitment_sha256": commitment["pair_commitment_sha256"],
                "snapshot_sha256": truth_source["snapshot_sha256"],
                "verified_raw_archive_sha256": verified_archives,
                "opaque_map_sha256": truth_source["opaque_map_expected_sha256"],
            },
        )
        restricted_truth_written = True

        stage = "aggregate_score"
        score = a64.score_commitment(committed_pairs, truth_rows)
        aggregate = {
            "schema_version": 1,
            "protocol_id": protocol["protocol_id"],
            "run_id": RUN_ID,
            "result_role": "one_time_process_sealed_internal_holdout_pairwise_score",
            "A63_commitment_id": summary["commitment_id"],
            "A63_commitment_sha256": commitment["commitment_summary_sha256"],
            "truth_qc": truth_qc,
            "score": score,
            "truth_custody_receipt": {
                "truth_file_sha256": truth_receipt["truth_file_sha256"],
                "truth_manifest_sha256": truth_receipt["truth_manifest_sha256"],
                "truth_row_count": truth_receipt["truth_row_count"],
                "individual_truth_path_exported": False,
                "individual_truth_exported_to_workspace": False,
            },
            "model_or_threshold_changed_after_truth": False,
            "training_or_model_selection_performed": False,
            "independent_external_validation": False,
            "scientific_increment": {
                "truth_scored_process_sealed_internal_holdout_family": int(
                    score["advance_gate_passed"]
                ),
                "independent_external_holdout_family": 0,
                "current_comparable_development_family": 0,
                "current_model_ready_development_family": 0,
            },
        }
        base._write_json(
            reservation.inprogress_directory / "aggregate_pairwise_score.json",
            aggregate,
        )
        base._write_json(
            reservation.inprogress_directory / "truth_access_receipt.json",
            {
                "schema_version": 1,
                "protocol_id": protocol["protocol_id"],
                "run_id": RUN_ID,
                "truth_access_occurred_after_RUN_STARTED": True,
                "verified_raw_archive_sha256": verified_archives,
                "custody_manifest_sha256": truth_source["custody_manifest_sha256"],
                "opaque_map_sha256": truth_source["opaque_map_expected_sha256"],
                "restricted_truth_file_sha256": truth_receipt["truth_file_sha256"],
                "restricted_truth_manifest_sha256": truth_receipt["truth_manifest_sha256"],
                "raw_identity_exported_to_workspace": False,
                "individual_truth_exported_to_workspace": False,
                "truth_feedback_to_modeling_path": False,
            },
        )
        base._write_text(
            reservation.inprogress_directory / "pairwise_score_report.md",
            _report(aggregate),
        )
        terminal = finalize_run(
            reservation,
            status="COMPLETE",
            details={
                "computation_status": "completed_one_time_process_sealed_internal_holdout_score",
                "advance_gate_passed": score["advance_gate_passed"],
                "truth_scored_process_sealed_internal_holdout_family_increment": int(
                    score["advance_gate_passed"]
                ),
                "independent_external_holdout_family_increment": 0,
                "tongji_truth_accessed": True,
                "individual_truth_exported_to_workspace": False,
                "model_or_threshold_changed_after_truth": False,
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
                    "protocol_id": protocol["protocol_id"],
                    "run_id": RUN_ID,
                    "computation_status": "failed_closed",
                    "failure_stage": stage,
                    "exception_type": type(error).__name__,
                    "exception_message": str(error),
                    "tongji_truth_accessed": truth_accessed,
                    "restricted_truth_written_outside_workspace": restricted_truth_written,
                    "scientific_evidence_increment": 0,
                },
            )
            finalize_run(
                reservation,
                status="FAILED",
                details={
                    "computation_status": "failed_closed",
                    "failure_stage": stage,
                    "tongji_truth_accessed": truth_accessed,
                    "restricted_truth_written_outside_workspace": restricted_truth_written,
                    "scientific_evidence_increment": 0,
                    "current_state_unchanged": True,
                },
            )
        raise


if __name__ == "__main__":
    raise SystemExit(main())
