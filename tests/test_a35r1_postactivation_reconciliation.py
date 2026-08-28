from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments import a35r1_postactivation_reconciliation as module
from lifetwin.experiments.a35r1_postactivation_reconciliation import (
    A35R1PostactivationReconciliationError,
    RECEIPT,
    validate_postactivation_reconciliation,
)


ROOT = Path(__file__).resolve().parents[1]


def test_postactivation_reconciliation_is_hash_bound_and_non_scientific() -> None:
    result = validate_postactivation_reconciliation(ROOT)
    assert result["validation_status"] == "passed"
    assert result["preactivation_tests_skipped_after_commit"] == 5
    assert result["scientific_evidence_increased"] is False


def test_reconciliation_file_drift_fails(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    receipt = json.loads((ROOT / RECEIPT).read_text(encoding="utf-8"))
    receipt = copy.deepcopy(receipt)
    receipt["file_records"][0]["sha256"] = "0" * 64
    target = tmp_path / RECEIPT
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(receipt), encoding="utf-8")
    monkeypatch.setattr(module, "RECEIPT", target.resolve())
    with pytest.raises(A35R1PostactivationReconciliationError):
        validate_postactivation_reconciliation(ROOT)


@pytest.mark.parametrize(
    "key",
    [
        "protocol_chain_or_activation_output_changed",
        "training_authorized",
        "holdout_access_or_scoring_authorized",
        "scientific_evidence_increased",
        "JCR_Q1_readiness_reached",
    ],
)
def test_reconciliation_overclaim_fails(
    key: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    receipt = json.loads((ROOT / RECEIPT).read_text(encoding="utf-8"))
    receipt = copy.deepcopy(receipt)
    receipt["evidence_boundary"][key] = True

    original_loads = json.loads

    def loads_with_mutation(value: str, *args: object, **kwargs: object) -> object:
        parsed = original_loads(value, *args, **kwargs)
        if isinstance(parsed, dict) and parsed.get("receipt_id") == receipt["receipt_id"]:
            return receipt
        return parsed

    monkeypatch.setattr(module.json, "loads", loads_with_mutation)
    with pytest.raises(A35R1PostactivationReconciliationError):
        validate_postactivation_reconciliation(ROOT)
