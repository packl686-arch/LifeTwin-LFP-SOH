"""A47R12 failure-isolation tests; no input data are opened."""

from lifetwin.experiments.a47r12_source_within_censor_aware_runner import _run_source_model_isolated


def test_numerical_contract_failure_becomes_source_model_na() -> None:
    result = _run_source_model_isolated("SYNTHETIC", "lognormal", [])
    assert result["status"] == "NA"
    assert "failure_reason" in result
    assert result["oof_row_count"] == 0
