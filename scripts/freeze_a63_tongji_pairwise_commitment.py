"""Freeze A63 final model and Tongji prefix-only commitment implementation."""

from __future__ import annotations

from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import sys

import numpy
import sklearn


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A63_TONGJI_PAIRWISE_PREDICTION_COMMITMENT_20260827.json"
)
A62_LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A62_SELECTIVE_PAIRWISE_LODO_IMPLEMENTATION_LOCK_20260827.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A63_TONGJI_PAIRWISE_PREDICTION_COMMITMENT_IMPLEMENTATION_LOCK_20260827.json"
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical(value: object) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")


def main() -> int:
    protocol_path = ROOT / PROTOCOL_REL
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    if protocol.get("status") != "final_model_and_tongji_prefix_commitment_lock_preaccess":
        raise SystemExit("A63 protocol is not in the frozen preaccess state")
    scope = protocol.get("scientific_scope", {})
    if scope.get("tongji_prefix_p100_open_authorized_after_implementation_lock") is not True:
        raise SystemExit("A63 prefix access is not authorized after lock")
    if scope.get("tongji_truth_open_authorized_by_a63") is not False:
        raise SystemExit("A63 must not authorize Tongji truth")

    paths = {
        "protocol": PROTOCOL_REL.as_posix(),
        "freeze_script": "scripts/freeze_a63_tongji_pairwise_commitment.py",
        "runner": "scripts/run_a63_tongji_pairwise_commitment.py",
        "runner_base": "scripts/run_a61_interval_pairwise_lodo.py",
        "module": "src/lifetwin/experiments/a63_tongji_pairwise_commitment.py",
        "a62_module": "src/lifetwin/experiments/a62_selective_pairwise_lodo.py",
        "a61r1_module": "src/lifetwin/experiments/a61r1_interval_pairwise_lodo.py",
        "a61_module": "src/lifetwin/experiments/a61_interval_pairwise_lodo.py",
        "prefix_loader": "src/lifetwin/experiments/a59r2_trajectory_source_within_efficacy.py",
        "feature_base": "src/lifetwin/experiments/a59_trajectory_source_within_efficacy.py",
        "run_reservation": "src/lifetwin/experiments/run_reservation.py",
        "test": "tests/test_a63_tongji_pairwise_commitment.py",
        "a62_test": "tests/test_a62_selective_pairwise_lodo.py",
        "environment_lock": "uv.lock",
        "a62_protocol": protocol["development_gate"]["a62_protocol_path"],
        "a62_complete": protocol["development_gate"]["a62_complete_path"],
        "a62_aggregate": protocol["development_gate"]["a62_aggregate_path"],
        "tongji_package_manifest": protocol["tongji_prefix_binding"]["package_manifest_path"],
        "tongji_feature_schema": protocol["tongji_prefix_binding"]["feature_schema_path"],
    }
    bindings: dict[str, dict[str, str]] = {}
    for role, relative in paths.items():
        path = ROOT / relative
        if not path.is_file():
            raise SystemExit(f"missing A63 implementation binding: {relative}")
        bindings[role] = {"path": relative, "sha256": sha256(path)}
    for role, expected in (
        ("a62_protocol", protocol["development_gate"]["a62_protocol_sha256"]),
        ("a62_complete", protocol["development_gate"]["a62_complete_sha256"]),
        ("a62_aggregate", protocol["development_gate"]["a62_aggregate_sha256"]),
        ("tongji_package_manifest", protocol["tongji_prefix_binding"]["package_manifest_sha256"]),
        ("tongji_feature_schema", protocol["tongji_prefix_binding"]["feature_schema_sha256"]),
    ):
        if bindings[role]["sha256"] != expected:
            raise SystemExit(f"A63 evidence binding drift: {role}")
    a62_aggregate = json.loads(
        (ROOT / protocol["development_gate"]["a62_aggregate_path"]).read_text(
            encoding="utf-8"
        )
    )
    if a62_aggregate.get("advance_gate", {}).get("passed") is not True:
        raise SystemExit("A63 cannot freeze because A62 advance gate did not pass")

    a62_lock = json.loads((ROOT / A62_LOCK_REL).read_text(encoding="utf-8"))
    exact = a62_lock.get("exact_input_bindings")
    if not isinstance(exact, dict) or len(exact) != 3:
        raise SystemExit("A63 development input bindings are malformed")
    for source, item in exact.items():
        for path_key, hash_key in (
            ("prefix_path", "prefix_sha256"),
            ("endpoint_path", "endpoint_sha256"),
        ):
            path = ROOT / item[path_key]
            if not path.is_file() or sha256(path) != item[hash_key]:
                raise SystemExit(f"A63 development input drift: {source}/{path_key}")

    prefix_relative = protocol["tongji_prefix_binding"]["prefix_path"]
    prefix_path = ROOT / prefix_relative
    if not prefix_path.is_file():
        raise SystemExit("A63 Tongji prefix path is missing")
    sealed_prefix_expected = {
        "path": prefix_relative,
        "expected_sha256": protocol["tongji_prefix_binding"]["prefix_sha256"],
        "actual_hash_read_during_freeze": False,
        "payload_values_read_during_freeze": False,
    }
    runtime = {
        "python": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "python_executable_name": Path(sys.executable).name,
        "numpy": numpy.__version__,
        "scikit_learn": sklearn.__version__,
    }
    bundle = hashlib.sha256(
        canonical(
            {
                "bindings": bindings,
                "development_inputs": exact,
                "sealed_prefix_expected": sealed_prefix_expected,
                "runtime": runtime,
            }
        )
    ).hexdigest()
    lock = {
        "schema_version": 1,
        "lock_type": "A63_TONGJI_PAIRWISE_PREDICTION_COMMITMENT_IMPLEMENTATION_LOCK",
        "protocol_id": protocol["protocol_id"],
        "protocol_sha256": sha256(protocol_path),
        "implementation_bundle_sha256": bundle,
        "bindings": bindings,
        "development_input_bindings": exact,
        "sealed_prefix_expected": sealed_prefix_expected,
        "runtime": runtime,
        "written_at_local": datetime.now().astimezone().isoformat(),
        "sequence": [
            "RUN_STARTED",
            "development_input_reverification",
            "final_three_expert_model_fit_and_write",
            "Tongji_prefix_hash_verification_and_open",
            "prediction_commitment_write",
            "COMPLETE"
        ],
        "execution_boundary": {
            "tongji_prefix_access_after_lock": True,
            "tongji_truth_access": False,
            "scoring": False,
            "model_reselection_after_prefix": False,
            "scientific_evidence_increment_before_score": 0,
        },
    }
    output = ROOT / LOCK_REL
    if output.exists():
        raise SystemExit(f"refusing to overwrite A63 lock: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    payload = canonical(lock)
    with output.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    print(
        json.dumps(
            {
                "lock_path": LOCK_REL.as_posix(),
                "lock_sha256": hashlib.sha256(payload).hexdigest(),
                "implementation_bundle_sha256": bundle,
                "tongji_prefix_payload_read": False,
                "tongji_truth_accessed": False,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
