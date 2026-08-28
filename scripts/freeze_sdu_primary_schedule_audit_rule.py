from __future__ import annotations

import argparse
from pathlib import Path

from lifetwin.experiments.q1_sdu_primary_schedule_audit_rule import (
    write_sdu_primary_schedule_audit_receipt,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    args = parser.parse_args()
    result = write_sdu_primary_schedule_audit_receipt(args.workspace_root)
    print(result["rule_bundle_sha256"])
    print(result["decision"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
