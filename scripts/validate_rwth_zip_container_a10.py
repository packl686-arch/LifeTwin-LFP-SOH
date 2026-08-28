from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

from lifetwin.data.zip_container_integrity import (
    validate_zip_container_without_member_names,
)
from lifetwin.experiments.q1_protocol_v2_a10 import validate_protocol_a10


RUN_ID = "RWTH_RAW_BYTE_AND_CONTAINER_VALIDATION_V2_1_A10_A1"
EXPECTED_SIZE = 5_444_154_862
EXPECTED_SHA256 = "fec386d79321f4d38f521ec65964f526fc16e1fd230f390389db0a722769d85f"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _zone_identifier(path: Path) -> dict[str, str | None]:
    try:
        zone_text = Path(f"{path}:Zone.Identifier").read_text(
            encoding="utf-8", errors="replace"
        )
    except FileNotFoundError:
        return {"referrer_url": None, "host_url": None}
    values: dict[str, str] = {}
    for line in zone_text.splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            values[key.strip().lower()] = value.strip().rstrip("\x00")
    return {
        "referrer_url": values.get("referrerurl"),
        "host_url": values.get("hosturl"),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    archive = args.archive.resolve()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError("RWTH A10 validation output exists")
    temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    if temporary.exists():
        raise FileExistsError("RWTH A10 validation already in progress")
    temporary.mkdir(parents=True)
    protocol = validate_protocol_a10(root)
    try:
        size = archive.stat().st_size
        with archive.open("rb") as stream:
            magic = stream.read(4).hex()
        sha256 = _sha256(archive)
        if size != EXPECTED_SIZE:
            raise ValueError("RWTH archive size drifted from A10 lock")
        if sha256 != EXPECTED_SHA256:
            raise ValueError("RWTH archive SHA256 drifted from A10 lock")
        if magic != "504b0304":
            raise ValueError("RWTH archive does not begin with ZIP local-file magic")
        container = validate_zip_container_without_member_names(archive)
        result = {
            "run_id": RUN_ID,
            "execution_status": "completed",
            "computation_status": "completed",
            "download_success": True,
            "byte_identity_verified": True,
            "zip_structure_integrity_verified": container[
                "zip_structure_integrity_verified"
            ],
            "archive_size_bytes": size,
            "archive_sha256": sha256,
            "leading_magic_hex": magic,
            "browser_download_metadata": {
                **_zone_identifier(archive),
                "http_status": "not_exposed_by_browser_download",
                "content_length_header": "not_exposed_by_browser_download",
                "content_type_header": "not_exposed_by_browser_download",
                "etag_header": "not_exposed_by_browser_download",
                "last_modified_header": "not_exposed_by_browser_download",
            },
            "container": container,
            "member_names_exported": False,
            "member_payloads_read": False,
            "numeric_rows_seen": False,
            "individual_outcomes_seen": False,
            "aggregate_qualification_seen": False,
            "holdout_role": "process-sealed internal holdout candidate with validated byte custody",
            "source_family_count_increment": 0,
            "formal_holdout_count_increment": 0,
            "model_lock_completed": False,
            "training_authorized": False,
            "holdout_prediction_commitment_authorized": False,
            "holdout_scoring_authorized": False,
        }
        result_path = temporary / "rwth_byte_and_container_validation.json"
        _write_json(result_path, result)
        manifest = {
            "run_id": RUN_ID,
            "protocol_effective_sha256": protocol[
                "effective_protocol_chain_sha256"
            ],
            "result_sha256": _sha256(result_path),
            "result_size_bytes": result_path.stat().st_size,
            "archive_sha256": sha256,
            "member_names_exported": False,
            "member_payloads_read": False,
            "completion_marker_written_last": True,
        }
        manifest_path = temporary / "rwth_byte_and_container_manifest.json"
        _write_json(manifest_path, manifest)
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
            temporary / "failed_attempt.json",
            {
                "run_id": RUN_ID,
                "computation_status": "failed",
                "exception_type": type(exc).__name__,
                "exception_message": str(exc),
                "member_names_exported": False,
                "member_payloads_read": False,
                "formal_holdout_count_increment": 0,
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
