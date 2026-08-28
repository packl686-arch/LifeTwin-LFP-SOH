from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path

from lifetwin.experiments.q1_protocol_v2_a20 import validate_protocol_a20


RUN_ID = "STANFORD_EXTERNAL_HTML_LINEAGE_V2_1_A20_A1"
LOCK_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "STANFORD_EXTERNAL_HTML_LINEAGE_IMPLEMENTATION_LOCK_A20_20260824.json"
)
FILES = (
    "src/lifetwin/data/stanford_external_html_lineage_a20.py",
    "src/lifetwin/data/stanford_publication_lineage_a19.py",
    "scripts/audit_stanford_external_html_lineage_a20.py",
    "tests/test_stanford_external_html_lineage_a20.py",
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
    protocol = validate_protocol_a20(root)
    value = {
        "run_id": RUN_ID,
        "freeze_time": datetime.now().astimezone().isoformat(timespec="seconds"),
        "timing_class": "post_A20_receipt_pre_external_candidate_GET",
        "protocol_effective_sha256": protocol["effective_protocol_chain_sha256"],
        "implementation_sha256": {relative: _sha256(root / relative) for relative in FILES},
        "maximum_candidate_count": 3,
        "archive_PDF_or_nested_link_access_authorized": False,
        "local_payload_or_numeric_access_authorized": False,
        "source_count_increment": 0,
        "training_authorized": False,
    }
    target.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(_sha256(target))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
