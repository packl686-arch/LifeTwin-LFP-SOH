from __future__ import annotations

import json
from pathlib import Path
from typing import Any


REQUIRED_SOURCES = {
    "MATR_A123_FASTCHARGE",
    "UCONN_ISU_ILCC_AGING",
    "MICHIGAN_BATTERY_LAB_NMC",
}
REQUIRED_TESTS = {
    "pre_landmark_first_crossing_excluded",
    "exact_landmark_crossing",
    "delayed_entry_interval_likelihood_contains_S_E",
    "right_censoring_with_delayed_entry",
    "wide_interval_vs_dense_interval_sensitivity",
    "schedule_shift_under_fixed_latent_crossing",
    "entry_shift_under_fixed_latent_crossing",
    "prefix_suffix_invariance",
    "off_grid_and_overflow_rule",
    "measurement_class_swap_blocked",
}


class A45ProtocolError(ValueError):
    pass


def validate_protocol(protocol: dict[str, Any]) -> dict[str, Any]:
    if protocol.get("protocol_id") != "LIFETWIN_Q1_V2_1_A45_20260826":
        raise A45ProtocolError("unexpected A45 protocol id")
    if protocol.get("training_authorized") is not False:
        raise A45ProtocolError("A45 training gate must remain closed")
    if protocol.get("current_comparable_family_count_remains") != 0:
        raise A45ProtocolError("A45 cannot increase current comparable count")
    if protocol.get("historical_candidate_family_count_remains") != 3:
        raise A45ProtocolError("A45 historical candidate count drifted")
    sources = protocol.get("source_estimands")
    if not isinstance(sources, dict) or set(sources) != REQUIRED_SOURCES:
        raise A45ProtocolError("A45 source estimand set is not exact")
    likelihood = protocol.get("likelihood_contract", {})
    for fragment in ("S(L)-S(R)", "S(E)", "right_censor_term"):
        if fragment not in json.dumps(likelihood, ensure_ascii=False):
            raise A45ProtocolError(f"A45 likelihood contract misses {fragment}")
    tests = set(protocol.get("required_synthetic_tests", []))
    if tests != REQUIRED_TESTS:
        raise A45ProtocolError("A45 synthetic-test contract is not exact")
    if protocol.get("gate_rules", {}).get("pooled_or_LODO_requires", [])[0] != "current_analysis_eligible_comparable_family_count_at_least_4":
        raise A45ProtocolError("A45 pooled gate is not source-count guarded")
    return {
        "protocol_id": protocol["protocol_id"],
        "validation_status": "passed",
        "current_comparable_family_count": 0,
        "training_authorized": False,
        "required_source_count": len(sources),
        "required_synthetic_test_count": len(tests),
    }


def validate_file(path: Path) -> dict[str, Any]:
    return validate_protocol(json.loads(path.read_text(encoding="utf-8")))
