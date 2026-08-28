"""Forward-repair stale compact timeline fields after the A38 completion."""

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
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(payload)
    os.replace(tmp, path)


def main() -> int:
    run = "FARASIS_A38_RAW_SEMANTICS_PILOT_V2_1_A1"
    protocol_path = ROOT / "q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json"
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    protocol["latest_completed_execution"] = run
    protocol["latest_terminal_attempt"] = run
    atomic(protocol_path, dump(protocol))

    state_pointer_path = OUT / "CURRENT_RESEARCH_STATE_POINTER.json"
    state_pointer = json.loads(state_pointer_path.read_text(encoding="utf-8"))
    # These legacy aliases were left by the pre-A35 transition and pointed at
    # the old ISU failure.  The compact pointer has one authoritative state.
    state_pointer.pop("current_status_json", None)
    state_pointer.pop("current_status_markdown", None)
    atomic(state_pointer_path, dump(state_pointer))
    execution_pointer = json.loads(
        (OUT / "EXECUTION_STATUS_CURRENT_POINTER.json").read_text(encoding="utf-8")
    )
    execution_path = OUT / execution_pointer["current_status_json"]
    execution = json.loads(execution_path.read_text(encoding="utf-8"))
    execution["latest_completed_execution"] = run
    execution["latest_terminal_attempt"] = run
    atomic(execution_path, dump(execution))
    execution_pointer["sha256"][execution_path.name] = sha(execution_path)
    atomic(OUT / "EXECUTION_STATUS_CURRENT_POINTER.json", dump(execution_pointer))
    print(json.dumps({"latest_completed_execution": run, "latest_terminal_attempt": run, "state_pointer_legacy_aliases_removed": True}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
