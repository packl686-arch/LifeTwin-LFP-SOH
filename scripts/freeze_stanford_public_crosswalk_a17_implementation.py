from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from lifetwin.experiments.q1_protocol_v2_a17 import validate_protocol_a17


RUN_ID = "STANFORD_PUBLIC_IDENTITY_CROSSWALK_V2_1_A17_A1"
LOCK_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "STANFORD_PUBLIC_IDENTITY_CROSSWALK_IMPLEMENTATION_LOCK_A17_20260824.json"
)
IMPLEMENTATION_FILES = (
    "src/lifetwin/data/stanford_public_crosswalk_a17.py",
    "scripts/audit_stanford_public_crosswalk_a17.py",
    "tests/test_stanford_public_crosswalk_a17.py",
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    path = root / LOCK_PATH
    if path.exists():
        raise FileExistsError("A17 implementation lock already exists")
    protocol = validate_protocol_a17(root)
    payload = {
        "run_id": RUN_ID,
        "freeze_time": "2026-08-24T08:38:00+08:00",
        "timing_class": "post_A17_protocol_receipt_pre_first_pinned_HTTP_GET",
        "protocol_effective_sha256": protocol["effective_protocol_chain_sha256"],
        "implementation_sha256": {
            relative: _sha256(root / relative) for relative in IMPLEMENTATION_FILES
        },
        "HTTP_sources_exactly_two": True,
        "additional_blob_fetch_authorized": False,
        "local_member_payload_access_authorized": False,
        "individual_name_or_token_export_authorized": False,
        "numeric_or_outcome_access_authorized": False,
        "source_count_increment": 0,
        "training_authorized": False,
    }
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(_sha256(path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
