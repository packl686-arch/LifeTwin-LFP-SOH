"""Freeze the A66 fixed confidence selector and its immutable A65 input."""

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
    "PROTOCOL_V2_1_AMENDMENT_A66_POOLED_CONFIDENCE_SELECTOR_20260828.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A66_POOLED_CONFIDENCE_SELECTOR_IMPLEMENTATION_LOCK_20260828.json"
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode(
        "utf-8"
    )


def main() -> int:
    protocol_path = ROOT / PROTOCOL_REL
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    if protocol.get("status") != "post_a65_result_informed_fixed_selector_preexecution":
        raise SystemExit("A66 protocol is not in the frozen preexecution state")
    if protocol.get("scientific_scope", {}).get("execution_authorized") is not True:
        raise SystemExit("A66 execution is not authorized")
    paths = {
        "protocol": PROTOCOL_REL.as_posix(),
        "freezer": "scripts/freeze_a66_pooled_confidence_selector.py",
        "runner": "scripts/run_a66_pooled_confidence_selector.py",
        "module": "src/lifetwin/experiments/a66_pooled_confidence_selector.py",
        "metric_contract": "src/lifetwin/experiments/a61_interval_pairwise_lodo.py",
        "run_reservation": "src/lifetwin/experiments/run_reservation.py",
        "tests": "tests/test_a66_pooled_confidence_selector.py",
        "environment": "uv.lock",
    }
    bindings = {}
    for role, relative in paths.items():
        path = ROOT / relative
        if not path.is_file():
            raise SystemExit(f"missing A66 binding: {relative}")
        bindings[role] = {
            "path": relative,
            "size_bytes": path.stat().st_size,
            "sha256": sha256(path),
        }
    parent = protocol["parent_A65"]
    exact_parent = {}
    for role, path_key, hash_key in (
        ("complete", "COMPLETE_path", "COMPLETE_sha256"),
        ("payload_manifest", "PAYLOAD_MANIFEST_path", "PAYLOAD_MANIFEST_sha256"),
        ("pair_predictions", "pair_predictions_path", "pair_predictions_sha256"),
    ):
        path = ROOT / parent[path_key]
        if not path.is_file() or sha256(path) != parent[hash_key]:
            raise SystemExit(f"A66 parent input drift: {role}")
        exact_parent[role] = {
            "path": parent[path_key],
            "size_bytes": path.stat().st_size,
            "sha256": parent[hash_key],
        }
    runtime = {
        "python": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "python_executable_name": Path(sys.executable).name,
        "numpy": numpy.__version__,
        "scikit_learn": sklearn.__version__,
    }
    bundle = hashlib.sha256(
        canonical({"bindings": bindings, "exact_parent": exact_parent, "runtime": runtime})
    ).hexdigest()
    lock = {
        "schema_version": 1,
        "lock_type": "A66_POOLED_CONFIDENCE_SELECTOR_IMPLEMENTATION_LOCK",
        "protocol_id": protocol["protocol_id"],
        "protocol_sha256": sha256(protocol_path),
        "implementation_bundle_sha256": bundle,
        "bindings": bindings,
        "exact_parent_bindings": exact_parent,
        "runtime": runtime,
        "written_at_local": datetime.now().astimezone().isoformat(),
        "execution_boundary": {
            "post_A65_result_informed_development": True,
            "model_refit": False,
            "strict_finite_pair_payload_only": True,
            "current_pointer_unchanged": True,
            "scientific_evidence_increment": 0,
            "tongji_any_access": False,
            "rwth_any_access": False,
        },
    }
    output = ROOT / LOCK_REL
    if output.exists():
        raise SystemExit(f"refusing to overwrite A66 lock: {output}")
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
