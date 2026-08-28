"""Regression tests for the independent A47R13 result validator."""

import json
from pathlib import Path

import pytest

from scripts.validate_a47r13_result import A47R13ResultError, audit_aggregate, validate_aggregate


AGGREGATE = Path(
    "research/early_cycle_shift/q1_v2_outputs/"
    "a47r13_source_within_censor_aware_diagnostic_a1/"
    "aggregate_source_within_censor_aware.json"
)


def test_completed_a47r13_payload_has_finite_paired_metrics() -> None:
    audit = audit_aggregate(AGGREGATE)
    assert audit["audit_status"] == "failed_contract"
    assert "inner_nll_by_penalty" in audit["error"]
    assert len(audit["critical_null_paths"]) == 6


def _replace_known_legacy_nulls(payload: dict) -> None:
    for source in payload["sources"].values():
        for model in source["models"].values():
            for fold in model.get("folds", []):
                for role in ("model", "baseline"):
                    for penalty, score in fold.get(role, {}).get("inner_nll_by_penalty", {}).items():
                        if score is None:
                            fold[role]["inner_nll_by_penalty"][penalty] = 1.0


def _mutated_payload(tmp_path: Path, mutate) -> Path:
    payload = json.loads(AGGREGATE.read_text(encoding="utf-8"))
    _replace_known_legacy_nulls(payload)
    mutate(payload)
    path = tmp_path / "aggregate.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_nonfinite_metric_is_not_accepted_as_null(tmp_path: Path) -> None:
    path = _mutated_payload(
        tmp_path,
        lambda payload: payload["sources"]["MATR_A123_FASTCHARGE"]["models"]["lognormal"].update({"model_nll": None}),
    )
    with pytest.raises(A47R13ResultError, match="model_nll"):
        validate_aggregate(path)


def test_na_without_reason_is_not_accepted(tmp_path: Path) -> None:
    path = _mutated_payload(
        tmp_path,
        lambda payload: payload["sources"]["MICHIGAN_BATTERY_LAB_NMC"]["models"]["weibull"].update({"failure_reason": None}),
    )
    with pytest.raises(A47R13ResultError, match="failure_reason"):
        validate_aggregate(path)


def test_source_identity_mismatch_is_not_accepted(tmp_path: Path) -> None:
    def mutate(payload):
        rows = payload["sources"]["MATR_A123_FASTCHARGE"]["models"]["lognormal"]["oof_rows"]
        rows[0]["source_family_id"] = "wrong_source"

    path = _mutated_payload(tmp_path, mutate)
    with pytest.raises(A47R13ResultError, match="identity mismatch"):
        validate_aggregate(path)


def test_delta_must_be_paired_difference(tmp_path: Path) -> None:
    path = _mutated_payload(
        tmp_path,
        lambda payload: payload["sources"]["MATR_A123_FASTCHARGE"]["models"]["lognormal"].update(
            {"delta_nll_model_minus_baseline": 0.0}
        ),
    )
    with pytest.raises(A47R13ResultError, match="paired difference"):
        validate_aggregate(path)
