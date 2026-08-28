from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

from lifetwin.data.stanford_protocol_role_callsite_a25 import (
    audit_stanford_protocol_role_callsite_a25,
)
from lifetwin.experiments.q1_protocol_v2_a25 import validate_protocol_a25


RUN_ID = "STANFORD_HIERARCHICAL_SCHEMA_PROTOCOL_ROLE_AND_CALLSITE_AUDIT_V2_1_A25_A1"
ARCHIVE = Path(
    "D:/LFPData/_lifetwin_custody/"
    "STANFORD_181_PROCESSED_ACQUISITION_V2_1_A14_A1/Stanford_2.zip"
)
EXPECTED_SIZE = 6_534_047_028
EXPECTED_SHA256 = "0b79cbec6b28adebb0511df60f28cc8e9bf88eb13101cd660a744112de1e2548"
LOCK_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "STANFORD_PROTOCOL_ROLE_CALLSITE_IMPLEMENTATION_LOCK_A25_20260824.json"
)
A23_COMPLETE = Path(
    "research/early_cycle_shift/q1_v2_outputs/"
    "stanford_hierarchical_schema_v2_1_a23_a1/COMPLETE.json"
)
A24_OUTPUT = Path(
    "research/early_cycle_shift/q1_v2_outputs/"
    "stanford_hierarchical_callsite_v2_1_a24_a1"
)
HUST_SCHEMA = Path("research/early_cycle_shift/HUST_RESTRICTED_SCHEMA_PROBE_V0.json")
SIX_HASH_MAPPING = {
    "33e66b6aa8c388f383447fe896578a336b6b80a5c183dc6e3a703657af9f374c": "end_voltage_in_V",
    "357c8cc8c3e62e70d16d3380058739155a76d1ee7eba0d77e7716f3106b8dc37": "power_in_W",
    "5b87e1c87dd4371440179a4c49959db1c0d97ef63402a0e81426ed2cc01cf5f6": "end_soc",
    "62b04e1fa2cc6cd7eaae101d4b5cc31e243f8236156fee2ac4e7abcd27b8b1e0": "start_voltage_in_V",
    "8e71080a033c407b96b31e56651ccba1e38cf7b39fc3930c4b9ac474a0c3091f": "start_soc",
    "fb16a3bb91d67d27b7c95f208b171beec2b4e6776226832c37a41859c0e95a2c": "rate_in_C",
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _validate_lock(root: Path, protocol_hash: str) -> dict[str, str]:
    path = root / LOCK_PATH
    lock = json.loads(path.read_text(encoding="utf-8"))
    if lock.get("run_id") != RUN_ID or lock.get("protocol_effective_sha256") != protocol_hash:
        raise ValueError("A25 implementation-lock identity drifted")
    for relative, expected in lock.get("implementation_sha256", {}).items():
        if _sha256(root / relative) != expected:
            raise ValueError(f"A25 implementation drifted: {relative}")
    return {"path": LOCK_PATH.as_posix(), "sha256": _sha256(path)}


def _progress(ordinal: int, total: int, success: bool) -> None:
    if ordinal == 1 or ordinal % 10 == 0 or ordinal == total or not success:
        print(
            json.dumps(
                {
                    "run_id": RUN_ID,
                    "processed_member_ordinal": ordinal,
                    "total_members": total,
                    "root_cycle_protocol_and_callsite_parse_completed": success,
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
        raise FileExistsError("Stanford A25 output already exists")
    if (root / A24_OUTPUT).exists():
        raise RuntimeError("A24 was protocol-retired before execution but an output now exists")
    a23_complete_path = root / A23_COMPLETE
    if not a23_complete_path.is_file():
        raise RuntimeError("A25 cannot start before A23 closes atomically")
    a23_complete = json.loads(a23_complete_path.read_text(encoding="utf-8"))
    if a23_complete.get("computation_status") != "completed":
        raise RuntimeError("A23 did not close as a completed hierarchy run")

    temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    temporary.mkdir(parents=True)
    protocol = validate_protocol_a25(root)
    lock = _validate_lock(root, protocol["effective_protocol_chain_sha256"])
    try:
        archive_identity = {"size_bytes": ARCHIVE.stat().st_size, "sha256": _sha256(ARCHIVE)}
        if archive_identity != {"size_bytes": EXPECTED_SIZE, "sha256": EXPECTED_SHA256}:
            raise ValueError("A25 Stanford archive identity drifted")
        audit = audit_stanford_protocol_role_callsite_a25(
            ARCHIVE, expected_member_count=181, progress_callback=_progress
        )
        result = {
            "run_id": RUN_ID,
            "execution_status": "completed",
            "archive_identity": archive_identity,
            "A23_closed_before_A25_start": True,
            "A23_completion_marker_sha256": _sha256(a23_complete_path),
            "A23_hierarchy_role": "superseded_for_protocol_role_completeness",
            "A23_reconstruction_role": "inventory_only",
            "A24_run_status": "retired_without_execution_before_A25",
            "preexisting_HUST_schema": {
                "path": HUST_SCHEMA.as_posix(),
                "sha256": _sha256(root / HUST_SCHEMA),
                "six_A22_hashes_to_protocol_fields": SIX_HASH_MAPPING,
            },
            "root_cycle_protocol_hierarchy_and_callsite_audit": audit,
            "implementation_lock": lock,
            "cohort_role": "processed_selected_181_cell_development_cohort",
            "first_party_186_to_processed_181_boundary": "unresolved",
            "dependency_pass_does_not_mean_safe_deserialization": True,
            "pickle_reconstruction_or_deserialization_executed": False,
            "numeric_semantic_access_or_output": False,
            "endpoint_support_or_measurement_comparability_evaluated": False,
            "third_party_split_firewall_persists": True,
            "development_family_count_increment": 0,
            "training_authorized": False,
        }
        result_path = temporary / "stanford_protocol_role_callsite_audit.json"
        _write_json(result_path, result)
        manifest_path = temporary / "manifest.json"
        _write_json(
            manifest_path,
            {
                "run_id": RUN_ID,
                "protocol_effective_sha256": protocol["effective_protocol_chain_sha256"],
                "implementation_lock_sha256": lock["sha256"],
                "result_sha256": _sha256(result_path),
                "A24_retired_without_execution": True,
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
                "A24_retired_without_execution": True,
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
