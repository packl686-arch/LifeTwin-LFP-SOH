from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from lifetwin.experiments.early_cycle_commitment import (
    COMMITMENT_COLUMNS,
    PredictionCommitmentError,
    validate_prediction_commitment,
    write_prediction_commitment,
)


def _table(prefix: int, *, cells: int = 30) -> pd.DataFrame:
    rows = []
    for index in range(cells):
        prediction = 200.0 + index
        rows.append(
            {
                "opaque_cell_id": f"SYNTHETIC_OPAQUE_{index:03d}",
                "prefix_p": prefix,
                "predicted_l80_cycle": prediction,
                "lower_l80_cycle": prediction * 0.8,
                "upper_l80_cycle": prediction * 1.2,
                "uncertainty_log_scale": 0.1 + index * 0.001,
                "ambiguity_percentile": index / cells,
                "domain_percentile": index / cells,
                "joint_risk_score": index / cells,
                "decision": "accept" if index < 24 else "abstain",
                "decision_reason": "below_threshold" if index < 24 else "high_risk",
            }
        )
    return pd.DataFrame(rows, columns=COMMITMENT_COLUMNS)


def _config() -> dict[str, object]:
    return {
        "commitment_id": "synthetic_v0",
        "created_at_utc": "2026-08-23T00:00:00.000Z",
        "design_lock_file_sha256": "a" * 64,
        "development_release_plan_file_sha256": "b" * 64,
        "model_configuration_sha256": "c" * 64,
        "score_configuration_sha256": "d" * 64,
        "code_bundle_sha256": "e" * 64,
        "environment_lock_sha256": "f" * 64,
        "tie_break_seed": 2026082391,
        "threshold_scenario": "target_unlabeled_batch_ranking",
        "target_selective_coverage": 0.8,
    }


def test_truth_free_prediction_commitment_writes_and_validates(tmp_path: Path) -> None:
    output = tmp_path / "prediction_commitment_synthetic_v0"
    manifest = write_prediction_commitment(
        {50: _table(50), 100: _table(100)},
        output,
        commitment_config=_config(),
        execution_scope="synthetic_test",
    )
    report = validate_prediction_commitment(output)

    assert report["status"] == "valid"
    assert report["machine_commitment_valid"] is True
    assert report["truth_release_authorized_by_validation"] is False
    assert report["scoring_authorized_by_validation"] is False
    assert manifest["common_opaque_cell_count"] == 30
    assert manifest["accepted_counts"] == {"50": 24, "100": 24}
    assert manifest["assertions"]["truth_received_by_commitment_writer"] is False


def test_commitment_byte_tampering_is_detected(tmp_path: Path) -> None:
    output = tmp_path / "prediction_commitment_synthetic_v0"
    write_prediction_commitment(
        {50: _table(50), 100: _table(100)},
        output,
        commitment_config=_config(),
        execution_scope="synthetic_test",
    )
    with (output / "predictions_p050.csv").open("a", encoding="utf-8") as stream:
        stream.write("\n")

    report = validate_prediction_commitment(output)

    assert report["machine_commitment_valid"] is False
    assert any("hash changed" in issue for issue in report["issues"])


def test_prediction_table_cannot_contain_truth_column(tmp_path: Path) -> None:
    attacked = _table(50)
    attacked["l80_cycle"] = 300

    with pytest.raises(PredictionCommitmentError, match="columns changed"):
        write_prediction_commitment(
            {50: attacked, 100: _table(100)},
            tmp_path / "prediction_commitment_synthetic_v0",
            commitment_config=_config(),
            execution_scope="synthetic_test",
        )


def test_real_opaque_id_cannot_use_synthetic_commitment_scope(tmp_path: Path) -> None:
    attacked = _table(50)
    attacked.loc[0, "opaque_cell_id"] = "REAL_OPAQUE_001"

    with pytest.raises(PredictionCommitmentError, match="SYNTHETIC_OPAQUE"):
        write_prediction_commitment(
            {50: attacked, 100: _table(100)},
            tmp_path / "prediction_commitment_synthetic_v0",
            commitment_config=_config(),
            execution_scope="synthetic_test",
        )


def test_common_prefix_cohort_below_25_fails_closed(tmp_path: Path) -> None:
    p100 = _table(100)
    p100["opaque_cell_id"] = [
        f"SYNTHETIC_OPAQUE_P100_{index:03d}" for index in range(len(p100))
    ]

    with pytest.raises(PredictionCommitmentError, match="common"):
        write_prediction_commitment(
            {50: _table(50), 100: p100},
            tmp_path / "prediction_commitment_synthetic_v0",
            commitment_config=_config(),
            execution_scope="synthetic_test",
        )
