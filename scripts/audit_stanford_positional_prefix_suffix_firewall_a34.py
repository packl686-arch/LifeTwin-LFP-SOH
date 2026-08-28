from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from lifetwin.data.stanford_prefix_suffix_firewall_a32 import (
    audit_stanford_positional_prefix_suffix_firewall_a32,
)
from lifetwin.experiments.q1_protocol_v2_a34 import validate_protocol_a34
from scripts import audit_stanford_positional_prefix_suffix_firewall_a32 as a32


RUN_ID = (
    "STANFORD_POSITIONAL_PREFIX_SUFFIX_FIREWALL_INTERVAL_SUPPORT_V2_1_A34_A1"
)
LOCK_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "STANFORD_INTERRUPTION_RECOVERY_IMPLEMENTATION_LOCK_A34_20260824.json"
)
A33_FAILURE_PATH = Path(
    "research/early_cycle_shift/q1_v2_outputs/"
    "stanford_positional_prefix_suffix_firewall_interval_support_v2_1_a33_a1/"
    "FAILED.json"
)
A33_CLOSURE_PATH = A33_FAILURE_PATH.with_name("CLOSURE.md")
A33_FAILURE_SHA256 = (
    "83d031b6f98a677ab4eb912ceb2b12fd80a398e8cdb02ba968ec7ad0dcec5cd1"
)
A33_CLOSURE_SHA256 = (
    "f184ec5e2424b9459fc1bd24d33a7b07c3df9b743302fef613ecb83aae5f3c5e"
)


def _validate_a33_interruption(root: Path) -> dict[str, object]:
    failure_path = root / A33_FAILURE_PATH
    closure_path = root / A33_CLOSURE_PATH
    if a32._sha256(failure_path) != A33_FAILURE_SHA256:
        raise ValueError("A33 immutable failure evidence drifted")
    if a32._sha256(closure_path) != A33_CLOSURE_SHA256:
        raise ValueError("A33 immutable closure evidence drifted")
    payload = json.loads(failure_path.read_text(encoding="utf-8"))
    expected = {
        "run_id": (
            "STANFORD_POSITIONAL_PREFIX_SUFFIX_FIREWALL_INTERVAL_SUPPORT_"
            "V2_1_A33_A1"
        ),
        "computation_status": "interrupted_during_restricted_member_processing",
        "scientific_gate_status": "not_evaluated",
        "last_public_progress_ordinal_observed": 70,
        "COMPLETE_or_manifest_or_result_created": False,
        "aggregate_or_release_rows_seen": False,
        "individual_identity_or_outcome_exported_to_console": False,
        "A33_same_run_id_will_not_be_retried_or_resumed": True,
    }
    for key, value in expected.items():
        if payload.get(key) != value:
            raise ValueError(f"A33 failure evidence drifted: {key}")
    return {
        "failed_path": A33_FAILURE_PATH.as_posix(),
        "failed_sha256": A33_FAILURE_SHA256,
        "closure_path": A33_CLOSURE_PATH.as_posix(),
        "closure_sha256": A33_CLOSURE_SHA256,
        "scientific_gate_status": "not_evaluated",
        "same_run_retried_or_resumed": False,
    }


def _validate_lock(root: Path, protocol_hash: str) -> dict[str, str]:
    path = root / LOCK_PATH
    lock = json.loads(path.read_text(encoding="utf-8"))
    if lock.get("run_id") != RUN_ID:
        raise ValueError("A34 implementation-lock run ID drifted")
    if lock.get("protocol_effective_sha256") != protocol_hash:
        raise ValueError("A34 implementation-lock protocol hash drifted")
    if lock.get("A32_scientific_engine_lock_sha256") != (
        "1a2c02493f1980884f66962a0307c65893a95f9237e3bef8a93e97ae4716d787"
    ):
        raise ValueError("A34 A32 engine-lock binding drifted")
    if lock.get("A33_failure_sha256") != A33_FAILURE_SHA256:
        raise ValueError("A34 A33 failure-lock binding drifted")
    for relative, expected in lock.get("implementation_sha256", {}).items():
        if a32._sha256(root / relative) != expected:
            raise ValueError(f"A34 implementation drifted: {relative}")
    return {"path": LOCK_PATH.as_posix(), "sha256": a32._sha256(path)}


