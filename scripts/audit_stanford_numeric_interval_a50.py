from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

from lifetwin.data.stanford_numeric_interval_a50 import (
    audit_stanford_numeric_interval_a50,
)


RUN_ID = "STANFORD_NUMERIC_OPTIONAL_MISSINGNESS_V2_1_A50_A1"
PROTOCOL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A50_STANFORD_OPTIONAL_MISSINGNESS_20260826.json"
)
ARCHIVE = Path(
    "D:/LFPData/_lifetwin_custody/"
    "STANFORD_181_PROCESSED_ACQUISITION_V2_1_A14_A1/Stanford_2.zip"
)
DATA_MODULE = Path("src/lifetwin/data/stanford_numeric_interval_a50.py")
TEST_MODULE = Path("tests/test_stanford_numeric_interval_a50.py")
ENVIRONMENT = Path("uv.lock")


class A50RunError(RuntimeError):
    pass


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


def _load_protocol(root: Path) -> dict[str, object]:
    payload = json.loads((root / PROTOCOL).read_text(encoding="utf-8"))
    if (
        payload.get("protocol_id")
        != "LIFETWIN_Q1_V2_1_A50_STANFORD_OPTIONAL_MISSINGNESS_20260826"
    ):
        raise A50RunError("A50 protocol id drifted")
    if payload.get("execution_authorized") is not True:
        raise A50RunError("A50 execution is not authorized by its frozen protocol")
    archive = payload.get("archive_identity", {})
    if (
        archive.get("path") != ARCHIVE.as_posix()
        or archive.get("expected_pickle_members") != 181
    ):
        raise A50RunError("A50 archive contract drifted")
    return payload


def _validate_bindings(root: Path, protocol: dict[str, object]) -> dict[str, str]:
    binding = protocol.get("implementation_binding", {})
    files = {
        "runner": root / "scripts/audit_stanford_numeric_interval_a50.py",
        "data_module": root / DATA_MODULE,
        "test_module": root / TEST_MODULE,
        "environment": root / ENVIRONMENT,
    }
    actual = {key: _sha256(path) for key, path in files.items()}
    expected = {
        "runner": binding.get("runner_sha256"),
        "data_module": binding.get("data_module_sha256"),
        "test_module": binding.get("test_module_sha256"),
        "environment": binding.get("environment_sha256"),
    }
    if any(
        not isinstance(value, str) or len(value) != 64 for value in expected.values()
    ):
        raise A50RunError("A50 implementation binding is incomplete")
    for key, value in actual.items():
        if value != expected[key]:
            raise A50RunError(f"A50 {key} hash drifted")
    return actual


def _progress(ordinal: int, total: int, success: bool) -> None:
    if ordinal == 1 or ordinal % 10 == 0 or ordinal == total or not success:
        print(
            json.dumps(
                {
                    "run_id": RUN_ID,
                    "processed_member_ordinal": ordinal,
                    "total_members": total,
                    "numeric_access": True,
                    "individual_identity_or_capacity_exported_to_console": False,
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
    reservation = output.with_name(f"{output.name}.RUN_STARTED.json")
    if (
        output.exists()
        or reservation.exists()
        or any(output.parent.glob(f"{output.name}.inprogress-*"))
    ):
        raise FileExistsError(
            "A50 run id already has a reservation, intermediate, or terminal output"
        )
    reservation.write_text(
        json.dumps(
            {
                "run_id": RUN_ID,
                "pid": os.getpid(),
                "argv": sys.argv,
                "started_before_archive_access": True,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    temporary.mkdir(parents=True)
    try:
        protocol = _load_protocol(root)
        bindings = _validate_bindings(root, protocol)
        archive = protocol["archive_identity"]
        archive_identity = {
            "path": ARCHIVE.as_posix(),
            "size_bytes": ARCHIVE.stat().st_size,
            "sha256": _sha256(ARCHIVE),
        }
        if (
            archive_identity["size_bytes"] != archive["size_bytes"]
            or archive_identity["sha256"] != archive["sha256"]
        ):
            raise A50RunError("A50 archive identity drifted")
        audit = audit_stanford_numeric_interval_a50(
            ARCHIVE, expected_member_count=181, progress_callback=_progress
        )
        prefix_rows = audit.pop("prefix_rows")
        endpoint_rows = audit.pop("endpoint_rows")
        if not isinstance(prefix_rows, list) or not isinstance(endpoint_rows, list):
            raise A50RunError("A50 output rows are not lists")
        prefix_path = (
            temporary / "prefix_valid_discharge_position_100_development_only.jsonl"
        )
        endpoint_path = (
            temporary
            / "interval_endpoints_valid_discharge_position_development_only.jsonl"
        )
        _write_jsonl(prefix_path, prefix_rows)
        _write_jsonl(endpoint_path, endpoint_rows)
        result = {
            "run_id": RUN_ID,
            "execution_status": "completed",
            "protocol_id": protocol["protocol_id"],
            "protocol_sha256": _sha256(root / PROTOCOL),
            "implementation_bindings": bindings,
            "archive_identity": archive_identity,
            "numeric_interval_support_audit": audit,
            "prefix_release_path": prefix_path.name,
            "endpoint_release_path": endpoint_path.name,
            "cohort_role": "processed_selected_181_cell_development_sensitivity",
            "first_party_186_to_processed_181_boundary": "unresolved",
            "pickle_reconstruction_or_object_deserialization_executed": False,
            "raw_member_paths_or_cell_ids_exported": False,
            "individual_capacity_or_endpoint_rows_exported": False,
            "third_party_split_labels_used": False,
            "training_or_model_selection_performed": False,
            "holdout_input_truth_or_score_accessed": False,
            "current_pointer_updated": False,
            "source_or_model_ready_increment": 0,
        }
        result_path = temporary / "stanford_numeric_interval_a50_result.json"
        _write_json(result_path, result)
        manifest_path = temporary / "manifest.json"
        _write_json(
            manifest_path,
            {
                "run_id": RUN_ID,
                "protocol_sha256": result["protocol_sha256"],
                "implementation_bindings": bindings,
                "archive_sha256": archive_identity["sha256"],
                "result_sha256": _sha256(result_path),
                "prefix_release_sha256": _sha256(prefix_path),
                "endpoint_release_sha256": _sha256(endpoint_path),
                "prefix_row_count": len(prefix_rows),
                "endpoint_row_count": len(endpoint_rows),
                "current_pointer_updated": False,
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
        temporary.replace(output)
        reservation.unlink()
        print(
            json.dumps(
                {
                    "run_id": RUN_ID,
                    "execution_status": "completed",
                    "output": output.as_posix(),
                },
                sort_keys=True,
            ),
            flush=True,
        )
        return 0
    except Exception as exc:
        _write_json(
            temporary / "FAILED.json",
            {
                "run_id": RUN_ID,
                "computation_status": "failed",
                "exception_type": type(exc).__name__,
                "exception_message": str(exc),
                "numeric_access_may_have_started": True,
                "scientific_support_increment": 0,
                "model_or_holdout_access": False,
                "A30_result_remains_immutable": True,
            },
        )
        temporary.replace(output)
        raise


if __name__ == "__main__":
    raise SystemExit(main())
