"""Freeze A71 prefix extraction, sealed model, and all parent evidence bytes."""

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
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A71_RWTH_PREFIX_PREDICTION_COMMITMENT_20260828.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A71_RWTH_PREFIX_PREDICTION_COMMITMENT_IMPLEMENTATION_LOCK_20260828.json"
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical(value: object) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
        + "\n"
    ).encode("utf-8")


def main() -> int:
    protocol_path = ROOT / PROTOCOL_REL
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    expected = "LIFETWIN_Q1_V2_1_A71_RWTH_PREFIX_PREDICTION_COMMITMENT_20260828"
    if protocol.get("protocol_id") != expected:
        raise SystemExit("A71 protocol identity drift")
    if (
        protocol.get("status")
        != "post_A70_schema_pre_first_RWTH_numeric_row_pre_endpoint_prequalification_preexecution"
    ):
        raise SystemExit("A71 protocol is not frozen preexecution")
    scope = protocol.get("execution_scope", {})
    if scope.get("execution_authorized") is not True:
        raise SystemExit("A71 execution is not authorized")
    if scope.get("RUN_STARTED_required_before_archive_open") is not True:
        raise SystemExit("A71 reservation contract drift")
    for forbidden in (
        "sixth_or_later_session_payload_access_authorized",
        "endpoint_or_lifetime_access_authorized",
        "qualification_counts_authorized",
        "holdout_truth_scoring_authorized",
        "Tongji_access_authorized",
    ):
        if scope.get(forbidden) is not False:
            raise SystemExit(f"A71 firewall drift: {forbidden}")

    paths = {
        "freezer": "scripts/freeze_a71_rwth_prefix_prediction_commitment.py",
        "runner": "scripts/run_a71_rwth_prefix_prediction_commitment.py",
        "a71_module": "src/lifetwin/experiments/a71_rwth_prefix_prediction_commitment.py",
        "a70_module": "src/lifetwin/data/rwth_leaf_schema_a70.py",
        "a65_feature_module": "src/lifetwin/experiments/a65_four_source_pairwise_ood_lodo.py",
        "a67_model_module": "src/lifetwin/experiments/a67_final_four_source_model.py",
        "run_reservation": "src/lifetwin/experiments/run_reservation.py",
        "tests": "tests/test_a71_rwth_prefix_prediction_commitment.py",
        "a70_tests": "tests/test_rwth_leaf_schema_a70.py",
        "environment": "uv.lock",
        "a70_complete": (
            "research/early_cycle_shift/q1_v2_outputs/"
            "a70_rwth_session_leaf_schema_a1/COMPLETE.json"
        ),
        "a70_manifest": (
            "research/early_cycle_shift/q1_v2_outputs/"
            "a70_rwth_session_leaf_schema_a1/PAYLOAD_MANIFEST.json"
        ),
        "a70_result": (
            "research/early_cycle_shift/q1_v2_outputs/"
            "a70_rwth_session_leaf_schema_a1/rwth_session_leaf_schema_inventory.json"
        ),
        "a70_lock": (
            "research/early_cycle_shift/q1_protocol_v2/"
            "A70_RWTH_SESSION_LEAF_SCHEMA_IMPLEMENTATION_LOCK_20260828.json"
        ),
        "a67_complete": (
            "research/early_cycle_shift/q1_v2_outputs/"
            "a67_final_four_source_model_a1/COMPLETE.json"
        ),
        "a67_manifest": (
            "research/early_cycle_shift/q1_v2_outputs/"
            "a67_final_four_source_model_a1/PAYLOAD_MANIFEST.json"
        ),
        "a67_model_commitment": (
            "research/early_cycle_shift/q1_v2_outputs/"
            "a67_final_four_source_model_a1/final_model_commitment.json"
        ),
        "a67_random_forest": (
            "research/early_cycle_shift/q1_v2_outputs/"
            "a67_final_four_source_model_a1/final_random_forest_bundle.joblib"
        ),
        "a67_lock": (
            "research/early_cycle_shift/q1_protocol_v2/"
            "A67_FINAL_FOUR_SOURCE_MODEL_IMPLEMENTATION_LOCK_20260828.json"
        ),
        "rwth_metadata_evidence": "research/early_cycle_shift/RWTH_818642_METADATA_AUDIT_V0.json",
    }
    bindings = {}
    for role, relative in paths.items():
        path = ROOT / relative
        if not path.is_file():
            raise SystemExit(f"missing A71 binding: {relative}")
        bindings[role] = {
            "path": relative,
            "size_bytes": path.stat().st_size,
            "sha256": sha256(path),
        }
    parent = protocol["A70_parent"]
    for role, expected_hash in (
        ("a70_complete", parent["COMPLETE_sha256"]),
        ("a70_manifest", parent["PAYLOAD_MANIFEST_sha256"]),
        ("a70_result", parent["result_sha256"]),
    ):
        if bindings[role]["sha256"] != expected_hash:
            raise SystemExit(f"A71 A70 parent hash drift: {role}")
    model = protocol["sealed_model"]
    for role, expected_hash in (
        ("a67_complete", model["COMPLETE_sha256"]),
        ("a67_manifest", model["PAYLOAD_MANIFEST_sha256"]),
        ("a67_model_commitment", model["final_model_commitment_sha256"]),
        ("a67_random_forest", model["random_forest_joblib_sha256"]),
    ):
        if bindings[role]["sha256"] != expected_hash:
            raise SystemExit(f"A71 A67 model hash drift: {role}")
    a70 = json.loads((ROOT / paths["a70_result"]).read_text(encoding="utf-8"))
    if (
        a70.get("session_archive_count") != parent["session_count"]
        or a70.get("completed_session_archive_count")
        != parent["nonempty_single_CSV_session_count"]
        or a70.get("empty_session_archive_count") != parent["known_empty_session_count"]
        or a70.get("numeric_rows_read") is not False
    ):
        raise SystemExit("A71 A70 schema evidence drift")
    metadata = json.loads(
        (ROOT / paths["rwth_metadata_evidence"]).read_text(encoding="utf-8")
    )
    if (
        metadata.get("protocol", {}).get("physical_cell_count") != 48
        or metadata.get("protocol", {}).get("rpt_capacity_measurement")
        != "2 A discharge capacity at 25 C"
        or metadata.get("protocol", {}).get("capacity_semantics_warning")
        != "partial-window aging charge turnover must not be used as full-cell SOH; L80 must use RPT capacity"
    ):
        raise SystemExit("A71 official RWTH measurement-semantics evidence drift")
    archive = Path(protocol["archive_binding"]["path"])
    if not archive.is_file() or archive.stat().st_size != protocol["archive_binding"][
        "size_bytes"
    ]:
        raise SystemExit("A71 archive path/size drift")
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
        "lock_type": "A71_RWTH_PREFIX_PREDICTION_COMMITMENT_IMPLEMENTATION_LOCK",
        "protocol_id": protocol["protocol_id"],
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
        raise SystemExit(f"refusing to overwrite A71 lock: {output}")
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