def _progress(ordinal: int, total: int, success: bool) -> None:
    if ordinal == 1 or ordinal % 10 == 0 or ordinal == total or not success:
        print(
            json.dumps(
                {
                    "run_id": RUN_ID,
                    "processed_member_ordinal": ordinal,
                    "total_members": total,
                    "nonexecuting_positional_semantic_parse_completed": success,
                    "individual_identity_or_outcome_exported_to_console": False,
                }
            ),
            flush=True,
        )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError("Stanford A34 output already exists")
    temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    if temporary.exists():
        raise FileExistsError("Stanford A34 in-progress directory already exists")

    protocol = validate_protocol_a34(root)
    lock = _validate_lock(root, protocol["effective_protocol_chain_sha256"])
    a33_interruption = _validate_a33_interruption(root)
    a31_unexecuted = a32._validate_a31_unexecuted(root)
    a30_close = a32._validate_a30_atomic_diagnostic_close(root)
    a26_evidence = a32._validate_a26_evidence(root)
    if set(a26_evidence) != {path.as_posix() for path in a32.A26_EVIDENCE}:
        raise RuntimeError("A26 evidence membership drifted")

    temporary.mkdir(parents=True)
    try:
        archive_identity = {
            "path": a32.ARCHIVE.as_posix(),
            "size_bytes": a32.ARCHIVE.stat().st_size,
            "sha256": a32._sha256(a32.ARCHIVE),
        }
        if archive_identity != {
            "path": a32.ARCHIVE.as_posix(),
            "size_bytes": a32.EXPECTED_SIZE,
            "sha256": a32.EXPECTED_SHA256,
        }:
            raise ValueError("A34 Stanford archive identity drifted")

        audit = audit_stanford_positional_prefix_suffix_firewall_a32(
            a32.ARCHIVE,
            expected_member_count=181,
            progress_callback=_progress,
        )
        ledger_rows = audit.pop("prefix_qualification_ledger_rows")
        prefix_rows = audit.pop("prefix_rows")
        endpoint_rows = audit.pop("endpoint_rows")
        if not all(
            isinstance(rows, list)
            for rows in (ledger_rows, prefix_rows, endpoint_rows)
        ):
            raise TypeError("A34 release rows are not lists")
        if len(ledger_rows) != 181 or len(endpoint_rows) != 181:
            raise ValueError("A34 ITT ledger or endpoint release lost a frozen member")

        ledger_path = temporary / "prefix_qualification_ledger_181.jsonl"
        prefix_path = temporary / "prefix_position_100_development_only.jsonl"
        endpoint_path = temporary / "interval_endpoints_development_only.jsonl"
        a32._write_jsonl(ledger_path, ledger_rows)
        a32._write_jsonl(prefix_path, prefix_rows)
        a32._write_jsonl(endpoint_path, endpoint_rows)
        result = {
            "run_id": RUN_ID,
            "execution_status": "completed",
            "archive_identity": archive_identity,
            "A26_static_prerequisite_sha256": a26_evidence,
            "A30_atomic_diagnostic_close_sha256": a30_close,
            "A30_prefix_reused_or_model_eligible": False,
            "A31_execution_status": a31_unexecuted,
            "A32_scientific_engine_reused_without_edit": True,
            "A33_interruption_evidence": a33_interruption,
            "A33_failed_run_retried_or_resumed": False,
            "A33_partial_state_loaded_or_reused": False,
            "implementation_lock": lock,
            "numeric_interval_support_audit": audit,
            "prefix_qualification_ledger_path": ledger_path.name,
            "prefix_release_path": prefix_path.name,
            "endpoint_release_path": endpoint_path.name,
            "prefix_eligibility_scope": "identity_plus_positions_1_to_100_only",
            "cycle_data_element_position_and_kind_preserved": True,
            "prefix_and_endpoint_outputs_physically_separate": True,
            "cohort_role": "processed_selected_181_cell_development_cohort",
            "first_party_186_to_processed_181_boundary": "unresolved",
            "pickle_reconstruction_or_object_deserialization_executed": False,
            "raw_member_paths_or_cell_ids_exported": False,
            "third_party_split_labels_used": False,
            "training_or_model_selection_performed": False,
            "holdout_input_truth_or_score_accessed": False,
            "public_release_authorized": False,
        }
        result_path = temporary / (
            "stanford_positional_prefix_suffix_interval_support_audit.json"
        )
        a32._write_json(result_path, result)
        manifest_path = temporary / "manifest.json"
        a32._write_json(
            manifest_path,
            {
                "run_id": RUN_ID,
                "protocol_effective_sha256": protocol[
                    "effective_protocol_chain_sha256"
                ],
                "implementation_lock_sha256": lock["sha256"],
                "archive_sha256": a32.EXPECTED_SHA256,
                "A30_diagnostic_close_complete_sha256": a30_close[
                    "complete_sha256"
                ],
                "A33_failure_sha256": A33_FAILURE_SHA256,
                "A33_run_retried_or_resumed": False,
                "A33_partial_state_reused": False,
                "A31_run_id_executed": False,
                "result_sha256": a32._sha256(result_path),
                "prefix_qualification_ledger_sha256": a32._sha256(ledger_path),
                "prefix_release_sha256": a32._sha256(prefix_path),
                "endpoint_release_sha256": a32._sha256(endpoint_path),
                "prefix_qualification_ledger_row_count": len(ledger_rows),
                "prefix_row_count": len(prefix_rows),
                "endpoint_row_count": len(endpoint_rows),
                "A30_prefix_model_eligible": False,
                "model_or_holdout_access": False,
                "public_release_authorized": False,
                "completion_marker_written_last": True,
            },
        )
        a32._write_json(
            temporary / "COMPLETE.json",
            {
                "run_id": RUN_ID,
                "computation_status": "completed",
                "result_sha256": a32._sha256(result_path),
                "manifest_sha256": a32._sha256(manifest_path),
                "completion_marker_written_last": True,
            },
        )
    except Exception as exc:
        a32._write_json(
            temporary / "FAILED.json",
            {
                "run_id": RUN_ID,
                "computation_status": "failed",
                "exception_type": type(exc).__name__,
                "exception_message": str(exc),
                "A30_result_remains_immutable_and_diagnostic_only": True,
                "A31_run_id_remains_unexecuted_and_not_reused": True,
                "A32_scientific_engine_remains_immutable": True,
                "A33_interrupted_run_remains_immutable_and_not_retried": True,
                "pickle_reconstruction_or_object_deserialization_executed": False,
                "training_or_model_selection_performed": False,
                "holdout_input_truth_or_score_accessed": False,
                "source_count_increment": 0,
            },
        )
        temporary.replace(output)
        raise

    temporary.replace(output)
    print(
        json.dumps(
            {
                "run_id": RUN_ID,
                "execution_status": "completed",
                "result_sha256": a32._sha256(output / result_path.name),
                "manifest_sha256": a32._sha256(output / manifest_path.name),
                "individual_identity_or_outcome_exported_to_console": False,
            },
            sort_keys=True,
        ),
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
