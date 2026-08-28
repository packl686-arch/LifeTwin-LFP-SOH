from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path


OUT = Path("research/early_cycle_shift/q1_v2_outputs")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def jb(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, data: bytes) -> None:
    temp = path.with_name(path.name + ".tmp")
    temp.write_bytes(data)
    os.replace(temp, path)


def main() -> int:
    pointer_path = OUT / "CURRENT_RESEARCH_STATE_POINTER.json"
    pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
    json_name = "CURRENT_RESEARCH_STATE_V2_1_A35R1_ISU_A1_FAILED_A2_PENDING_20260826.json"
    md_name = json_name[:-5] + ".md"
    pointer["current_state_json"] = json_name
    pointer["current_state_markdown"] = md_name
    pointer["sha256"] = {json_name: sha(OUT / json_name), md_name: sha(OUT / md_name)}
    pointer["scientific_evidence_increased_by_pointer_update"] = False
    atomic(pointer_path, jb(pointer))
    print(json.dumps({"current_state_json": json_name, "sha256": pointer["sha256"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

