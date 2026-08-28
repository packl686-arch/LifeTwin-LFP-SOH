from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

from lifetwin.data.stanford_numeric_interval_a30 import (
    audit_stanford_numeric_interval_a30,
)
from lifetwin.experiments.q1_protocol_v2_a30 import validate_protocol_a30


RUN_ID = "STANFORD_NUMERIC_QC_INTERVAL_SUPPORT_V2_1_A30_A1"
ARCHIVE = Path(
    "D:/LFPData/_lifetwin_custody/"
    "STANFORD_181_PROCESSED_ACQUISITION_V2_1_A14_A1/Stanford_2.zip"
)
EXPECTED_SIZE = 6_534_047_028
EXPECTED_SHA256 = "0b79cbec6b28adebb0511df60f28cc8e9bf88eb13101cd660a744112de1e2548"
LOCK_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "STANFORD_NUMERIC_INTERVAL_IMPLEMENTATION_LOCK_A30_20260824.json"
)
A26_DIRECTORY = Path(
    "research/early_cycle_shift/q1_v2_outputs/"
    "stanford_edge_path_alias_v2_1_a26_a1"
)
A26_EVIDENCE = {
    A26_DIRECTORY / "stanford_edge_path_alias_audit.json": (
        "f55de41202cf0c14330ec89febd40075b42989673e718009f78441cdf78ac066"
    ),
    A26_DIRECTORY / "manifest.json": (
        "40429eb7cb4097b5ab1a0018dcaabc02b04db9463b55007e2f4222c7d62d69c4"
    ),
    A26_DIRECTORY / "COMPLETE.json": (
        "9f56a595745f715f390b8322b327a2b8466eb4d970d652b772cb1be45b13c3a4"
    ),
}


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
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(
                json.dumps(row, sort_keys=True, separators=(",", ":"), allow_nan=False)
            )
            stream.write("\n")


def _validate_lock(root: Path, protocol_hash: str) -> dict[str, str]:
    path = root / LOCK_PATH
    lock = json.loads(path.read_text(encoding="utf-8"))
    if lock.get("run_id") != RUN_ID:
        raise ValueError("A30 implementation-lock run ID drifted")
    if lock.get("protocol_effective_sha256") != protocol_hash:
        raise ValueError("A30 implementation-lock protocol hash drifted")
    if lock.get("archive_path") != ARCHIVE.as_posix():
        raise ValueError("A30 implementation-lock archive path drifted")
    for relative, expected in lock.get("implementation_sha256", {}).items():
        if _sha256(root / relative) != expected:
            raise ValueError(f"A30 implementation drifted: {relative}")
    return {"path": LOCK_PATH.as_posix(), "sha256": _sha256(path)}


def _validate_a26_evidence(root: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for relative, expected in A26_EVIDENCE.items():
        actual = _sha256(root / relative)
        if actual != expected:
            raise ValueError(f"A26 evidence drifted: {relative}")
        result[relative.as_posix()] = actual
    return result


def _progress(ordinal: int, total: int, success: bool) -> None:
    if ordinal == 1 or ordinal % 10 == 0 or ordinal == total or not success:
        print(
            json.dumps(
                {
                    "run_id": RUN_ID,
                    "processed_member_ordinal": ordinal,
                    "total_members": total,
                    "nonexecuting_numeric_semantic_parse_completed": success,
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
        raise FileExistsError("Stanford A30 output already exists")
    temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    temporary.mkdir(parents=True)
    protocol = validate_protocol_a30(root)
    lock = _validate_lock(root, protocol["effective_protocol_chain_sha256"])
    a26_evidence = _validate_a26_evidence(root)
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
            raise ValueError("A30 Stanford archive identity drifted")
        audit = audit_stanford_numeric_interval_a30(
            ARCHIVE,
            expected_member_count=181,
            progress_callback=_progress,
        )
        prefix_rows = audit.pop("prefix_rows")
        endpoint_rows = audit.pop("endpoint_rows")
        if not isinstance(prefix_rows, list) or not isinstance(endpoint_rows, list):
            raise TypeError("A30 release rows are not lists")
        prefix_path = temporary / "prefix_position_100_development_only.jsonl"
        endpoint_path = temporary / "interval_endpoints_development_only.jsonl"
        _write_jsonl(prefix_path, prefix_rows)
        _write_jsonl(endpoint_path, endpoint_rows)
        result = {
            "run_id": RUN_ID,
            "execution_status": "completed",
            "archive_identity": archive_identity,
            "A26_static_prerequisite_sha256": a26_evidence,
            "implementation_lock": lock,
            "numeric_interval_support_audit": audit,
            "prefix_release_path": prefix_path.name,
            "endpoint_release_path": endpoint_path.name,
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
        result_path = temporary / "stanford_numeric_interval_support_audit.json"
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
                "result_sha256": _sha256(result_path),
                "prefix_release_sha256": _sha256(prefix_path),
                "endpoint_release_sha256": _sha256(endpoint_path),
                "prefix_row_count": len(prefix_rows),
                "endpoint_row_count": len(endpoint_rows),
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
                "A26_result_remains_immutable": True,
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
