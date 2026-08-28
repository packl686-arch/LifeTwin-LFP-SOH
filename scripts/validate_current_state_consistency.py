from __future__ import annotations

import argparse
import json
from pathlib import Path

from lifetwin.experiments.current_state_consistency import validate_current_state


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, default=Path("."))
    args = parser.parse_args()
    print(json.dumps(validate_current_state(args.workspace_root), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
