"""Outcome-free MATLAB v7.3 header inventory for D:\\LFPData candidates.

The runner invokes MATLAB's ``whos('-file', ...)`` only.  It records variable
name, shape, class and byte metadata; it never evaluates a variable or exports
an array, cell identity, capacity, lifetime or endpoint value.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any


class A53ContractError(ValueError):
    """Raised when the frozen MATLAB header-only contract fails."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def parse_header_lines(stdout: str) -> list[dict[str, Any]]:
    """Parse only the explicit A53VAR metadata lines emitted by MATLAB."""

    entries: list[dict[str, Any]] = []
    for line in stdout.splitlines():
        if not line.startswith("A53VAR|"):
            continue
        parts = line.split("|", 4)
        if len(parts) != 5:
            raise A53ContractError("malformed MATLAB header metadata line")
        _, name, shape, matlab_class, byte_text = parts
        if (
            not name
            or not matlab_class
            or matlab_class.strip() != matlab_class
            or not re.fullmatch(r"(?:\[[0-9 ]+\]|\[\])", shape)
        ):
            raise A53ContractError("invalid MATLAB header metadata field")
        if not byte_text.isdigit():
            raise A53ContractError("MATLAB byte metadata is not an integer")
        entries.append(
            {
                "name": name,
                "shape_text": shape,
                "matlab_class": matlab_class,
                "bytes": int(byte_text),
            }
        )
    return entries


def _matlab_literal(path: str) -> str:
    return path.replace("'", "''")


def _inventory_file(
    candidate: dict[str, Any], matlab_executable: Path, timeout_seconds: int
) -> dict[str, Any]:
    path = Path(candidate["path"])
    if not path.is_file():
        raise A53ContractError(f"candidate file missing: {path}")
    observed_hash = sha256_file(path)
    if observed_hash != candidate["sha256"]:
        raise A53ContractError(
            f"candidate hash mismatch for {path.name}: expected {candidate['sha256']}, observed {observed_hash}"
        )
    script = (
        f"f='{_matlab_literal(str(path).replace(chr(92), '/'))}'; "
        "w=whos('-file',f); "
        "for i=1:numel(w), fprintf('A53VAR|%s|%s|%s|%d\\n',w(i).name,mat2str(w(i).size),w(i).class,w(i).bytes); end"
    )
    try:
        completed = subprocess.run(
            [str(matlab_executable), "-batch", script],
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {
            "path": str(path),
            "sha256": observed_hash,
            "file_size_bytes": path.stat().st_size,
            "metadata_read_status": "failed_header_read",
            "metadata_error_type": type(exc).__name__,
            "payload_values_read": False,
            "variables": [],
        }
    if completed.returncode != 0:
        return {
            "path": str(path),
            "sha256": observed_hash,
            "file_size_bytes": path.stat().st_size,
            "metadata_read_status": "failed_header_read",
            "metadata_error_type": "MATLABNonzeroExit",
            "matlab_exit_code": completed.returncode,
            "payload_values_read": False,
            "variables": [],
        }
    variables = parse_header_lines(completed.stdout)
    if not variables:
        return {
            "path": str(path),
            "sha256": observed_hash,
            "file_size_bytes": path.stat().st_size,
            "metadata_read_status": "failed_header_read",
            "metadata_error_type": "empty_metadata_protocol",
            "matlab_exit_code": completed.returncode,
            "payload_values_read": False,
            "variables": [],
        }
    return {
        "path": str(path),
        "sha256": observed_hash,
        "file_size_bytes": path.stat().st_size,
        "metadata_read_status": "completed_header_only",
        "variables": variables,
        "matlab_exit_code": completed.returncode,
        "payload_values_read": False,
    }


def run_a53(protocol_path: Path, output_path: Path) -> dict[str, Any]:
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    if protocol.get("status") != "preexecution_metadata_only":
        raise A53ContractError("A53 protocol is not metadata-only preexecution")
    matlab = Path(protocol["matlab_executable"])
    expected_matlab_hash = protocol.get("matlab_executable_sha256")
    if not matlab.is_file() or sha256_file(matlab) != expected_matlab_hash:
        raise A53ContractError("MATLAB executable identity mismatch")
    candidates = protocol.get("candidates")
    if not isinstance(candidates, list) or not candidates:
        raise A53ContractError("A53 candidate list is empty")
    timeout_seconds = int(protocol.get("per_file_timeout_seconds", 120))
    files = [_inventory_file(candidate, matlab, timeout_seconds) for candidate in candidates]
    failed_files = [
        item for item in files if item["metadata_read_status"] != "completed_header_only"
    ]
    if not failed_files:
        run_status = "completed_outcome_free_matlab_header_inventory"
    elif len(failed_files) == len(files):
        run_status = "failed_closed"
    else:
        run_status = "partial_failed"
    output = {
        "schema_version": "lifetwin.a53.matlab_mat_header_inventory.v1",
        "protocol_id": protocol["protocol_id"],
        "run_id": protocol["run_id"],
        "status": run_status,
        "scope": "D:/LFPData MATLAB v7.3 candidates; MATLAB whos-file metadata only",
        "files": files,
        "file_count": len(files),
        "failed_file_count": len(failed_files),
        "candidate_assessment": {
            "qualification_attempted": False,
            "measurement_comparability_evaluated": False,
            "endpoint_events_evaluated": False,
            "source_family_increment": 0,
            "comparable_family_increment": 0,
            "model_ready_increment": 0,
            "holdout_accessed": False,
        },
        "payload_values_read": False,
        "individual_rows_exported": False,
        "scientific_evidence_increment": 0,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return output


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run_a53(args.protocol, args.output)
    return 0 if result["status"] == "completed_outcome_free_matlab_header_inventory" else 1


if __name__ == "__main__":
    raise SystemExit(main())
