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
    "STANFORD_INTERRUPTION_RECOVERY_IMPLEMENTATION_LOCK_A34_20260824.json"
)
RECEIPT = ROOT / (
    "research/early_cycle_shift/q1_protocol_v2/"
    "STANFORD_A34_ENGINEERING_VALIDATION_RECEIPT_20260824.json"
)
TESTS = (
    "tests/test_q1_protocol_v2_a32.py",
    "tests/test_q1_protocol_v2_a33.py",
    "tests/test_q1_protocol_v2_a34.py",
    "tests/test_interval_endpoint_left_truncation_a30.py",
    "tests/test_stanford_numeric_interval_a30.py",
    "tests/test_stanford_prefix_suffix_firewall_a31.py",
    "tests/test_stanford_prefix_suffix_firewall_a32.py",
    "tests/test_audit_stanford_prefix_suffix_firewall_a31.py",
    "tests/test_audit_stanford_positional_prefix_suffix_firewall_a32.py",
    "tests/test_audit_stanford_positional_prefix_suffix_firewall_a33.py",
    "tests/test_audit_stanford_positional_prefix_suffix_firewall_a34.py",
)
RUFF_FILES = (
    "src/lifetwin/experiments/q1_protocol_v2_a34.py",
    "scripts/freeze_protocol_a34.py",
    "scripts/audit_stanford_positional_prefix_suffix_firewall_a34.py",
    "scripts/freeze_stanford_a34_implementation.py",
    "scripts/validate_stanford_a34_engineering.py",
    "tests/test_q1_protocol_v2_a34.py",
    "tests/test_audit_stanford_positional_prefix_suffix_firewall_a34.py",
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
        raise FileExistsError("A34 engineering validation receipt already exists")
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    for relative, expected in lock["implementation_sha256"].items():
        if _sha256(ROOT / relative) != expected:
            raise RuntimeError(f"locked A34 file drifted: {relative}")
    pytest_result = _run(
        [
            sys.executable,
            "-m",
            "pytest",
            *TESTS,
            "--basetemp",
            "D:/LFPData/_lifetwin_pytest/a34_engineering_receipt",
            "-q",
        ]
    )
    ruff_result = _run([sys.executable, "-m", "ruff", "check", *RUFF_FILES])
    module_smoke_result = _run(
        [
            sys.executable,
            "-m",
            "scripts.audit_stanford_positional_prefix_suffix_firewall_a34",
            "--help",
        ]
    )
    payload = {
        "receipt_id": "STANFORD_A34_ENGINEERING_VALIDATION_20260824",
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
        "module_import_smoke": module_smoke_result,
        "engineering_validation_passed": (
            pytest_result["exit_code"] == 0
            and ruff_result["exit_code"] == 0
            and module_smoke_result["exit_code"] == 0
        ),
        "module_smoke_read_archive_or_numeric_payload": False,
        "A32_scientific_engine_unchanged": True,
        "A33_failed_run_retried_or_resumed": False,
        "tests_passed_does_not_mean_science_model_or_Q1_passed": True,
        "training_or_holdout_access_performed": False,
    }
    with RECEIPT.open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps(payload, sort_keys=True))
    return 0 if payload["engineering_validation_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
