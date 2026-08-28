from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

from lifetwin.data.stanford_prefix_suffix_firewall_a32 import (
    audit_stanford_positional_prefix_suffix_firewall_a32,
)
from lifetwin.experiments.q1_protocol_v2_a32 import validate_protocol_a32
from scripts.audit_stanford_prefix_suffix_firewall_a31 import (
    A26_EVIDENCE,
    ARCHIVE,
    EXPECTED_SHA256,
    EXPECTED_SIZE,
    _validate_a26_evidence,
    _validate_a30_atomic_diagnostic_close,
)


RUN_ID = (
    "STANFORD_POSITIONAL_PREFIX_SUFFIX_FIREWALL_INTERVAL_SUPPORT_"
    "V2_1_A32_A1"
)
LOCK_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "STANFORD_POSITIONAL_PREFIX_SUFFIX_FIREWALL_IMPLEMENTATION_LOCK_"
    "A32_20260824.json"
)
A31_OUTPUT_PARENT = Path("research/early_cycle_shift/q1_v2_outputs")
A31_OUTPUT_GLOB = "stanford_prefix_suffix_firewall_interval_support_v2_1_a31_a1*"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_json(path: Path, value: object) -> None:
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _write_jsonl(path: Path, rows: list[dict[str, object]]) -> None:
    ordered = sorted(rows, key=lambda row: str(row["anonymous_cell_hash"]))
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        for row in ordered:
            stream.write(
                json.dumps(
                    row,
                    sort_keys=True,
                    separators=(",", ":"),
                    allow_nan=False,
                )
            )
            stream.write("\n")


def _validate_lock(root: Path, protocol_hash: str) -> dict[str, str]:
    path = root / LOCK_PATH
    lock = json.loads(path.read_text(encoding="utf-8"))
    if lock.get("run_id") != RUN_ID:
        raise ValueError("A32 implementation-lock run ID drifted")
    if lock.get("protocol_effective_sha256") != protocol_hash:
        raise ValueError("A32 implementation-lock protocol hash drifted")
    if lock.get("archive_path") != ARCHIVE.as_posix():
        raise ValueError("A32 implementation-lock archive path drifted")
    for relative, expected in lock.get("implementation_sha256", {}).items():
        if _sha256(root / relative) != expected:
            raise ValueError(f"A32 implementation drifted: {relative}")
    return {"path": LOCK_PATH.as_posix(), "sha256": _sha256(path)}


def _validate_a31_unexecuted(root: Path) -> dict[str, object]:
    parent = root / A31_OUTPUT_PARENT
    matches = sorted(parent.glob(A31_OUTPUT_GLOB)) if parent.exists() else []
    if matches:
        raise RuntimeError("A31 output or in-progress directory exists under A32")
    return {
        "A31_run_id_executed": False,
        "A31_output_or_inprogress_match_count": 0,
        "A31_run_id_reuse_allowed": False,
    }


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
        raise FileExistsError("Stanford A32 output already exists")
    temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    if temporary.exists():
        raise FileExistsError("Stanford A32 in-progress directory already exists")
    protocol = validate_protocol_a32(root)
    lock = _validate_lock(root, protocol["effective_protocol_chain_sha256"])
    a31_unexecuted = _validate_a31_unexecuted(root)
    a30_close = _validate_a30_atomic_diagnostic_close(root)
    a26_evidence = _validate_a26_evidence(root)
    if set(a26_evidence) != {path.as_posix() for path in A26_EVIDENCE}:
        raise RuntimeError("A26 evidence membership drifted")
    temporary.mkdir(parents=True)
    try:
        archive_identity = {
            "path": ARCHIVE.as_posix(),
            "size_bytes": ARCHIVE.stat().st_size,
            "sha256": _sha256(ARCHIVE),
        }
        if archive_identity != {
            "path": ARCHIVE.as_posix(),
            "size_bytes": EXPECTED_SIZE,
            "sha256": EXPECTED_SHA256,
        }:
            raise ValueError("A32 Stanford archive identity drifted")
        audit = audit_stanford_positional_prefix_suffix_firewall_a32(
            ARCHIVE,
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
            raise TypeError("A32 release rows are not lists")
        if len(ledger_rows) != 181 or len(endpoint_rows) != 181:
            raise ValueError("A32 ITT ledger or endpoint release lost a frozen member")
        ledger_path = temporary / "prefix_qualification_ledger_181.jsonl"
        prefix_path = temporary / "prefix_position_100_development_only.jsonl"
        endpoint_path = temporary / "interval_endpoints_development_only.jsonl"
        _write_jsonl(ledger_path, ledger_rows)
        _write_jsonl(prefix_path, prefix_rows)
        _write_jsonl(endpoint_path, endpoint_rows)
        result = {
            "run_id": RUN_ID,
            "execution_status": "completed",
            "archive_identity": archive_identity,
            "A26_static_prerequisite_sha256": a26_evidence,
            "A30_atomic_diagnostic_close_sha256": a30_close,
            "A30_prefix_reused_or_model_eligible": False,
            "A31_execution_status": a31_unexecuted,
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
        _write_json(result_path, result)
        manifest_path = temporary / "manifest.json"
        _write_json(
            manifest_path,
            {
                "run_id": RUN_ID,
                "protocol_effective_sha256": protocol[
                    "effective_protocol_chain_sha256"
                ],
                "implementation_lock_sha256": lock["sha256"],
                "archive_sha256": EXPECTED_SHA256,
                "A30_diagnostic_close_complete_sha256": a30_close[
                    "complete_sha256"
                ],
                "A31_run_id_executed": False,
                "result_sha256": _sha256(result_path),
                "prefix_qualification_ledger_sha256": _sha256(ledger_path),
                "prefix_release_sha256": _sha256(prefix_path),
                "endpoint_release_sha256": _sha256(endpoint_path),
                "prefix_qualification_ledger_row_count": len(ledger_rows),
                "prefix_row_count": len(prefix_rows),
                "endpoint_row_count": len(endpoint_rows),
                "A30_prefix_model_eligible": False,
                "model_or_holdout_access": False,
                "public_release_authorized": False,
                "completion_marker_written_last": True,
            },
        )
        _write_json(
            temporary / "COMPLETE.json",
            {
                "run_id": RUN_ID,
                "computation_status": "completed",
                "result_sha256": _sha256(result_path),
                "manifest_sha256": _sha256(manifest_path),
                "completion_marker_written_last": True,
            },
        )
    except Exception as exc:
        _write_json(
            temporary / "FAILED.json",
            {
                "run_id": RUN_ID,
                "computation_status": "failed",
                "exception_type": type(exc).__name__,
                "exception_message": str(exc),
                "A30_result_remains_immutable_and_diagnostic_only": True,
                "A31_run_id_remains_unexecuted_and_not_reused": True,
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
                "result_sha256": _sha256(output / result_path.name),
                "manifest_sha256": _sha256(output / manifest_path.name),
                "individual_identity_or_outcome_exported_to_console": False,
            },
            sort_keys=True,
        ),
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
