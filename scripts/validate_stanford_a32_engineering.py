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
    "STANFORD_POSITIONAL_PREFIX_SUFFIX_FIREWALL_IMPLEMENTATION_LOCK_"
    "A32_20260824.json"
)
RECEIPT = ROOT / (
    "research/early_cycle_shift/q1_protocol_v2/"
    "STANFORD_A32_ENGINEERING_VALIDATION_RECEIPT_20260824.json"
)
TESTS = (
    "tests/test_q1_protocol_v2_a32.py",
    "tests/test_interval_endpoint_left_truncation_a30.py",
    "tests/test_stanford_numeric_interval_a30.py",
    "tests/test_stanford_prefix_suffix_firewall_a31.py",
    "tests/test_stanford_prefix_suffix_firewall_a32.py",
    "tests/test_audit_stanford_prefix_suffix_firewall_a31.py",
    "tests/test_audit_stanford_positional_prefix_suffix_firewall_a32.py",
)
RUFF_FILES = (
    "src/lifetwin/experiments/q1_protocol_v2_a31.py",
    "src/lifetwin/experiments/q1_protocol_v2_a32.py",
    "src/lifetwin/data/interval_endpoint_left_truncation_a30.py",
    "src/lifetwin/data/stanford_numeric_interval_a30.py",
    "src/lifetwin/data/stanford_prefix_suffix_firewall_a31.py",
    "src/lifetwin/data/stanford_prefix_suffix_firewall_a32.py",
    "scripts/audit_stanford_prefix_suffix_firewall_a31.py",
    "scripts/audit_stanford_positional_prefix_suffix_firewall_a32.py",
    "scripts/freeze_stanford_a32_implementation.py",
    "scripts/validate_stanford_a32_engineering.py",
    *TESTS,
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _run(command: list[str]) -> dict[str, object]:
    result = subprocess.run(
        command, cwd=ROOT, check=False, capture_output=True, text=True
    )
    return {
        "argv": command,
        "exit_code": result.returncode,
        "stdout": result.stdout,
        "stderr": result.stderr,
    }


def main() -> int:
    if RECEIPT.exists():
        raise FileExistsError("A32 engineering validation receipt already exists")
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    for relative, expected in lock["implementation_sha256"].items():
        if _sha256(ROOT / relative) != expected:
            raise RuntimeError(f"locked A32 file drifted: {relative}")
    pytest_command = [
        sys.executable,
        "-m",
        "pytest",
        *TESTS,
        "--basetemp",
        "D:/LFPData/_lifetwin_pytest/a32_engineering_receipt",
        "-q",
    ]
    ruff_command = [sys.executable, "-m", "ruff", "check", *RUFF_FILES]
    pytest_result = _run(pytest_command)
    ruff_result = _run(ruff_command)
    payload = {
        "receipt_id": "STANFORD_A32_ENGINEERING_VALIDATION_20260824",
        "validation_time": datetime.now().astimezone().isoformat(
            timespec="seconds"
        ),
        "implementation_lock_sha256": _sha256(LOCK),
        "protocol_effective_sha256": lock["protocol_effective_sha256"],
        "environment": {
            "python_executable": sys.executable,
            "python_version": sys.version,
            "platform": platform.platform(),
            "pytest_version": importlib.metadata.version("pytest"),
            "ruff_version": importlib.metadata.version("ruff"),
        },
        "locked_file_sha256": lock["implementation_sha256"],
        "pytest": pytest_result,
        "ruff": ruff_result,
        "engineering_validation_passed": (
            pytest_result["exit_code"] == 0 and ruff_result["exit_code"] == 0
        ),
        "suffix_structural_invariance_is_engineering_not_scientific_evidence": True,
        "real_archive_member_or_numeric_access_performed_by_validation": False,
        "training_or_holdout_access_performed": False,
    }
    with RECEIPT.open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps(payload, sort_keys=True))
    return 0 if payload["engineering_validation_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
