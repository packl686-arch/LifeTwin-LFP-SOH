from __future__ import annotations

import json
from pathlib import Path

from lifetwin.experiments.q1_protocol_v2_a33 import write_protocol_a33_receipts


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    result = write_protocol_a33_receipts(ROOT)
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
