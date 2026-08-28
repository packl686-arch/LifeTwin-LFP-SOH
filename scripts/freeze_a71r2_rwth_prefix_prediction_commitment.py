"""Create the immutable A71R2 protocol/implementation dependency lock."""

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
    "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A71R2_RWTH_PREFIX_PREDICTION_COMMITMENT_20260828.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/A71R2_RWTH_PREFIX_PREDICTION_COMMITMENT_IMPLEMENTATION_LOCK_20260828.json"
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
    expected = "LIFETWIN_Q1_V2_1_A71R2_RWTH_PREFIX_PREDICTION_COMMITMENT_20260828"
    if (
        protocol.get("protocol_id") != expected
        or protocol.get("execution_scope", {}).get("execution_authorized") is not True
    ):
        raise SystemExit("A71R2 protocol is not the authorized frozen candidate")
    if (
        protocol.get("execution_scope", {}).get(
            "RUN_STARTED_required_before_archive_open"
        )
        is not True
    ):
        raise SystemExit("A71R2 reservation contract drift")
    for key in (
        "sixth_or_later_session_payload_access_authorized",
        "endpoint_or_lifetime_access_authorized",
        "qualification_counts_authorized",
        "holdout_truth_scoring_authorized",
        "Tongji_access_authorized",
    ):
        if protocol["execution_scope"].get(key) is not False:
            raise SystemExit(f"A71R2 firewall drift: {key}")
    relative_paths = {
        "freezer": "scripts/freeze_a71r2_rwth_prefix_prediction_commitment.py",
        "runner": "scripts/run_a71r2_rwth_prefix_prediction_commitment.py",
        "r2_module": "src/lifetwin/experiments/a71r2_rwth_prefix_prediction_commitment.py",
        "r1_module": "src/lifetwin/experiments/a71r1_rwth_prefix_prediction_commitment.py",
        "a71_module": "src/lifetwin/experiments/a71_rwth_prefix_prediction_commitment.py",
        "a70_module": "src/lifetwin/data/rwth_leaf_schema_a70.py",
        "a65_feature_module": "src/lifetwin/experiments/a65_four_source_pairwise_ood_lodo.py",
        "a67_model_module": "src/lifetwin/experiments/a67_final_four_source_model.py",
        "run_reservation": "src/lifetwin/experiments/run_reservation.py",
        "tests_r1": "tests/test_a71r1_rwth_prefix_prediction_commitment.py",
        "tests_r2": "tests/test_a71r2_rwth_prefix_prediction_commitment.py",
        "a70_tests": "tests/test_rwth_leaf_schema_a70.py",
        "environment": "uv.lock",
        "protocol_parent": "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A71R1_RWTH_PREFIX_PREDICTION_COMMITMENT_20260828.json",
        "parent_failed": "research/early_cycle_shift/q1_v2_outputs/a71r1_rwth_prefix_prediction_commitment_a1/FAILED.json",
        "a70_complete": "research/early_cycle_shift/q1_v2_outputs/a70_rwth_session_leaf_schema_a1/COMPLETE.json",
        "a70_manifest": "research/early_cycle_shift/q1_v2_outputs/a70_rwth_session_leaf_schema_a1/PAYLOAD_MANIFEST.json",
        "a70_result": "research/early_cycle_shift/q1_v2_outputs/a70_rwth_session_leaf_schema_a1/rwth_session_leaf_schema_inventory.json",
        "a67_complete": "research/early_cycle_shift/q1_v2_outputs/a67_final_four_source_model_a1/COMPLETE.json",
        "a67_manifest": "research/early_cycle_shift/q1_v2_outputs/a67_final_four_source_model_a1/PAYLOAD_MANIFEST.json",
        "a67_model_commitment": "research/early_cycle_shift/q1_v2_outputs/a67_final_four_source_model_a1/final_model_commitment.json",
        "a67_random_forest": "research/early_cycle_shift/q1_v2_outputs/a67_final_four_source_model_a1/final_random_forest_bundle.joblib",
        "rwth_metadata_evidence": "research/early_cycle_shift/RWTH_818642_METADATA_AUDIT_V0.json",
    }
    bindings = {}
    for role, relative in relative_paths.items():
        path = ROOT / relative
        if not path.is_file():
            raise SystemExit(f"missing A71R2 binding: {relative}")
        bindings[role] = {
            "path": relative,
            "size_bytes": path.stat().st_size,
            "sha256": sha256(path),
        }
    archive = Path(protocol["archive_binding"]["path"])
    if (
        not archive.is_file()
        or archive.stat().st_size != protocol["archive_binding"]["size_bytes"]
    ):
        raise SystemExit("A71R2 archive path/size drift")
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
        "lock_type": "A71R2_RWTH_PREFIX_PREDICTION_COMMITMENT_IMPLEMENTATION_LOCK",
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
            "A67_model_sealed_before_RWTH_numeric_access": True,
            "RWTH_numeric_rows_read_during_freeze": False,
            "endpoint_or_truth_accessed": False,
            "qualification_counts_computed": False,
            "prediction_commitment_created": False,
            "scientific_evidence_increment": 0,
            "current_pointer_unchanged": True,
        },
    }
    output = ROOT / LOCK_REL
    if output.exists():
        raise SystemExit(f"refusing to overwrite A71R2 lock: {output}")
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
