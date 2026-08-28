"""Freeze A67 final-model code and all four development inputs."""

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
    "PROTOCOL_V2_1_AMENDMENT_A67_FINAL_FOUR_SOURCE_MODEL_20260828.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A67_FINAL_FOUR_SOURCE_MODEL_IMPLEMENTATION_LOCK_20260828.json"
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def main() -> int:
    protocol_path = ROOT / PROTOCOL_REL
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    if protocol.get("status") != "post_a66_positive_development_gate_final_model_preexecution_pre_RWTH_member_access":
        raise SystemExit("A67 protocol is not in its final preexecution state")
    scope = protocol.get("scientific_scope", {})
    if scope.get("development_training_authorized") is not True:
        raise SystemExit("A67 development training is not authorized")
    if scope.get("rwth_member_listing_authorized") is not False:
        raise SystemExit("A67 RWTH member firewall drift")
    paths = {
        "protocol": PROTOCOL_REL.as_posix(),
        "freezer": "scripts/freeze_a67_final_four_source_model.py",
        "runner": "scripts/run_a67_final_four_source_model.py",
        "module": "src/lifetwin/experiments/a67_final_four_source_model.py",
        "a65_module": "src/lifetwin/experiments/a65_four_source_pairwise_ood_lodo.py",
        "pair_contract": "src/lifetwin/experiments/a61_interval_pairwise_lodo.py",
        "p100_loader": "src/lifetwin/experiments/a59r2_trajectory_source_within_efficacy.py",
        "p100_feature_base": "src/lifetwin/experiments/a59_trajectory_source_within_efficacy.py",
        "farasis_loader": "src/lifetwin/data/farasis_rpt_prefix_a58.py",
        "farasis_grouped_reducer": "src/lifetwin/data/farasis_grouped_rpt_a56r6.py",
        "farasis_endpoint": "src/lifetwin/data/farasis_rpt_observation_a56.py",
        "run_reservation": "src/lifetwin/experiments/run_reservation.py",
        "tests": "tests/test_a67_final_four_source_model.py",
        "a65_tests": "tests/test_a65_four_source_pairwise_ood_lodo.py",
        "environment": "uv.lock",
        "a66_complete": "research/early_cycle_shift/q1_v2_outputs/a66_pooled_confidence_selector_a1/COMPLETE.json",
        "a66_aggregate": "research/early_cycle_shift/q1_v2_outputs/a66_pooled_confidence_selector_a1/aggregate_confidence_selector.json",
        "a66_lock": "research/early_cycle_shift/q1_protocol_v2/A66_POOLED_CONFIDENCE_SELECTOR_IMPLEMENTATION_LOCK_20260828.json",
    }
    bindings = {}
    for role, relative in paths.items():
        path = ROOT / relative
        if not path.is_file():
            raise SystemExit(f"missing A67 binding: {relative}")
        bindings[role] = {
            "path": relative,
            "size_bytes": path.stat().st_size,
            "sha256": sha256(path),
        }
    exact = protocol.get("exact_development_inputs")
    if not isinstance(exact, dict) or len(exact) != 4:
        raise SystemExit("A67 exact inputs are malformed")
    verified = {}
    for source, item in exact.items():
        verified[source] = dict(item)
        if source == "FARASIS_COMMERCIAL_NMC":
            path = Path(item["archive_path"])
            if (
                not path.is_file()
                or path.stat().st_size != item["archive_size_bytes"]
                or sha256(path) != item["archive_sha256"]
            ):
                raise SystemExit("A67 Farasis archive drift")
            continue
        for path_key, hash_key in (
            ("prefix_path", "prefix_sha256"),
            ("endpoint_path", "endpoint_sha256"),
        ):
            path = ROOT / item[path_key]
            if not path.is_file() or sha256(path) != item[hash_key]:
                raise SystemExit(f"A67 exact input drift: {source}/{path_key}")
    runtime = {
        "python": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "python_executable_name": Path(sys.executable).name,
        "numpy": numpy.__version__,
        "scikit_learn": sklearn.__version__,
        "joblib": joblib.__version__,
    }
    bundle = hashlib.sha256(
        canonical({"bindings": bindings, "exact_inputs": verified, "runtime": runtime})
    ).hexdigest()
    lock = {
        "schema_version": 1,
        "lock_type": "A67_FINAL_FOUR_SOURCE_MODEL_IMPLEMENTATION_LOCK",
        "protocol_id": protocol["protocol_id"],
        "protocol_sha256": sha256(protocol_path),
        "implementation_bundle_sha256": bundle,
        "bindings": bindings,
        "exact_development_inputs": verified,
        "runtime": runtime,
        "written_at_local": datetime.now().astimezone().isoformat(),
        "execution_boundary": {
            "final_model_before_RWTH_member_access": True,
            "rwth_any_access": False,
            "tongji_any_access": False,
            "scientific_evidence_increment": 0,
            "current_pointer_unchanged": True,
        },
    }
    output = ROOT / LOCK_REL
    if output.exists():
        raise SystemExit(f"refusing to overwrite A67 lock: {output}")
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
                "runtime": runtime,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
