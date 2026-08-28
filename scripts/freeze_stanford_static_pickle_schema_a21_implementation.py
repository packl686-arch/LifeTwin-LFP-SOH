from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path

from lifetwin.experiments.q1_protocol_v2_a21 import validate_protocol_a21


RUN_ID = "STANFORD_STATIC_PICKLE_SCHEMA_V2_1_A21_A1"
LOCK_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "STANFORD_STATIC_PICKLE_SCHEMA_IMPLEMENTATION_LOCK_A21_20260824.json"
)
FILES = (
    "src/lifetwin/data/stanford_static_pickle_schema_a21.py",
    "scripts/audit_stanford_static_pickle_schema_a21.py",
    "tests/test_stanford_static_pickle_schema_a21.py",
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    target = root / LOCK_PATH
    if target.exists():
        raise FileExistsError(target)
    protocol = validate_protocol_a21(root)
    value = {
        "run_id": RUN_ID,
        "freeze_time": datetime.now().astimezone().isoformat(timespec="seconds"),
        "timing_class": "post_A21_receipt_pre_first_Stanford_181_payload_opcode_stream_access",
        "protocol_effective_sha256": protocol["effective_protocol_chain_sha256"],
        "implementation_sha256": {relative: _sha256(root / relative) for relative in FILES},
        "expected_member_count": 181,
        "deserialization_or_reconstruction_authorized": False,
        "numeric_semantic_access_authorized": False,
        "source_count_increment": 0,
        "training_authorized": False,
    }
    target.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(_sha256(target))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
