"""Create the immutable A59R1 implementation lock before execution."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A59R1_TRAJECTORY_SOURCE_WITHIN_EFFICACY_20260827.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A59R1_TRAJECTORY_SOURCE_WITHIN_EFFICACY_IMPLEMENTATION_LOCK_20260827.json"
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_bytes(payload: dict[str, Any]) -> bytes:
    return (json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def main() -> int:
    protocol_path = ROOT / PROTOCOL_REL
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    if protocol.get("protocol_id") != "LIFETWIN_Q1_V2_1_A59R1_TRAJECTORY_SOURCE_WITHIN_EFFICACY_20260827":
        raise SystemExit("A59R1 protocol id mismatch")
    if protocol.get("scientific_scope", {}).get("execution_authorized") is not True:
        raise SystemExit("A59R1 must be development-only execution authorized")

    files: dict[str, str] = {
        "protocol": str(PROTOCOL_REL).replace("\\", "/"),
        "runner_module": "src/lifetwin/experiments/a59_trajectory_source_within_efficacy.py",
        "model_module": "src/lifetwin/models/survival_baselines_v2.py",
        "test": "tests/test_a59_trajectory_source_within_efficacy.py",
        "environment": "uv.lock",
    }
    bindings: dict[str, Any] = {}
    for role, relative in files.items():
        path = ROOT / relative
        if not path.is_file():
            raise SystemExit(f"missing lock input: {relative}")
        bindings[role] = {
            "path": relative,
            "sha256": sha256(path),
        }

    exact_inputs: dict[str, Any] = {}
    for source, item in protocol["exact_input_bindings"].items():
        exact_inputs[source] = {}
        for path_key, hash_key in (("prefix_path", "prefix_sha256"), ("endpoint_path", "endpoint_sha256")):
            relative = str(item[path_key]).replace("\\", "/")
            path = ROOT / relative
            if not path.is_file():
                raise SystemExit(f"missing exact input: {relative}")
            actual = sha256(path)
            if actual != item[hash_key]:
                raise SystemExit(f"exact input drift: {source}/{path_key}")
            exact_inputs[source][path_key] = relative
            exact_inputs[source][hash_key] = actual

    bundle_material = canonical_bytes({"bindings": bindings, "exact_inputs": exact_inputs})
    bundle_sha = hashlib.sha256(bundle_material).hexdigest()
    lock = {
        "schema_version": 1,
        "lock_type": "A59R1_IMPLEMENTATION_LOCK",
        "protocol_id": protocol["protocol_id"],
        "protocol_sha256": sha256(protocol_path),
        "implementation_bundle_sha256": bundle_sha,
        "bindings": bindings,
        "exact_input_bindings": exact_inputs,
        "execution_boundary": {
            "development_only": True,
            "source_within_family_only": True,
            "current_pointer_unchanged": True,
            "scientific_evidence_increment": 0,
            "tongji_accessed": False,
            "raw_archive_accessed": False,
            "endpoint_or_suffix_values_exported": False,
        },
        "creation_note": "Forward post-result diagnostic lock; no preregistration or confirmation claim.",
    }
    output = ROOT / LOCK_REL
    if output.exists():
        raise SystemExit(f"refusing to overwrite immutable lock: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    payload = canonical_bytes(lock)
    with output.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    print(json.dumps({"lock_path": str(LOCK_REL), "lock_sha256": hashlib.sha256(payload).hexdigest(), "implementation_bundle_sha256": bundle_sha}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
