from __future__ import annotations

import argparse
from pathlib import Path

from lifetwin.experiments.farasis_a37_structure_runner import execute_farasis_a37_structure_audit


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--stdout-path", type=Path, required=True)
    parser.add_argument("--stderr-path", type=Path, required=True)
    args = parser.parse_args()
    terminal = execute_farasis_a37_structure_audit(
        args.workspace_root,
        args.output_root,
        stdout_path=args.stdout_path,
        stderr_path=args.stderr_path,
        argv=None,
    )
    print(terminal)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
