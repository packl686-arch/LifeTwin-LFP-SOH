from __future__ import annotations

import argparse
from pathlib import Path

from lifetwin.experiments.matr_p100_recertification_a35r1_nominal_a2_candidate_run import execute


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--stdout-path", type=Path, required=True)
    parser.add_argument("--stderr-path", type=Path, required=True)
    args = parser.parse_args()
    print(execute(args.workspace_root, stdout_path=args.stdout_path, stderr_path=args.stderr_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

