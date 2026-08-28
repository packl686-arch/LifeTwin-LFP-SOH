from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

from lifetwin.experiments.q1_protocol_v2_a26 import validate_protocol_a26


ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / (
    "research/early_cycle_shift/q1_protocol_v2/"
    "STANFORD_EDGE_PATH_ALIAS_IMPLEMENTATION_LOCK_A26_20260824.json"
)
A26_OUTPUT = ROOT / (
    "research/early_cycle_shift/q1_v2_outputs/"
    "stanford_edge_path_alias_v2_1_a26_a1"
)
FILES = (
    "src/lifetwin/data/stanford_hierarchical_schema_a23.py",
    "src/lifetwin/data/stanford_hierarchical_callsite_a24.py",
    "src/lifetwin/data/stanford_protocol_role_callsite_a25.py",
    "src/lifetwin/data/stanford_edge_path_alias_a26.py",
    "src/lifetwin/experiments/q1_protocol_v2_a25.py",
    "src/lifetwin/experiments/q1_protocol_v2_a26.py",
    "scripts/audit_stanford_edge_path_alias_a26.py",
    "scripts/freeze_stanford_a26_implementation.py",
    "scripts/validate_stanford_a26_engineering.py",
    "tests/test_q1_protocol_v2_a26.py",
    "tests/test_stanford_hierarchical_callsite_a24.py",
    "tests/test_stanford_protocol_role_callsite_a25.py",
    "tests/test_stanford_edge_path_alias_a26.py",
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    if LOCK.exists():
        raise FileExistsError("A26 implementation lock already exists")
    if A26_OUTPUT.exists():
        raise RuntimeError("A26 output exists before implementation freeze")
    protocol = validate_protocol_a26(ROOT)
    payload = {
        "run_id": "STANFORD_EDGE_PATH_ALIAS_AND_CALLSITE_AUDIT_V2_1_A26_A1",
        "freeze_time": datetime.now().astimezone().isoformat(timespec="seconds"),
        "timing_class": "post_A26_receipt_pre_A26_real_archive_execution",
        "protocol_effective_sha256": protocol["effective_protocol_chain_sha256"],
        "implementation_sha256": {
            relative: _sha256(ROOT / relative) for relative in FILES
        },
        "targeted_test_suite": [
            "tests/test_q1_protocol_v2_a26.py",
            "tests/test_stanford_hierarchical_callsite_a24.py",
            "tests/test_stanford_protocol_role_callsite_a25.py",
            "tests/test_stanford_edge_path_alias_a26.py",
        ],
        "edge_path_role_required": True,
        "cross_role_alias_fail_closed": True,
        "a24_module_global_mutation_forbidden": True,
        "A25_must_close_before_A26_execution": True,
        "tests_passed_does_not_mean_schema_or_science_pass": True,
        "deserialization_or_numeric_semantic_access_authorized": False,
        "source_count_increment": 0,
        "training_authorized": False,
    }
    with LOCK.open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps(payload, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
