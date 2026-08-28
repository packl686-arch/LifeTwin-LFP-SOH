"""Freeze the A59R2 implementation and exact released input bytes."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A59R2_TRAJECTORY_SOURCE_WITHIN_EFFICACY_20260827.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A59R2_TRAJECTORY_SOURCE_WITHIN_EFFICACY_IMPLEMENTATION_LOCK_20260827.json"
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def main() -> int:
    protocol_path = ROOT / PROTOCOL_REL
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    if protocol.get("protocol_id") != "LIFETWIN_Q1_V2_1_A59R2_TRAJECTORY_SOURCE_WITHIN_EFFICACY_20260827":
        raise SystemExit("A59R2 protocol identity drift")
    paths = {
        "protocol": str(PROTOCOL_REL).replace("\\", "/"),
        "runner": "scripts/run_a59r2_trajectory_source_within_efficacy.py",
        "runner_module": "src/lifetwin/experiments/a59r2_trajectory_source_within_efficacy.py",
        "base_model_module": "src/lifetwin/experiments/a59_trajectory_source_within_efficacy.py",
        "model_module": "src/lifetwin/models/survival_baselines_v2.py",
        "test": "tests/test_a59r2_trajectory_source_within_efficacy.py",
        "environment": "uv.lock",
    }
    bindings = {}
    for role, relative in paths.items():
        path = ROOT / relative
        if not path.is_file():
            raise SystemExit(f"missing binding: {relative}")
        bindings[role] = {"path": relative, "sha256": sha256(path)}
    exact = {}
    for source, item in protocol["exact_input_bindings"].items():
        exact[source] = {}
        for path_key, hash_key in (("prefix_path", "prefix_sha256"), ("endpoint_path", "endpoint_sha256")):
            relative = str(item[path_key]).replace("\\", "/")
            path = ROOT / relative
            if not path.is_file() or sha256(path) != item[hash_key]:
                raise SystemExit(f"input drift: {source}/{path_key}")
            exact[source][path_key] = relative
            exact[source][hash_key] = item[hash_key]
    bundle = hashlib.sha256(canonical({"bindings": bindings, "exact_inputs": exact})).hexdigest()
    lock = {
        "schema_version": 1,
        "lock_type": "A59R2_IMPLEMENTATION_LOCK",
        "protocol_id": protocol["protocol_id"],
        "protocol_sha256": sha256(protocol_path),
        "implementation_bundle_sha256": bundle,
        "bindings": bindings,
        "exact_input_bindings": exact,
        "execution_boundary": {
            "development_only": True,
            "source_within_family_only": True,
            "current_pointer_unchanged": True,
            "scientific_evidence_increment": 0,
            "tongji_accessed": False,
            "raw_archive_accessed": False,
            "endpoint_or_suffix_values_exported": False,
        },
        "supersedes": "A59R1_TRAJECTORY_SOURCE_WITHIN_EFFICACY_A1_20260827",
        "post_result_forward_correction": True,
    }
    output = ROOT / LOCK_REL
    if output.exists():
        raise SystemExit(f"refusing to overwrite lock: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    payload = canonical(lock)
    with output.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    print(json.dumps({"lock_path": str(LOCK_REL), "lock_sha256": hashlib.sha256(payload).hexdigest(), "implementation_bundle_sha256": bundle}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
