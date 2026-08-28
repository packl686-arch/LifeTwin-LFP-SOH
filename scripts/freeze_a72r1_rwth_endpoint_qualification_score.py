"""Freeze A72R1 protocol and the exact implementation/input bytes."""

from __future__ import annotations

from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import sys

import joblib
import numpy
import sklearn

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A72R1_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_20260828.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/A72R1_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_IMPLEMENTATION_LOCK_20260828.json"
)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def canonical(value: object) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
        + "\n"
    ).encode()


def main() -> int:
    protocol_path = ROOT / PROTOCOL_REL
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    expected = (
        "LIFETWIN_Q1_V2_1_A72R1_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_20260828"
    )
    if (
        protocol.get("protocol_id") != expected
        or protocol.get("status")
        != "post_A72_final_aggregate_write_failure_preexecution"
    ):
        raise SystemExit("A72R1 protocol identity/status drift")
    if protocol.get("execution_scope", {}).get("execution_authorized") is not True:
        raise SystemExit("A72R1 execution is not authorized")
    paths = {
        "freezer": "scripts/freeze_a72r1_rwth_endpoint_qualification_score.py",
        "runner": "scripts/run_a72r1_rwth_endpoint_qualification_score.py",
        "base_runner": "scripts/run_a72_rwth_endpoint_qualification_score.py",
        "a72_module": "src/lifetwin/experiments/a72_rwth_endpoint_qualification_score.py",
        "a71_module": "src/lifetwin/experiments/a71_rwth_prefix_prediction_commitment.py",
        "a71r3_module": "src/lifetwin/experiments/a71r3_rwth_prefix_prediction_commitment.py",
        "a70_module": "src/lifetwin/data/rwth_leaf_schema_a70.py",
        "run_reservation": "src/lifetwin/experiments/run_reservation.py",
        "tests_a72": "tests/test_a72_rwth_endpoint_qualification_score.py",
        "environment": "uv.lock",
        "a71r3_complete": "research/early_cycle_shift/q1_v2_outputs/a71r3_rwth_prefix_prediction_commitment_a1/COMPLETE.json",
        "a71r3_manifest": "research/early_cycle_shift/q1_v2_outputs/a71r3_rwth_prefix_prediction_commitment_a1/PAYLOAD_MANIFEST.json",
        "a71r3_result": "research/early_cycle_shift/q1_v2_outputs/a71r3_rwth_prefix_prediction_commitment_a1/rwth_prediction_commitment.json",
        "a71r3_prefix": "research/early_cycle_shift/q1_v2_outputs/a71r3_rwth_prefix_prediction_commitment_a1/prefix_access_receipt.jsonl",
        "a71r3_pairs": "research/early_cycle_shift/q1_v2_outputs/a71r3_rwth_prefix_prediction_commitment_a1/rwth_pairwise_prediction_commitment.jsonl",
        "a70_result": "research/early_cycle_shift/q1_v2_outputs/a70_rwth_session_leaf_schema_a1/rwth_session_leaf_schema_inventory.json",
        "a72_failed": "research/early_cycle_shift/q1_v2_outputs/a72_rwth_endpoint_qualification_and_holdout_score_a1/FAILED.json",
    }
    bindings = {}
    for role, relative in paths.items():
        path = ROOT / relative
        if not path.is_file():
            raise SystemExit(f"missing A72R1 binding: {relative}")
        bindings[role] = {
            "path": relative,
            "size_bytes": path.stat().st_size,
            "sha256": sha256(path),
        }
    parent = protocol["parent_prefix_commitment"]
    for role, expected_hash in (
        ("a71r3_complete", parent["COMPLETE_sha256"]),
        ("a71r3_manifest", parent["PAYLOAD_MANIFEST_sha256"]),
        ("a71r3_result", parent["result_sha256"]),
        ("a71r3_pairs", parent["pairwise_predictions_sha256"]),
    ):
        if bindings[role]["sha256"] != expected_hash:
            raise SystemExit(f"A71R3 parent hash drift: {role}")
    archive = Path(protocol["archive_binding"]["path"])
    if (
        not archive.is_file()
        or archive.stat().st_size != protocol["archive_binding"]["size_bytes"]
    ):
        raise SystemExit("A72R1 archive path/size drift")
    runtime = {
        "python": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "python_executable_name": Path(sys.executable).name,
        "numpy": numpy.__version__,
        "scikit_learn": sklearn.__version__,
        "joblib": joblib.__version__,
        "zipfile_module": "stdlib",
    }
    bundle = hashlib.sha256(
        canonical(
            {
                "protocol_sha256": sha256(protocol_path),
                "bindings": bindings,
                "archive_identity": protocol["archive_binding"],
                "runtime": runtime,
            }
        )
    ).hexdigest()
    lock = {
        "schema_version": 1,
        "lock_type": "A72R1_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_IMPLEMENTATION_LOCK",
        "protocol_id": expected,
        "protocol_sha256": sha256(protocol_path),
        "implementation_bundle_sha256": bundle,
        "bindings": bindings,
        "archive_identity": {
            **protocol["archive_binding"],
            "payload_hash_reverified_only_after_RUN_STARTED": True,
        },
        "runtime": runtime,
        "written_at_local": datetime.now().astimezone().isoformat(),
        "execution_boundary": {
            "A71R3_prediction_sealed_before_later_session_access": True,
            "endpoint_truth_accessed_during_freeze": False,
            "model_reselection": False,
            "development_training": False,
            "tongji_accessed": False,
            "current_pointer_before_score": "A44R2",
        },
    }
    output = ROOT / LOCK_REL
    if output.exists():
        raise SystemExit(f"refusing to overwrite A72R1 lock: {output}")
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
                "runtime": runtime,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
