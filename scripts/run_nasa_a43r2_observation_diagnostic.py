from __future__ import annotations

import argparse
from pathlib import Path

from lifetwin.experiments.nasa_a43r2_observation_diagnostic import run_a43r2


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, default=Path("."))
    parser.add_argument("--output-root", type=Path, default=Path("research/early_cycle_shift/q1_v2_outputs"))
    args = parser.parse_args()
    final = run_a43r2(workspace_root=args.workspace_root.resolve(), output_root=args.output_root)
    print(final.as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
