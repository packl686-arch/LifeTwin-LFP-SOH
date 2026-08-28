from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

from lifetwin.experiments.q1_protocol_v2_a32 import validate_protocol_a32


ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / (
    "research/early_cycle_shift/q1_protocol_v2/"
    "STANFORD_POSITIONAL_PREFIX_SUFFIX_FIREWALL_IMPLEMENTATION_LOCK_"
    "A32_20260824.json"
)
A32_OUTPUT = ROOT / (
    "research/early_cycle_shift/q1_v2_outputs/"
    "stanford_positional_prefix_suffix_firewall_interval_support_v2_1_a32_a1"
)
A31_OUTPUT_PARENT = ROOT / "research/early_cycle_shift/q1_v2_outputs"
A31_OUTPUT_GLOB = "stanford_prefix_suffix_firewall_interval_support_v2_1_a31_a1*"
FILES = (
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
    "tests/test_q1_protocol_v2_a32.py",
    "tests/test_interval_endpoint_left_truncation_a30.py",
    "tests/test_stanford_numeric_interval_a30.py",
    "tests/test_stanford_prefix_suffix_firewall_a31.py",
    "tests/test_stanford_prefix_suffix_firewall_a32.py",
    "tests/test_audit_stanford_prefix_suffix_firewall_a31.py",
    "tests/test_audit_stanford_positional_prefix_suffix_firewall_a32.py",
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


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    if LOCK.exists():
        raise FileExistsError("A32 implementation lock already exists")
    if A32_OUTPUT.exists():
        raise RuntimeError("A32 output exists before implementation freeze")
    if A31_OUTPUT_PARENT.exists() and list(A31_OUTPUT_PARENT.glob(A31_OUTPUT_GLOB)):
        raise RuntimeError("A31 was executed before A32 implementation freeze")
    protocol = validate_protocol_a32(ROOT)
    payload = {
        "run_id": (
            "STANFORD_POSITIONAL_PREFIX_SUFFIX_FIREWALL_INTERVAL_SUPPORT_"
            "V2_1_A32_A1"
        ),
        "freeze_time": datetime.now().astimezone().isoformat(timespec="seconds"),
        "timing_class": (
            "post_A32_receipt_pre_A32_real_archive_execution_while_A30_"
            "diagnostic_run_in_flight_or_closing"
        ),
        "protocol_effective_sha256": protocol["effective_protocol_chain_sha256"],
        "archive_path": (
            "D:/LFPData/_lifetwin_custody/"
            "STANFORD_181_PROCESSED_ACQUISITION_V2_1_A14_A1/Stanford_2.zip"
        ),
        "archive_size_bytes": 6_534_047_028,
        "archive_sha256": (
            "0b79cbec6b28adebb0511df60f28cc8e9bf88eb13101cd660a744112de1e2548"
        ),
        "A31_implementation_lock_sha256": (
            "06abab37e992cdbf6b5507f28ed484d5c54938c071b3f3b47f54074fcb19d357"
        ),
        "implementation_sha256": {
            relative: _sha256(ROOT / relative) for relative in FILES
        },
        "targeted_test_suite": list(TESTS),
        "identity_ledger_expected_member_count": 181,
        "prefix_eligibility_scope": "identity_plus_positions_1_to_100_only",
        "cycle_data_sequence_position_and_element_kind_preserved": True,
        "suffix_none_scalar_list_string_attacks_locked": True,
        "prefix_release_byte_invariance_locked": True,
        "A30_atomic_diagnostic_close_required_before_A32_execution": True,
        "A30_prefix_reuse_or_model_eligibility_allowed": False,
        "A31_run_id_retired_without_execution": True,
        "primary_reference_requires_10_of_10": True,
        "prefix_endpoint_and_qualification_outputs_physically_separate": True,
        "pickle_reconstruction_or_object_deserialization_allowed": False,
        "tests_passed_does_not_mean_numeric_science_model_or_Q1_passed": True,
        "support_increment_if_future_scientific_gate_passes": 1,
        "measurement_comparability_increment_under_A32": 0,
        "training_or_holdout_access_authorized": False,
    }
    with LOCK.open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps(payload, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
