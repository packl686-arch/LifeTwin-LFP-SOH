"""Outcome-free MATLAB container structure inventory for D:\\LFPData candidates.

Only file identity and MATLAB variable metadata (name, shape and class) are
read. No array values, labels, cell IDs or endpoint observations are loaded or
exported. This is a candidate-screening tool, not a qualification runner.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from scipy.io import whosmat


class A52ContractError(ValueError):
    """Raised when a frozen A52 structure-inventory contract fails."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _safe_shape(shape: Any) -> list[int]:
    if not isinstance(shape, tuple):
        raise A52ContractError("MAT variable shape is not a tuple")
    result: list[int] = []
    for dimension in shape:
        if isinstance(dimension, bool) or not isinstance(dimension, int):
            raise A52ContractError("MAT variable shape has a non-integer dimension")
        result.append(dimension)
    return result


def _inventory_file(path: Path, expected_hash: str) -> dict[str, Any]:
    if not path.is_file():
        raise A52ContractError(f"candidate file missing: {path}")
    observed_hash = sha256_file(path)
    if observed_hash != expected_hash:
        raise A52ContractError(
            f"candidate hash mismatch for {path.name}: expected {expected_hash}, observed {observed_hash}"
        )
    try:
        entries = whosmat(path)
    except NotImplementedError as exc:
        return {
            "path": str(path),
            "sha256": observed_hash,
            "file_size_bytes": path.stat().st_size,
            "container_format": "MATLAB_v7_3_or_unsupported_by_scipy_whosmat",
            "variables": [],
            "metadata_read_status": "unsupported_header_reader",
            "metadata_error_type": type(exc).__name__,
        }
    except (OSError, TypeError, ValueError) as exc:
        return {
            "path": str(path),
            "sha256": observed_hash,
            "file_size_bytes": path.stat().st_size,
            "container_format": "MATLAB_reader_error",
            "variables": [],
            "metadata_read_status": "failed_header_read",
            "metadata_error_type": type(exc).__name__,
        }
    variables = []
    for name, shape, matlab_class in entries:
        if not isinstance(name, str) or not name:
            raise A52ContractError("MAT variable name is invalid")
        if not isinstance(matlab_class, str) or not matlab_class:
            raise A52ContractError("MAT variable class is invalid")
        variables.append(
            {
                "name": name,
                "shape": _safe_shape(shape),
                "matlab_class": matlab_class,
            }
        )
    return {
        "path": str(path),
        "sha256": observed_hash,
        "file_size_bytes": path.stat().st_size,
        "container_format": "MATLAB_header_metadata",
        "variables": variables,
        "metadata_read_status": "completed_header_only",
        "payload_values_read": False,
    }


def run_a52(protocol_path: Path, output_path: Path) -> dict[str, Any]:
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    if protocol.get("status") != "preexecution_metadata_only":
        raise A52ContractError("A52 protocol status is not metadata-only preexecution")
    candidates = protocol.get("candidates")
    if not isinstance(candidates, list) or not candidates:
        raise A52ContractError("A52 candidate list is empty")
    files = []
    for candidate in candidates:
        if not isinstance(candidate, dict):
            raise A52ContractError("malformed A52 candidate")
        path = Path(candidate["path"])
        files.append(_inventory_file(path, candidate["sha256"]))
    output = {
        "schema_version": "lifetwin.a52.mat_structure_inventory.v1",
        "protocol_id": protocol["protocol_id"],
        "run_id": protocol["run_id"],
        "status": "completed_outcome_free_container_metadata_inventory",
        "scope": "D:/LFPData candidate MATLAB headers only; no numeric payload, identity, capacity, lifetime or endpoint values",
        "files": files,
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
    run_a52(args.protocol, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
