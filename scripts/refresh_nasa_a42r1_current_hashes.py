from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, payload: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(payload)
    os.replace(temporary, path)


def main() -> int:
    source_pointer_path = OUT / "SOURCE_GATE_CURRENT_POINTER.json"
    source_pointer = json.loads(source_pointer_path.read_text(encoding="utf-8"))
    source_json = OUT / source_pointer["current_status_json"]
    source_md = OUT / source_pointer["current_status_markdown"]
    source_pointer["sha256"] = {source_json.name: sha(source_json), source_md.name: sha(source_md)}
    atomic(source_pointer_path, dump(source_pointer))
    print(json.dumps({"source_json": source_json.name, "source_sha256": sha(source_json), "source_pointer_sha256": sha(source_pointer_path)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
