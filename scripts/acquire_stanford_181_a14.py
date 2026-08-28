from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from lifetwin.data.byte_custody import (
    stream_response_to_new_partial,
    validate_byte_identity,
)
from lifetwin.experiments.q1_protocol_v2_a14 import (
    A14_JSON,
    validate_protocol_a14,
)


RUN_ID = "STANFORD_181_PROCESSED_ACQUISITION_V2_1_A14_A1"
LOCK_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "STANFORD_181_ACQUISITION_IMPLEMENTATION_LOCK_A14_20260824.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _validate_implementation_lock(root: Path, protocol_hash: str) -> dict[str, str]:
    lock_path = root / LOCK_PATH
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    if lock.get("protocol_effective_sha256") != protocol_hash:
        raise ValueError("A14 acquisition-lock protocol hash drifted")
    if lock.get("run_id") != RUN_ID:
        raise ValueError("A14 acquisition-lock run ID drifted")
    for relative_path, expected_hash in lock.get("implementation_sha256", {}).items():
        if _sha256(root / relative_path) != expected_hash:
            raise ValueError(f"A14 acquisition implementation drifted: {relative_path}")
    return {"path": LOCK_PATH.as_posix(), "sha256": _sha256(lock_path)}


def _validate_legacy_partial(payload: dict[str, object]) -> dict[str, object]:
    contract = payload["legacy_partial_preservation"]
    if not isinstance(contract, dict):
        raise TypeError("A14 legacy partial contract is malformed")
    path = Path(str(contract["path"]))
    if not path.is_file():
        raise FileNotFoundError("A14 historical partial is not preserved")
    size = path.stat().st_size
    sha256 = _sha256(path)
    if size != contract["size_bytes"] or sha256 != contract["sha256"]:
        raise ValueError("A14 historical partial identity drifted")
    return {
        "path": path.as_posix(),
        "size_bytes": size,
        "sha256": sha256,
        "resumed_or_used_as_seed": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    protocol = validate_protocol_a14(root)
    implementation_lock = _validate_implementation_lock(
        root, protocol["effective_protocol_chain_sha256"]
    )
    payload = json.loads((root / A14_JSON).read_text(encoding="utf-8"))
    record = payload["processed_record"]
    contract = payload["processed_byte_custody_contract"]
    legacy = _validate_legacy_partial(payload)
    target_directory = Path(contract["target_directory"])
    partial = Path(contract["partial_archive"])
    completed = Path(contract["completed_archive"])
    if target_directory.exists() or partial.exists() or completed.exists():
        raise FileExistsError("Stanford A14 fresh custody target already exists")
    free_before = shutil.disk_usage(target_directory.anchor).free
    if free_before < contract["minimum_free_bytes_before_start"]:
        raise OSError("Stanford A14 free-space guard failed")
    target_directory.mkdir(parents=True, exist_ok=False)
    started = {
        "run_id": RUN_ID,
        "started_utc": _now(),
        "protocol_effective_sha256": protocol["effective_protocol_chain_sha256"],
        "implementation_lock": implementation_lock,
        "source_role": "development_candidate",
        "download_url": record["archive_url"],
        "free_bytes_before_start": free_before,
        "historical_partial_preserved": legacy,
        "member_listing_authorized": False,
        "pickle_access_authorized": False,
        "numeric_access_authorized": False,
        "training_authorized": False,
    }
    _write_json(target_directory / "ACQUISITION_STARTED.json", started)
    last_reported = 0

    def progress(byte_count: int) -> None:
        nonlocal last_reported
        report_interval = 512 * 1024 * 1024
        if byte_count - last_reported >= report_interval:
            last_reported = byte_count
            print(
                json.dumps(
                    {
                        "run_id": RUN_ID,
                        "downloaded_bytes": byte_count,
                        "expected_bytes": contract["expected_size_bytes"],
                    },
                    sort_keys=True,
                ),
                flush=True,
            )

    try:
        request = urllib.request.Request(
            record["archive_url"],
            headers={"User-Agent": "LifeTwin-research-custody/2.1"},
        )
        with urllib.request.urlopen(request, timeout=120) as response:
            transport = {
                "http_status": getattr(response, "status", None),
                "final_url": response.geturl(),
                "content_length": response.headers.get("Content-Length"),
                "content_type": response.headers.get("Content-Type"),
                "etag": response.headers.get("ETag"),
                "last_modified": response.headers.get("Last-Modified"),
            }
            identity = stream_response_to_new_partial(
                response, partial, progress=progress
            )
        validate_byte_identity(
            identity,
            expected_size=contract["expected_size_bytes"],
            expected_md5=contract["expected_md5"],
        )
        if completed.exists():
            raise FileExistsError("verified Stanford A14 completed archive exists")
        partial.replace(completed)
        receipt = {
            "run_id": RUN_ID,
            "execution_status": "completed",
            "computation_status": "completed",
            "completed_utc": _now(),
            "download_success": True,
            "byte_identity_verified": True,
            "transport": transport,
            "archive_path": completed.as_posix(),
            "archive_size_bytes": identity["size_bytes"],
            "archive_md5": identity["md5"],
            "archive_sha256": identity["sha256"],
            "leading_magic_hex": identity["leading_magic_hex"],
            "historical_partial_preserved": legacy,
            "member_names_seen": False,
            "member_payloads_read": False,
            "pickle_static_or_deserialization_access": False,
            "headers_schema_or_rows_seen": False,
            "numeric_values_seen": False,
            "individual_outcomes_seen": False,
            "aggregate_qualification_seen": False,
            "imported_lifetime_labels_opened": False,
            "source_role": "development_candidate_with_processed_byte_custody_only",
            "implementation_lock": implementation_lock,
            "development_family_count_increment": 0,
            "training_authorized": False,
        }
        receipt_path = target_directory / "BYTE_CUSTODY_RECEIPT.json"
        _write_json(receipt_path, receipt)
        manifest_path = target_directory / "BYTE_CUSTODY_MANIFEST.json"
        _write_json(
            manifest_path,
            {
                "run_id": RUN_ID,
                "protocol_effective_sha256": protocol[
                    "effective_protocol_chain_sha256"
                ],
                "receipt_sha256": _sha256(receipt_path),
                "archive_sha256": identity["sha256"],
                "archive_size_bytes": identity["size_bytes"],
                "historical_partial_resumed_or_used_as_seed": False,
                "member_names_seen": False,
                "numeric_values_seen": False,
                "completion_marker_written_last": True,
            },
        )
        _write_json(
            target_directory / "COMPLETE.json",
            {
                "run_id": RUN_ID,
                "computation_status": "completed",
                "receipt_sha256": _sha256(receipt_path),
                "manifest_sha256": _sha256(manifest_path),
                "completion_marker_written_last": True,
            },
        )
    except Exception as exc:
        _write_json(
            target_directory / "FAILED.json",
            {
                "run_id": RUN_ID,
                "computation_status": "failed",
                "failed_utc": _now(),
                "exception_type": type(exc).__name__,
                "exception_message": str(exc),
                "historical_partial_preserved": legacy,
                "new_partial_exists": partial.exists(),
                "new_partial_size_bytes": partial.stat().st_size if partial.exists() else 0,
                "completed_exists": completed.exists(),
                "member_names_seen": False,
                "numeric_values_seen": False,
                "development_family_count_increment": 0,
                "training_authorized": False,
            },
        )
        raise
    print(json.dumps(receipt, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
