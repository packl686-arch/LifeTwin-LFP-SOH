"""Bounded read-only validator for the A51R5 reproducibility chain.

Unlike the first semantic validator, this revision verifies the external
protocol, execution receipt, parent input hash, run markers, and validator
binding before checking the JSON/Markdown payload semantics.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from lifetwin.experiments.validate_a51r5_payload import (
    A51PayloadValidationError,
    validate_payload,
)


class A51BundleValidationError(ValueError):
    """Raised when an A51R5 external binding or payload check fails."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise A51BundleValidationError(f"cannot load {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise A51BundleValidationError(f"{path} must contain an object")
    return value


def _bound_file(root: Path, path_value: str, expected_hash: str, label: str) -> Path:
    path = root / path_value
    if not path.is_file():
        raise A51BundleValidationError(f"{label} is missing: {path_value}")
    observed = sha256_file(path)
    if observed != expected_hash:
        raise A51BundleValidationError(
            f"{label} hash mismatch: expected {expected_hash}, observed {observed}"
        )
    return path


def validate_bundle(
    project_root: Path,
    output_dir: Path,
    protocol_path: Path,
    receipt_path: Path,
    audit_path: Path,
    validator_path: Path,
) -> dict[str, Any]:
    protocol = _load(protocol_path)
    receipt = _load(receipt_path)
    audit = _load(audit_path)
    aggregate = _load(output_dir / "aggregate_oof_uncertainty.json")
    started = _load(output_dir / "RUN_STARTED.json")
    complete = _load(output_dir / "COMPLETE.json")
    manifest = _load(output_dir / "PAYLOAD_MANIFEST.json")

    run_id = protocol.get("run_id")
    protocol_id = protocol.get("protocol_id")
    if not isinstance(run_id, str) or not isinstance(protocol_id, str):
        raise A51BundleValidationError("protocol run_id/protocol_id missing")
    for label, value in {
        "receipt": receipt,
        "aggregate": aggregate,
        "RUN_STARTED": started,
        "COMPLETE": complete,
    }.items():
        if value.get("run_id") != run_id:
            raise A51BundleValidationError(f"{label} run_id mismatch")
    if receipt.get("protocol_id") != protocol_id or aggregate.get("protocol_id") != protocol_id:
        raise A51BundleValidationError("protocol_id mismatch")

    protocol_rel = protocol_path.relative_to(project_root).as_posix()
    if receipt["protocol"]["path"] != protocol_rel:
        raise A51BundleValidationError("receipt protocol path mismatch")
    if receipt["protocol"]["sha256"] != sha256_file(protocol_path):
        raise A51BundleValidationError("receipt protocol hash mismatch")
    runner_rel = receipt["runner"]["path"]
    test_rel = receipt["tests"]["path"]
    runner_path = _bound_file(project_root, runner_rel, receipt["runner"]["sha256"], "runner")
    test_path = _bound_file(project_root, test_rel, receipt["tests"]["sha256"], "tests")
    if protocol["implementation_binding"]["runner_sha256"] != sha256_file(runner_path):
        raise A51BundleValidationError("protocol runner binding mismatch")
    if protocol["implementation_binding"]["test_sha256"] != sha256_file(test_path):
        raise A51BundleValidationError("protocol test binding mismatch")

    input_binding = protocol["input"]
    if receipt["input"]["path"] != input_binding["path"]:
        raise A51BundleValidationError("receipt input path mismatch")
    input_path = _bound_file(
        project_root, input_binding["path"], input_binding["sha256"], "parent input"
    )
    observed_input_hash = sha256_file(input_path)
    if receipt["input"]["sha256"] != observed_input_hash:
        raise A51BundleValidationError("receipt input hash mismatch")
    if started.get("input_sha256") != observed_input_hash:
        raise A51BundleValidationError("RUN_STARTED input hash mismatch")
    if complete.get("input_sha256") != observed_input_hash:
        raise A51BundleValidationError("COMPLETE input hash mismatch")

    manifest_path = output_dir / "PAYLOAD_MANIFEST.json"
    if complete["payload_manifest"]["sha256"] != sha256_file(manifest_path):
        raise A51BundleValidationError("COMPLETE payload manifest hash mismatch")
    for entry in manifest.get("files", []):
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
            raise A51BundleValidationError("malformed payload manifest entry")
        _bound_file(output_dir, entry["path"], entry["sha256"], "payload")

    payload_hashes = receipt["payload"]
    expected_payloads = {
        "run_started_sha256": output_dir / "RUN_STARTED.json",
        "aggregate_sha256": output_dir / "aggregate_oof_uncertainty.json",
        "report_sha256": output_dir / "source_within_oof_uncertainty_report.md",
        "payload_manifest_sha256": manifest_path,
        "complete_sha256": output_dir / "COMPLETE.json",
    }
    for field, path in expected_payloads.items():
        if payload_hashes.get(field) != sha256_file(path):
            raise A51BundleValidationError(f"receipt payload hash mismatch: {field}")

    audit_rel = receipt["semantic_audit"]["path"]
    if audit_rel != audit_path.relative_to(project_root).as_posix():
        raise A51BundleValidationError("receipt semantic audit path mismatch")
    if receipt["semantic_audit"]["sha256"] != sha256_file(audit_path):
        raise A51BundleValidationError("receipt semantic audit hash mismatch")
    validator_rel = receipt["semantic_audit"]["validator_path"]
    if validator_rel != validator_path.relative_to(project_root).as_posix():
        raise A51BundleValidationError("receipt validator path mismatch")
    if receipt["semantic_audit"]["validator_sha256"] != sha256_file(validator_path):
        raise A51BundleValidationError("receipt validator hash mismatch")
    if audit.get("validation_status") != "passed":
        raise A51BundleValidationError("semantic audit is not passed")
    if audit.get("receipt_path") != receipt_path.relative_to(project_root).as_posix():
        raise A51BundleValidationError("audit receipt path mismatch")
    if audit.get("validator_path") != validator_rel:
        raise A51BundleValidationError("audit validator path mismatch")

    try:
        payload_result = validate_payload(output_dir)
    except A51PayloadValidationError as exc:
        raise A51BundleValidationError(str(exc)) from exc
    for key in (
        "scientific_evidence_increment",
        "source_gate_increment",
        "comparable_family_increment",
        "model_ready_increment",
    ):
        if aggregate.get(key) != 0:
            raise A51BundleValidationError(f"non-zero scientific increment: {key}")
    return {
        "validation_status": "passed",
        "run_id": run_id,
        "protocol_input_binding": "passed",
        "execution_receipt_binding": "passed",
        "payload_hashes": "passed",
        "json_markdown_semantics": payload_result["json_markdown_semantics"],
        "scientific_increment": 0,
    }


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--validator", type=Path, required=True)
    args = parser.parse_args()
    print(
        json.dumps(
            validate_bundle(
                args.project_root,
                args.output_dir,
                args.protocol,
                args.receipt,
                args.audit,
                args.validator,
            ),
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
