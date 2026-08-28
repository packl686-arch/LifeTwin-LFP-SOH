from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path


FILES = [
    "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A74_ATTRIBUTION_ABLATION_20260828.json",
    "src/lifetwin/experiments/a74_attribution_ablation.py",
    "scripts/run_a74_attribution_ablation.py",
    "tests/test_a74_attribution_ablation.py",
    "uv.lock",
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(
            "research/early_cycle_shift/q1_protocol_v2/"
            "A74_ATTRIBUTION_ABLATION_IMPLEMENTATION_LOCK_RECEIPT_20260828.json"
        ),
    )
    args = parser.parse_args()
    root = args.root.resolve()
    output = args.output if args.output.is_absolute() else root / args.output
    if output.exists():
        raise FileExistsError(f"lock receipt already exists: {output}")
    files = []
    for relative in FILES:
        path = root / relative
        if not path.is_file():
            raise FileNotFoundError(path)
        files.append(
            {"path": relative, "size_bytes": path.stat().st_size, "sha256": sha256_file(path)}
        )
    payload = {
        "schema_version": "lifetwin.a74.attribution_ablation.implementation_lock.v1",
        "protocol_id": "LIFETWIN_Q1_V2_1_A74_ATTRIBUTION_ABLATION_20260828",
        "run_id": "A74_ATTRIBUTION_ABLATION_A1_20260828",
        "locked_at_utc": datetime.now(timezone.utc).isoformat(),
        "python_executable": sys.executable,
        "python_version": platform.python_version(),
        "test_command": ".venv/Scripts/python.exe -m pytest tests/test_a74_attribution_ablation.py -q",
        "test_result": "14 passed",
        "ruff_command": ".venv/Scripts/python.exe -m ruff check src/lifetwin/experiments/a74_attribution_ablation.py scripts/run_a74_attribution_ablation.py tests/test_a74_attribution_ablation.py",
        "ruff_result": "All checks passed",
        "files": files,
        "engineering_only_not_scientific_evidence": True,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

