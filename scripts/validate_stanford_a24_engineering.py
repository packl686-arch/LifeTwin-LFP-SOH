from __future__ import annotations

import hashlib
import importlib.metadata
import json
import platform
import subprocess
import sys
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / (
    "research/early_cycle_shift/q1_protocol_v2/"
    "STANFORD_HIERARCHICAL_CALLSITE_IMPLEMENTATION_LOCK_A24_20260824.json"
)
RECEIPT = ROOT / (
    "research/early_cycle_shift/q1_protocol_v2/"
    "STANFORD_A24_ENGINEERING_VALIDATION_RECEIPT_20260824.json"
)
TESTS = (
    "tests/test_q1_protocol_v2_a23.py",
    "tests/test_q1_protocol_v2_a24.py",
    "tests/test_stanford_hierarchical_schema_a23.py",
    "tests/test_stanford_hierarchical_callsite_a24.py",
)
RUFF_FILES = (
    "src/lifetwin/experiments/q1_protocol_v2_a23.py",
    "src/lifetwin/experiments/q1_protocol_v2_a24.py",
    "src/lifetwin/data/stanford_hierarchical_schema_a23.py",
    "src/lifetwin/data/stanford_hierarchical_callsite_a24.py",
    "scripts/audit_stanford_hierarchical_callsite_a24.py",
    "scripts/freeze_stanford_a24_implementation.py",
    "scripts/validate_stanford_a24_engineering.py",
    *TESTS,
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _run(command: list[str]) -> dict[str, object]:
    result = subprocess.run(
        command,
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    return {
        "argv": command,
        "exit_code": result.returncode,
        "stdout": result.stdout,
        "stderr": result.stderr,
    }


def main() -> int:
    if RECEIPT.exists():
        raise FileExistsError("A24 engineering validation receipt already exists")
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    for relative, expected in lock["implementation_sha256"].items():
        if _sha256(ROOT / relative) != expected:
            raise RuntimeError(f"locked A24 file drifted: {relative}")
    pytest_command = [
        sys.executable,
        "-m",
        "pytest",
        *TESTS,
        "--basetemp",
        "D:/LFPData/_lifetwin_pytest/a24_engineering_receipt",
        "-q",
    ]
    ruff_command = [sys.executable, "-m", "ruff", "check", *RUFF_FILES]
    pytest_result = _run(pytest_command)
    ruff_result = _run(ruff_command)
    payload = {
        "receipt_id": "STANFORD_A24_ENGINEERING_VALIDATION_20260824",
        "validation_time": datetime.now().astimezone().isoformat(timespec="seconds"),
        "implementation_lock_sha256": _sha256(LOCK),
        "protocol_effective_sha256": lock["protocol_effective_sha256"],
        "environment": {
            "python_executable": sys.executable,
            "python_version": sys.version,
            "platform": platform.platform(),
            "numpy_version": importlib.metadata.version("numpy"),
            "pytest_version": importlib.metadata.version("pytest"),
            "ruff_version": importlib.metadata.version("ruff"),
        },
        "locked_file_sha256": lock["implementation_sha256"],
        "pytest": pytest_result,
        "ruff": ruff_result,
        "engineering_validation_passed": (
            pytest_result["exit_code"] == 0 and ruff_result["exit_code"] == 0
        ),
        "tests_passed_does_not_mean_schema_science_model_or_Q1_passed": True,
        "numeric_semantic_access_or_training_performed": False,
    }
    with RECEIPT.open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps(payload, sort_keys=True))
    return 0 if payload["engineering_validation_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
