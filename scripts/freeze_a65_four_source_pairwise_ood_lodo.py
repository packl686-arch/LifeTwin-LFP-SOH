"""Freeze the A65 four-source pairwise LODO/OOD implementation."""

from __future__ import annotations

from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import sys

import numpy
import scipy
import sklearn


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A65_FOUR_SOURCE_PAIRWISE_OOD_LODO_20260828.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A65_FOUR_SOURCE_PAIRWISE_OOD_LODO_IMPLEMENTATION_LOCK_20260828.json"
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
    if protocol.get("status") != "post_a64_result_informed_four_source_development_lock_preexecution":
        raise SystemExit("A65 protocol is not in its frozen preexecution state")
    if protocol.get("scientific_scope", {}).get("execution_authorized") is not True:
        raise SystemExit("A65 development execution is not authorized")
    if protocol.get("scientific_scope", {}).get("rwth_truth_access_authorized") is not False:
        raise SystemExit("A65 RWTH firewall drift")

    paths = {
        "protocol": PROTOCOL_REL.as_posix(),
        "freeze_script": "scripts/freeze_a65_four_source_pairwise_ood_lodo.py",
        "runner_script": "scripts/run_a65_four_source_pairwise_ood_lodo.py",
        "module": "src/lifetwin/experiments/a65_four_source_pairwise_ood_lodo.py",
        "pair_contract": "src/lifetwin/experiments/a61_interval_pairwise_lodo.py",
        "bounded_probability": "src/lifetwin/experiments/a61r1_interval_pairwise_lodo.py",
        "p100_loader": "src/lifetwin/experiments/a59r2_trajectory_source_within_efficacy.py",
        "p100_feature_base": "src/lifetwin/experiments/a59_trajectory_source_within_efficacy.py",
        "farasis_loader": "src/lifetwin/data/farasis_rpt_prefix_a58.py",
        "farasis_grouped_reducer": "src/lifetwin/data/farasis_grouped_rpt_a56r6.py",
        "farasis_endpoint": "src/lifetwin/data/farasis_rpt_observation_a56.py",
        "run_reservation": "src/lifetwin/experiments/run_reservation.py",
        "tests": "tests/test_a65_four_source_pairwise_ood_lodo.py",
        "environment_lock": "uv.lock",
        "parent_failure_index": "research/early_cycle_shift/reproducibility/A64_TONGJI_PAIRWISE_SCORE_RESULT_INDEX_20260827.json",
    }
    bindings = {}
    for role, relative in paths.items():
        path = ROOT / relative
        if not path.is_file():
            raise SystemExit(f"missing A65 binding: {relative}")
        bindings[role] = {
            "path": relative,
            "size_bytes": path.stat().st_size,
            "sha256": sha256(path),
        }

    exact = protocol.get("exact_input_bindings")
    if not isinstance(exact, dict) or len(exact) != 4:
        raise SystemExit("A65 exact input bindings are malformed")
    verified_inputs = {}
    for source, item in exact.items():
        if source == "FARASIS_COMMERCIAL_NMC":
            path = Path(item["archive_path"])
            if (
                not path.is_file()
                or path.stat().st_size != item["archive_size_bytes"]
                or sha256(path) != item["archive_sha256"]
            ):
                raise SystemExit("A65 Farasis archive drift")
            verified_inputs[source] = dict(item)
            continue
        verified_inputs[source] = dict(item)
        for path_key, hash_key in (
            ("prefix_path", "prefix_sha256"),
            ("endpoint_path", "endpoint_sha256"),
        ):
            path = ROOT / item[path_key]
            if not path.is_file() or sha256(path) != item[hash_key]:
                raise SystemExit(f"A65 exact input drift: {source}/{path_key}")

    runtime = {
        "python": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "python_executable_name": Path(sys.executable).name,
        "numpy": numpy.__version__,
        "scipy": scipy.__version__,
        "scikit_learn": sklearn.__version__,
    }
    bundle = hashlib.sha256(
        canonical({"bindings": bindings, "exact_inputs": verified_inputs, "runtime": runtime})
    ).hexdigest()
    lock = {
        "schema_version": 1,
        "lock_type": "A65_FOUR_SOURCE_PAIRWISE_OOD_LODO_IMPLEMENTATION_LOCK",
        "protocol_id": protocol["protocol_id"],
        "protocol_sha256": sha256(protocol_path),
        "implementation_bundle_sha256": bundle,
        "bindings": bindings,
        "exact_input_bindings": verified_inputs,
        "runtime": runtime,
        "written_at_local": datetime.now().astimezone().isoformat(),
        "execution_boundary": {
            "post_A64_result_informed_development": True,
            "four_source_family_lodo": True,
            "current_pointer_unchanged": True,
            "scientific_evidence_increment": 0,
            "tongji_any_access": False,
            "rwth_any_access": False,
        },
    }
    output = ROOT / LOCK_REL
    if output.exists():
        raise SystemExit(f"refusing to overwrite A65 lock: {output}")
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
