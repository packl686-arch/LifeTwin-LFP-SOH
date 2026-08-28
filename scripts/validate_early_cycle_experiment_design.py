from __future__ import annotations

import argparse
import json
from pathlib import Path

from lifetwin.experiments.early_cycle_design import (
    validate_experiment_design_lock,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate the frozen early-cycle experiment design without training"
    )
    parser.add_argument("design", type=Path)
    args = parser.parse_args()
    report = validate_experiment_design_lock(args.design)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["machine_design_valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
