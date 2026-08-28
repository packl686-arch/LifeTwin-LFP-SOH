from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

from lifetwin.experiments.q1_source_gate_status_a8_r1 import (
    POINTER,
    STATUS_JSON,
    STATUS_MD,
    build_a8_r1_source_gate_status,
    render_a8_r1_source_gate_markdown,
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    output = root / "research" / "early_cycle_shift" / "q1_v2_outputs"
    status_path = output / STATUS_JSON
    markdown_path = output / STATUS_MD
    if status_path.exists() or markdown_path.exists():
        raise FileExistsError("refusing to overwrite versioned A8 R1 source gate")
    status = build_a8_r1_source_gate_status(root)
    status_path.write_text(
        json.dumps(status, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    markdown_path.write_text(render_a8_r1_source_gate_markdown(status), encoding="utf-8")
    pointer = {
        "schema_version": "lifetwin.source_gate_current_pointer.v1",
        "current_status_json": STATUS_JSON,
        "current_status_markdown": STATUS_MD,
        "sha256": {STATUS_JSON: _sha256(status_path), STATUS_MD: _sha256(markdown_path)},
        "supersedes": [
            "CURRENT_SOURCE_GATE_STATUS_V2_1_A8_20260824.json",
            "CURRENT_SOURCE_GATE_STATUS_V2_1_A8_20260824.md",
            "CURRENT_SOURCE_GATE_STATUS_V2_1_A7_20260824.json",
            "CURRENT_SOURCE_GATE_STATUS_V2_1_A7_20260824.md",
            "CURRENT_SOURCE_GATE_STATUS_V2_1_A6_R1_20260824.json",
            "CURRENT_SOURCE_GATE_STATUS_V2_1_A6_R1_20260824.md",
            "CURRENT_SOURCE_GATE_STATUS_V2_1_A6_20260824.json",
            "CURRENT_SOURCE_GATE_STATUS_V2_1_A6_20260824.md",
            "CURRENT_SOURCE_GATE_STATUS_V2_1_A5_20260824.json",
            "CURRENT_SOURCE_GATE_STATUS_V2_1_A5_20260824.md",
            "CURRENT_SOURCE_GATE_STATUS_V2_0_20260823.json",
            "CURRENT_SOURCE_GATE_STATUS_V2_0_20260823.md",
        ],
        "legacy_files_preserved": True,
    }
    temporary = output / f"{POINTER}.tmp-{os.getpid()}"
    temporary.write_text(
        json.dumps(pointer, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    temporary.replace(output / POINTER)
    print(json.dumps(status["counts"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
