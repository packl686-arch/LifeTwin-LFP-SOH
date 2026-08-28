from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

from lifetwin.experiments.q1_protocol_v2_a24 import validate_protocol_a24


ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / (
    "research/early_cycle_shift/q1_protocol_v2/"
    "STANFORD_HIERARCHICAL_CALLSITE_IMPLEMENTATION_LOCK_A24_20260824.json"
)
A23_COMPLETE = ROOT / (
    "research/early_cycle_shift/q1_v2_outputs/"
    "stanford_hierarchical_schema_v2_1_a23_a1/COMPLETE.json"
)
A24_OUTPUT = ROOT / (
    "research/early_cycle_shift/q1_v2_outputs/"
    "stanford_hierarchical_callsite_v2_1_a24_a1"
)
FILES = (
    "src/lifetwin/data/stanford_hierarchical_schema_a23.py",
    "src/lifetwin/data/stanford_hierarchical_callsite_a24.py",
    "src/lifetwin/experiments/q1_protocol_v2_a23.py",
    "src/lifetwin/experiments/q1_protocol_v2_a24.py",
    "scripts/audit_stanford_hierarchical_callsite_a24.py",
    "scripts/freeze_stanford_a24_implementation.py",
    "scripts/validate_stanford_a24_engineering.py",
    "tests/test_q1_protocol_v2_a23.py",
    "tests/test_q1_protocol_v2_a24.py",
    "tests/test_stanford_hierarchical_schema_a23.py",
    "tests/test_stanford_hierarchical_callsite_a24.py",
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    if LOCK.exists():
        raise FileExistsError("A24 implementation lock already exists")
    if A23_COMPLETE.exists():
        raise RuntimeError("A24 implementation must be locked before A23 final aggregate")
    if A24_OUTPUT.exists():
        raise RuntimeError("A24 output exists before implementation freeze")
    protocol = validate_protocol_a24(ROOT)
    payload = {
        "run_id": "STANFORD_HIERARCHICAL_SCHEMA_AND_CALLSITE_AUDIT_V2_1_A24_A1",
        "freeze_time": datetime.now().astimezone().isoformat(timespec="seconds"),
        "timing_class": "post_A24_receipt_pre_A23_final_aggregate_and_pre_A24_callsite_scan",
        "protocol_effective_sha256": protocol["effective_protocol_chain_sha256"],
        "implementation_sha256": {
            relative: _sha256(ROOT / relative) for relative in FILES
        },
        "targeted_test_suite": [
            "tests/test_q1_protocol_v2_a23.py",
            "tests/test_q1_protocol_v2_a24.py",
            "tests/test_stanford_hierarchical_schema_a23.py",
            "tests/test_stanford_hierarchical_callsite_a24.py",
        ],
        "callsite_provenance_required": True,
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
