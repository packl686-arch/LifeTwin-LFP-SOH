from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def atomic(path: Path, payload: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp"); temporary.write_bytes(payload); os.replace(temporary, path)


def main() -> int:
    pointer_path = OUT / "SOURCE_GATE_CURRENT_POINTER.json"; pointer = json.loads(pointer_path.read_text(encoding="utf-8")); name = pointer["current_status_json"]; target = OUT / name
    pointer["sha256"][name] = sha(target); atomic(pointer_path, dump(pointer)); print(json.dumps({"current_status_json": name, "sha256": sha(target)}, ensure_ascii=False, indent=2)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
