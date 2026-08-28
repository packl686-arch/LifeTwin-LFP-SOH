from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

from lifetwin.data.stanford_edge_path_alias_a26 import (
    audit_stanford_edge_path_alias_a26,
)
from lifetwin.experiments.q1_protocol_v2_a26 import validate_protocol_a26


RUN_ID = "STANFORD_EDGE_PATH_ALIAS_AND_CALLSITE_AUDIT_V2_1_A26_A1"
ARCHIVE = Path(
    "D:/LFPData/_lifetwin_custody/"
    "STANFORD_181_PROCESSED_ACQUISITION_V2_1_A14_A1/Stanford_2.zip"
)
EXPECTED_SIZE = 6_534_047_028
EXPECTED_SHA256 = "0b79cbec6b28adebb0511df60f28cc8e9bf88eb13101cd660a744112de1e2548"
LOCK_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "STANFORD_EDGE_PATH_ALIAS_IMPLEMENTATION_LOCK_A26_20260824.json"
)
A25_COMPLETE = Path(
    "research/early_cycle_shift/q1_v2_outputs/"
    "stanford_protocol_role_callsite_v2_1_a25_a1/COMPLETE.json"
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_json(path: Path, value: object) -> None:
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def _validate_lock(root: Path, protocol_hash: str) -> dict[str, str]:
    path = root / LOCK_PATH
    lock = json.loads(path.read_text(encoding="utf-8"))
    if (
        lock.get("run_id") != RUN_ID
        or lock.get("protocol_effective_sha256") != protocol_hash
    ):
        raise ValueError("A26 implementation-lock identity drifted")
    for relative, expected in lock.get("implementation_sha256", {}).items():
        if _sha256(root / relative) != expected:
            raise ValueError(f"A26 implementation drifted: {relative}")
    return {"path": LOCK_PATH.as_posix(), "sha256": _sha256(path)}


def _progress(ordinal: int, total: int, success: bool) -> None:
    if ordinal == 1 or ordinal % 10 == 0 or ordinal == total or not success:
        print(
            json.dumps(
                {
                    "run_id": RUN_ID,
                    "processed_member_ordinal": ordinal,
                    "total_members": total,
                    "edge_path_protocol_alias_and_callsite_parse_completed": success,
                    "individual_identity_or_record_count_exported": False,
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
        raise FileExistsError("Stanford A26 output already exists")
    a25_complete_path = root / A25_COMPLETE
    if not a25_complete_path.is_file():
        raise RuntimeError("A26 cannot start before A25 closes atomically")
    a25_complete = json.loads(a25_complete_path.read_text(encoding="utf-8"))
    if a25_complete.get("computation_status") != "completed":
        raise RuntimeError("A25 did not close as a completed static run")

    temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    temporary.mkdir(parents=True)
    protocol = validate_protocol_a26(root)
    lock = _validate_lock(root, protocol["effective_protocol_chain_sha256"])
    try:
        archive_identity = {
            "size_bytes": ARCHIVE.stat().st_size,
            "sha256": _sha256(ARCHIVE),
        }
        if archive_identity != {
            "size_bytes": EXPECTED_SIZE,
            "sha256": EXPECTED_SHA256,
        }:
            raise ValueError("A26 Stanford archive identity drifted")
        audit = audit_stanford_edge_path_alias_a26(
            ARCHIVE, expected_member_count=181, progress_callback=_progress
        )
        result = {
            "run_id": RUN_ID,
            "execution_status": "completed",
            "archive_identity": archive_identity,
            "A25_closed_before_A26_start": True,
            "A25_completion_marker_sha256": _sha256(a25_complete_path),
            "A25_result_remains_immutable": True,
            "A25_result_role": (
                "ID_based_protocol_role_static_result_cannot_prove_absence_of_"
                "cross_role_alias"
            ),
            "edge_path_hierarchy_alias_and_callsite_audit": audit,
            "implementation_lock": lock,
            "cohort_role": "processed_selected_181_cell_development_cohort",
            "first_party_186_to_processed_181_boundary": "unresolved",
            "a24_module_global_callback_mutated": False,
            "dependency_pass_does_not_mean_safe_deserialization": True,
            "pickle_reconstruction_or_deserialization_executed": False,
            "numeric_semantic_access_or_output": False,
            "endpoint_support_or_measurement_comparability_evaluated": False,
            "third_party_split_firewall_persists": True,
            "development_family_count_increment": 0,
            "training_authorized": False,
        }
        result_path = temporary / "stanford_edge_path_alias_audit.json"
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
                "result_sha256": _sha256(result_path),
                "A25_closed_and_preserved": True,
                "deserialization_or_numeric_semantics": False,
                "source_count_increment": 0,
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
                "A25_result_remains_immutable": True,
                "pickle_reconstruction_or_deserialization_executed": False,
                "numeric_semantic_access_or_output": False,
                "source_count_increment": 0,
                "training_authorized": False,
            },
        )
        temporary.replace(output)
        raise
    temporary.replace(output)
    print(json.dumps(result, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
