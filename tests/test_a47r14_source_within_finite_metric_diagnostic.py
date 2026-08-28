from __future__ import annotations

import json

import pytest

from lifetwin.experiments import a47r14_source_within_finite_metric_diagnostic as r14


def _complete_result() -> dict[str, object]:
    fit = {
        "selected_penalty": 0.1,
        "inner_nll_by_penalty": {"0.0": 1.2, "0.1": 1.1},
        "fit_diagnostics": {
            "initializations": [
                {"objective": 1.0, "gradient_norm": 1e-5},
                {"objective": 1.1, "gradient_norm": 2e-5},
            ]
        },
    }
    return {
        "status": "complete",
        "model_nll": 1.0,
        "baseline_nll": 1.1,
        "delta_nll_model_minus_baseline": -0.1,
        "folds": [{"model": fit, "baseline": fit}],
        "oof_rows": [
            {"model_log_probability": -1.0, "baseline_log_probability": -1.1}
        ],
    }


def test_all_declared_critical_paths_require_finite_numbers() -> None:
    result = _complete_result()
    result["folds"][0]["model"]["fit_diagnostics"]["initializations"][0]["objective"] = "bad"  # type: ignore[index]
    result["folds"][0]["model"]["fit_diagnostics"]["initializations"][1]["gradient_norm"] = float("inf")  # type: ignore[index]
    result["folds"][0]["model"]["inner_nll_by_penalty"]["0.1"] = None  # type: ignore[index]
    result["oof_rows"][0]["model_log_probability"] = {"oops": 1}  # type: ignore[index]
    result["oof_rows"][0]["baseline_log_probability"] = float("nan")  # type: ignore[index]
    paths = r14._finite_metric_paths(result)
    assert any("objective" in path for path in paths)
    assert any("gradient_norm" in path for path in paths)
    assert any("inner_nll_by_penalty" in path for path in paths)
    assert any("model_log_probability" in path for path in paths)
    assert any("baseline_log_probability" in path for path in paths)


def test_finite_complete_result_has_no_critical_errors() -> None:
    assert r14._finite_metric_paths(_complete_result()) == []
    incomplete = _complete_result()
    del incomplete["oof_rows"][0]["baseline_log_probability"]  # type: ignore[index]
    assert "oof_rows[0].baseline_log_probability" in r14._missing_critical_metric_paths(incomplete)


def test_nonfinite_result_is_structured_na_before_serialization(monkeypatch: pytest.MonkeyPatch) -> None:
    result = _complete_result()
    result["model_nll"] = float("inf")
    monkeypatch.setattr(r14, "_ORIGINAL_RUN_SOURCE_MODEL", lambda _source, _kind, _rows: result)
    checked = r14._run_source_model_checked("MATR_A123_FASTCHARGE", "lognormal", [])
    assert checked["status"] == "NA"
    assert checked["failure_stage"] == "metric_validation_before_serialization"
    assert checked["metric_path"] == "model_nll"
    assert checked["critical_metric_paths"] == ["model_nll"]


def test_original_na_is_structured_with_failure_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        r14,
        "_ORIGINAL_RUN_SOURCE_MODEL",
        lambda _source, _kind, _rows: {"status": "NA", "failure_reason": "no finite inner NLL"},
    )
    checked = r14._run_source_model_checked("MICHIGAN_BATTERY_LAB_NMC", "weibull", [])
    assert checked["status"] == "NA"
    assert checked["failure_stage"] == "source_model_execution"
    assert checked["metric_path"] == "source_model_execution"
    assert checked["nonfinite_reason"] == "predeclared_model_failure"


def test_finite_complete_result_is_preserved(monkeypatch: pytest.MonkeyPatch) -> None:
    result = _complete_result()
    monkeypatch.setattr(r14, "_ORIGINAL_RUN_SOURCE_MODEL", lambda _source, _kind, _rows: result)
    assert r14._run_source_model_checked("MATR_A123_FASTCHARGE", "lognormal", []) is result


def test_raw_source_identity_is_required(tmp_path) -> None:
    prefix = tmp_path / "prefix.jsonl"
    endpoint = tmp_path / "endpoint.jsonl"
    prefix.write_text(json.dumps({"source_family_id": None}) + "\n", encoding="utf-8")
    endpoint.write_text(json.dumps({"source_family_id": "MATR_A123_FASTCHARGE"}) + "\n", encoding="utf-8")
    with pytest.raises(r14.A47R14ContractError, match="source_family_id"):
        r14._validate_raw_source_ids(prefix, endpoint, "MATR_A123_FASTCHARGE")


def test_strict_rows_reject_missing_or_duplicate_identity() -> None:
    row = r14.r9.base.Row("MATR_A123_FASTCHARGE", "cell-1", (1.0,), 0.0, 1.0, 2.0, None, True)
    with pytest.raises(r14.A47R14ContractError, match="source identity"):
        r14._validate_strict_rows("MATR_A123_FASTCHARGE", [r14.r9.base.Row(None, "cell-1", (1.0,), 0.0, 1.0, 2.0, None, True)])  # type: ignore[arg-type]
    with pytest.raises(r14.A47R14ContractError, match="duplicate"):
        r14._validate_strict_rows("MATR_A123_FASTCHARGE", [row, row])
