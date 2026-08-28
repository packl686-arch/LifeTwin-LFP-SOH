"""Freeze the A61R1 bounded-probability LODO implementation."""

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
    "PROTOCOL_V2_1_AMENDMENT_A61R1_INTERVAL_PAIRWISE_LODO_20260827.json"
)
PARENT_PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A61_INTERVAL_PAIRWISE_LODO_20260827.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A61R1_INTERVAL_PAIRWISE_LODO_IMPLEMENTATION_LOCK_20260827.json"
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
    parent_path = ROOT / PARENT_PROTOCOL_REL
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    parent = json.loads(parent_path.read_text(encoding="utf-8"))
    if protocol.get("status") != "post_a61_execution_failure_forward_numerical_correction_preexecution":
        raise SystemExit("A61R1 protocol is not in the frozen preexecution state")
    if protocol.get("parent_protocol", {}).get("sha256") != sha256(parent_path):
        raise SystemExit("A61R1 parent protocol hash drift")

    paths = {
        "protocol": PROTOCOL_REL.as_posix(),
        "parent_protocol": PARENT_PROTOCOL_REL.as_posix(),
        "freeze_script": "scripts/freeze_a61r1_interval_pairwise_lodo.py",
        "runner": "scripts/run_a61r1_interval_pairwise_lodo.py",
        "runner_base": "scripts/run_a61_interval_pairwise_lodo.py",
        "module": "src/lifetwin/experiments/a61r1_interval_pairwise_lodo.py",
        "module_base": "src/lifetwin/experiments/a61_interval_pairwise_lodo.py",
        "prefix_loader": "src/lifetwin/experiments/a59r2_trajectory_source_within_efficacy.py",
        "feature_base": "src/lifetwin/experiments/a59_trajectory_source_within_efficacy.py",
        "run_reservation": "src/lifetwin/experiments/run_reservation.py",
        "test_forward_correction": "tests/test_a61r1_interval_pairwise_lodo.py",
        "test_parent_contract": "tests/test_a61_interval_pairwise_lodo.py",
        "environment_lock": "uv.lock",
    }
    bindings: dict[str, dict[str, str]] = {}
    for role, relative in paths.items():
        path = ROOT / relative
        if not path.is_file():
            raise SystemExit(f"missing A61R1 implementation binding: {relative}")
        bindings[role] = {"path": relative, "sha256": sha256(path)}

    exact: dict[str, dict[str, str]] = {}
    for source, item in parent["exact_input_bindings"].items():
        exact[source] = {}
        for path_key, hash_key in (
            ("prefix_path", "prefix_sha256"),
            ("endpoint_path", "endpoint_sha256"),
        ):
            relative = str(item[path_key]).replace("\\", "/")
            path = ROOT / relative
            if not path.is_file() or sha256(path) != item[hash_key]:
                raise SystemExit(f"A61R1 exact input drift: {source}/{path_key}")
            exact[source][path_key] = relative
            exact[source][hash_key] = item[hash_key]

    runtime = {
        "python": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "python_executable_name": Path(sys.executable).name,
        "numpy": numpy.__version__,
        "scikit_learn": sklearn.__version__,
    }
    bundle = hashlib.sha256(
        canonical({"bindings": bindings, "exact_inputs": exact, "runtime": runtime})
    ).hexdigest()
    lock = {
        "schema_version": 1,
        "lock_type": "A61R1_INTERVAL_PAIRWISE_LODO_IMPLEMENTATION_LOCK",
        "protocol_id": protocol["protocol_id"],
        "protocol_sha256": sha256(protocol_path),
        "parent_protocol_id": parent["protocol_id"],
        "parent_protocol_sha256": sha256(parent_path),
        "implementation_bundle_sha256": bundle,
        "bindings": bindings,
        "exact_input_bindings": exact,
        "runtime": runtime,
        "written_at_local": datetime.now().astimezone().isoformat(),
        "execution_boundary": {
            "development_only": True,
            "source_family_lodo": True,
            "current_pointer_unchanged": True,
            "scientific_evidence_increment": 0,
            "tongji_prefix_accessed": False,
            "tongji_truth_accessed": False,
        },
        "a61_failure_preserved": True,
        "post_result_forward_diagnostic": True,
    }
    output = ROOT / LOCK_REL
    if output.exists():
        raise SystemExit(f"refusing to overwrite A61R1 lock: {output}")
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
