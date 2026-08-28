from __future__ import annotations

import argparse
from pathlib import Path

from lifetwin.experiments.q1_sdu_fullfile_structure_a6_rule import (
    write_sdu_fullfile_structure_rule,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    args = parser.parse_args()
    receipt = write_sdu_fullfile_structure_rule(args.workspace_root)
    print(receipt["rule_bundle_sha256"])
    print(receipt["decision"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

