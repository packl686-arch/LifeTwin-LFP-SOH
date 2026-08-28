from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

from lifetwin.experiments.q1_protocol_v2_a34 import validate_protocol_a34


ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / (
    "research/early_cycle_shift/q1_protocol_v2/"
    "STANFORD_INTERRUPTION_RECOVERY_IMPLEMENTATION_LOCK_A34_20260824.json"
)
A34_OUTPUT = ROOT / (
    "research/early_cycle_shift/q1_v2_outputs/"
    "stanford_positional_prefix_suffix_firewall_interval_support_v2_1_a34_a1"
)
A33_FAILURE = ROOT / (
    "research/early_cycle_shift/q1_v2_outputs/"
    "stanford_positional_prefix_suffix_firewall_interval_support_v2_1_a33_a1/"
    "FAILED.json"
)
FILES = (
    "src/lifetwin/experiments/q1_protocol_v2_a34.py",
    "scripts/freeze_protocol_a34.py",
    "scripts/audit_stanford_positional_prefix_suffix_firewall_a34.py",
    "scripts/freeze_stanford_a34_implementation.py",
    "scripts/validate_stanford_a34_engineering.py",
    "tests/test_q1_protocol_v2_a34.py",
    "tests/test_audit_stanford_positional_prefix_suffix_firewall_a34.py",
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


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    if LOCK.exists():
        raise FileExistsError("A34 implementation lock already exists")
    if A34_OUTPUT.exists():
        raise RuntimeError("A34 output exists before implementation freeze")
    if _sha256(A33_FAILURE) != (
        "83d031b6f98a677ab4eb912ceb2b12fd80a398e8cdb02ba968ec7ad0dcec5cd1"
    ):
        raise RuntimeError("A33 failure evidence drifted before A34 lock")
    protocol = validate_protocol_a34(ROOT)
    payload = {
        "run_id": (
            "STANFORD_POSITIONAL_PREFIX_SUFFIX_FIREWALL_INTERVAL_SUPPORT_"
            "V2_1_A34_A1"
        ),
        "freeze_time": datetime.now().astimezone().isoformat(timespec="seconds"),
        "timing_class": "post_A34_receipt_pre_A34_real_archive_execution",
        "protocol_effective_sha256": protocol["effective_protocol_chain_sha256"],
        "A32_scientific_engine_lock_sha256": (
            "1a2c02493f1980884f66962a0307c65893a95f9237e3bef8a93e97ae4716d787"
        ),
        "A33_failure_sha256": _sha256(A33_FAILURE),
        "required_entrypoint": (
            "python -m scripts.audit_stanford_positional_prefix_suffix_firewall_a34"
        ),
        "implementation_sha256": {
            relative: _sha256(ROOT / relative) for relative in FILES
        },
        "targeted_test_suite": list(TESTS),
        "module_import_smoke_test_required": True,
        "A32_scientific_engine_unchanged": True,
        "A33_failed_run_retried_or_resumed": False,
        "A33_partial_state_reused": False,
        "tests_passed_does_not_mean_numeric_science_model_or_Q1_passed": True,
        "support_increment_if_future_scientific_gate_passes": 1,
        "measurement_comparability_increment_under_A34": 0,
        "training_or_holdout_access_authorized": False,
    }
    with LOCK.open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps(payload, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
