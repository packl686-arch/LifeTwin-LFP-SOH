"""CLI candidate for a future effective Michigan A35R1 recertification.

The command cannot start without the exact future effective manifest and a
post-effective source-specific implementation lock.  No synthetic/test bypass
is exposed by this CLI.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from lifetwin.experiments.michigan_p100_recertification_a35r1_candidate_run import (
    execute_michigan_a35r1,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--stdout-path", type=Path, required=True)
    parser.add_argument("--stderr-path", type=Path, required=True)
    args = parser.parse_args()
    terminal = execute_michigan_a35r1(
        args.workspace_root,
        args.output_root,
        stdout_path=args.stdout_path,
        stderr_path=args.stderr_path,
        argv=sys.argv,
    )
    print(terminal)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
