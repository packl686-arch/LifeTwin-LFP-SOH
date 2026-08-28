from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

from lifetwin.experiments.q1_protocol_v2_a30 import validate_protocol_a30


ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / (
    "research/early_cycle_shift/q1_protocol_v2/"
    "STANFORD_NUMERIC_INTERVAL_IMPLEMENTATION_LOCK_A30_20260824.json"
)
A30_OUTPUT = ROOT / (
    "research/early_cycle_shift/q1_v2_outputs/"
    "stanford_numeric_qc_interval_support_v2_1_a30_a1"
)
FILES = (
    "src/lifetwin/experiments/q1_protocol_v2_a29.py",
    "src/lifetwin/experiments/q1_protocol_v2_a30.py",
    "src/lifetwin/data/interval_endpoint_left_truncation_a30.py",
    "src/lifetwin/data/stanford_numeric_interval_a30.py",
    "scripts/audit_stanford_numeric_interval_a30.py",
    "scripts/freeze_stanford_a30_implementation.py",
    "scripts/validate_stanford_a30_engineering.py",
    "tests/test_q1_protocol_v2_a29.py",
    "tests/test_q1_protocol_v2_a30.py",
    "tests/test_interval_endpoint_left_truncation_a30.py",
    "tests/test_stanford_numeric_interval_a30.py",
)
TESTS = (
    "tests/test_q1_protocol_v2_a29.py",
    "tests/test_q1_protocol_v2_a30.py",
    "tests/test_interval_endpoint_left_truncation_a30.py",
    "tests/test_stanford_numeric_interval_a30.py",
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    if LOCK.exists():
        raise FileExistsError("A30 implementation lock already exists")
    if A30_OUTPUT.exists():
        raise RuntimeError("A30 output exists before implementation freeze")
    protocol = validate_protocol_a30(ROOT)
    payload = {
        "run_id": "STANFORD_NUMERIC_QC_INTERVAL_SUPPORT_V2_1_A30_A1",
        "freeze_time": datetime.now().astimezone().isoformat(timespec="seconds"),
        "timing_class": "post_A30_receipt_pre_A30_real_archive_numeric_execution",
        "protocol_effective_sha256": protocol["effective_protocol_chain_sha256"],
        "archive_path": (
            "D:/LFPData/_lifetwin_custody/"
            "STANFORD_181_PROCESSED_ACQUISITION_V2_1_A14_A1/Stanford_2.zip"
        ),
        "archive_size_bytes": 6_534_047_028,
        "archive_sha256": (
            "0b79cbec6b28adebb0511df60f28cc8e9bf88eb13101cd660a744112de1e2548"
        ),
        "implementation_sha256": {
            relative: _sha256(ROOT / relative) for relative in FILES
        },
        "targeted_test_suite": list(TESTS),
        "flow_terminal_reason_priority_locked": True,
        "both_flow_conservation_equations_locked": True,
        "main_coordinate": "processed_sequence_position",
        "already_spent_cycles_quantiles": "linear_interpolation_type_7",
        "already_spent_cycles_individual_output_allowed": False,
        "primary_reference_requires_10_of_10": True,
        "prefix_and_endpoint_outputs_physically_separate": True,
        "pickle_reconstruction_or_object_deserialization_allowed": False,
        "tests_passed_does_not_mean_numeric_science_model_or_Q1_passed": True,
        "support_increment_if_future_scientific_gate_passes": 1,
        "measurement_comparability_increment_under_A30": 0,
        "training_or_holdout_access_authorized": False,
    }
    with LOCK.open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps(payload, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
