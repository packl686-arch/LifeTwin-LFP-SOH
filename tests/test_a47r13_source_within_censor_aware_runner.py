"""A47R13 JSON NA serialization tests."""

from lifetwin.experiments.a47r13_source_within_censor_aware_runner import _safe_json_dumps


def test_nonfinite_diagnostic_values_serialize_as_null() -> None:
    encoded = _safe_json_dumps({"score": float("inf"), "nested": [float("-inf"), 1.0]}, allow_nan=False)
    assert '"score": null' in encoded
    assert '"nested": [null, 1.0]' in encoded
