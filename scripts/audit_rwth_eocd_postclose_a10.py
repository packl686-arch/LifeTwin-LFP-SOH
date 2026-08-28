from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
from pathlib import Path


RUN_ID = "RWTH_A10_POSTCLOSE_EOCD_FIXED_FIELD_DIAGNOSTIC_20260824"
EXPECTED_A10_FAILURE_SHA256 = (
    "a79432684b88be242c0b5915ef9afc4ba63c7dcde28b2588da01a25e5d47e51f"
)
EOCD_SIGNATURE = b"PK\x05\x06"
ZIP64_LOCATOR_SIGNATURE = b"PK\x06\x07"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--a10-failure", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    archive = args.archive.resolve()
    failure = args.a10_failure.resolve()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError("RWTH A10 post-close diagnostic output exists")
    if _sha256(failure) != EXPECTED_A10_FAILURE_SHA256:
        raise ValueError("A10 failed-attempt artifact drifted")
    temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    temporary.mkdir(parents=True)
    try:
        size = archive.stat().st_size
        tail_size = min(size, 22 + 65_535)
        with archive.open("rb") as stream:
            stream.seek(size - tail_size)
            tail = stream.read(tail_size)
            relative = tail.rfind(EOCD_SIGNATURE)
            if relative < 0 or len(tail) - relative < 22:
                raise ValueError("EOCD fixed record unavailable")
            eocd_offset = size - tail_size + relative
            eocd = tail[relative : relative + 22]
            (
                signature,
                disk_number,
                central_directory_disk,
                entries_on_disk_16,
                total_entries_16,
                central_directory_size_32,
                central_directory_offset_32,
                comment_length,
            ) = struct.unpack("<4s4H2LH", eocd)
            if signature != EOCD_SIGNATURE or eocd_offset + 22 + comment_length != size:
                raise ValueError("EOCD fixed record is not the terminal record")
            locator_offset = eocd_offset - 20
            stream.seek(locator_offset)
            locator = stream.read(20)
            (
                locator_signature,
                zip64_disk,
                zip64_eocd_offset,
                disk_count,
            ) = struct.unpack("<4sLQL", locator)
            if locator_signature != ZIP64_LOCATOR_SIGNATURE:
                raise ValueError("ZIP64 locator is unavailable")
        result = {
            "run_id": RUN_ID,
            "computation_status": "completed",
            "timing": "post_A10_failed_run_pre_A11_correction",
            "A10_failure_sha256": EXPECTED_A10_FAILURE_SHA256,
            "archive_size_bytes": size,
            "fixed_field_diagnostic": {
                "eocd_offset": eocd_offset,
                "disk_number": disk_number,
                "central_directory_disk": central_directory_disk,
                "entries_on_disk_16": entries_on_disk_16,
                "total_entries_16": total_entries_16,
                "central_directory_size_32": central_directory_size_32,
                "central_directory_offset_32": central_directory_offset_32,
                "comment_length": comment_length,
                "zip64_locator_offset": locator_offset,
                "zip64_disk": zip64_disk,
                "zip64_eocd_offset": zip64_eocd_offset,
                "disk_count": disk_count,
            },
            "interpretation": (
                "traditional EOCD uses ZIP64 sentinel values; ZIP64 locator declares "
                "one disk, so the A10 parser rejected before consulting authoritative "
                "ZIP64 fields"
            ),
            "member_names_read_or_returned": False,
            "member_payloads_read": False,
            "CSV_headers_or_rows_read": False,
            "numeric_values_seen": False,
            "individual_outcomes_seen": False,
            "aggregate_qualification_seen": False,
            "scientific_gate_count_increment": 0,
            "training_authorized": False,
        }
        result_path = temporary / "postclose_eocd_fixed_field_diagnostic.json"
        _write_json(result_path, result)
        manifest_path = temporary / "manifest.json"
        _write_json(
            manifest_path,
            {
                "run_id": RUN_ID,
                "result_sha256": _sha256(result_path),
                "member_names_read_or_returned": False,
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
    except Exception:
        _write_json(
            temporary / "failed_attempt.json",
            {
                "run_id": RUN_ID,
                "computation_status": "failed",
                "member_names_read_or_returned": False,
                "member_payloads_read": False,
            },
        )
        temporary.replace(output)
        raise
    temporary.replace(output)
    print(json.dumps(result, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
