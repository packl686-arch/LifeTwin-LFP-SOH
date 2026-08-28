from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.experiments.early_cycle_robustness import (
    FROZEN_ROBUSTNESS_SEEDS,
    ROBUSTNESS_SCENARIOS,
    EarlyCycleRobustnessError,
    perturb_synthetic_target_prefix,
)


WORKSPACE = Path(__file__).resolve().parents[1]


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _prefix_rows(prefix: int = 50) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for cell_index in range(3):
        for cycle in range(1, prefix + 1):
            rows.append(
                {
                    "source_family_id": "SYNTHETIC_TARGET_FAMILY",
                    "campaign_id": "SYNTHETIC_TARGET_CAMPAIGN",
                    "snapshot_id": "SYNTHETIC_TARGET_SNAPSHOT",
                    "physical_cell_id": f"SYNTHETIC_TARGET_CELL_{cell_index:03d}",
                    "cycle_index": cycle,
                    "prefix_p": prefix,
                    "soh": (
                        1.01
                        - 0.0006 * cycle
                        - 0.00001 * ((cycle + cell_index) % 7) ** 2
                    ),
                }
            )
    return pd.DataFrame(rows)


@pytest.mark.parametrize("scenario_id", list(ROBUSTNESS_SCENARIOS))
def test_all_frozen_robustness_scenarios_are_outcome_free_and_valid(
    scenario_id: str,
) -> None:
    bundle = perturb_synthetic_target_prefix(
        _prefix_rows(),
        prefix_p=50,
        scenario_id=scenario_id,
        robustness_seed=FROZEN_ROBUSTNESS_SEEDS[0],
        execution_scope="synthetic_test",
    )

    assert len(bundle.prefix_rows) == 150
    assert bundle.receipt["physical_cell_count"] == 3
    assert bundle.receipt["assertions"]["target_labels_received"] is False
    assert bundle.receipt["assertions"]["post_landmark_rows_received"] is False
    assert not {
        "l80_cycle",
        "event_observed",
        "followup_cycle",
    } & set(bundle.prefix_rows)


def test_robustness_is_deterministic_and_row_order_invariant() -> None:
    frame = _prefix_rows()
    first = perturb_synthetic_target_prefix(
        frame,
        prefix_p=50,
        scenario_id="combined_noise_0p005_missing_0p10",
        robustness_seed=FROZEN_ROBUSTNESS_SEEDS[1],
        execution_scope="synthetic_test",
    )
    second = perturb_synthetic_target_prefix(
        frame.sample(frac=1.0, random_state=19),
        prefix_p=50,
        scenario_id="combined_noise_0p005_missing_0p10",
        robustness_seed=FROZEN_ROBUSTNESS_SEEDS[1],
        execution_scope="synthetic_test",
    )

    pd.testing.assert_frame_equal(first.prefix_rows, second.prefix_rows)
    assert first.receipt["output_prefix_content_sha256"] == second.receipt[
        "output_prefix_content_sha256"
    ]
    assert first.receipt["receipt_content_sha256"] == second.receipt[
        "receipt_content_sha256"
    ]


def test_missingness_masks_only_frozen_number_of_internal_cycles() -> None:
    bundle = perturb_synthetic_target_prefix(
        _prefix_rows(),
        prefix_p=50,
        scenario_id="missing_internal_cycles_0p10",
        robustness_seed=FROZEN_ROBUSTNESS_SEEDS[0],
        execution_scope="synthetic_test",
    )

    assert bundle.receipt["masked_internal_cycle_count_before_interpolation"] == 12
    for _, cell in bundle.prefix_rows.groupby("physical_cell_id"):
        assert cell["cycle_index"].tolist() == list(range(1, 51))
        assert cell["soh"].notna().all()


def test_different_frozen_seed_changes_noise_realization() -> None:
    frame = _prefix_rows()
    first = perturb_synthetic_target_prefix(
        frame,
        prefix_p=50,
        scenario_id="noise_sigma_soh_0p005",
        robustness_seed=FROZEN_ROBUSTNESS_SEEDS[0],
        execution_scope="synthetic_test",
    )
    second = perturb_synthetic_target_prefix(
        frame,
        prefix_p=50,
        scenario_id="noise_sigma_soh_0p005",
        robustness_seed=FROZEN_ROBUSTNESS_SEEDS[1],
        execution_scope="synthetic_test",
    )

    assert first.receipt["output_prefix_content_sha256"] != second.receipt[
        "output_prefix_content_sha256"
    ]


def test_robustness_rejects_outcome_side_channel() -> None:
    attacked = _prefix_rows()
    attacked["l80_cycle"] = 400

    with pytest.raises(EarlyCycleRobustnessError, match="outcome or future"):
        perturb_synthetic_target_prefix(
            attacked,
            prefix_p=50,
            scenario_id="baseline_unperturbed",
            robustness_seed=FROZEN_ROBUSTNESS_SEEDS[0],
            execution_scope="synthetic_test",
        )


def test_robustness_rejects_non_synthetic_identity() -> None:
    attacked = _prefix_rows()
    attacked["physical_cell_id"] = attacked["physical_cell_id"].str.replace(
        "SYNTHETIC_", "REAL_", regex=False
    )

    with pytest.raises(EarlyCycleRobustnessError, match="SYNTHETIC"):
        perturb_synthetic_target_prefix(
            attacked,
            prefix_p=50,
            scenario_id="baseline_unperturbed",
            robustness_seed=FROZEN_ROBUSTNESS_SEEDS[0],
            execution_scope="synthetic_test",
        )


def test_real_robustness_remains_locked_before_input_validation() -> None:
    with pytest.raises(EarlyCycleRobustnessError, match="future supplemental"):
        perturb_synthetic_target_prefix(
            pd.DataFrame(),
            prefix_p=50,
            scenario_id="baseline_unperturbed",
            robustness_seed=FROZEN_ROBUSTNESS_SEEDS[0],
            execution_scope="authorized_development_robustness",
        )


def test_post_landmark_row_fails_closed() -> None:
    attacked = pd.concat(
        [
            _prefix_rows(),
            pd.DataFrame(
                [
                    {
                        "source_family_id": "SYNTHETIC_TARGET_FAMILY",
                        "campaign_id": "SYNTHETIC_TARGET_CAMPAIGN",
                        "snapshot_id": "SYNTHETIC_TARGET_SNAPSHOT",
                        "physical_cell_id": "SYNTHETIC_TARGET_CELL_000",
                        "cycle_index": 51,
                        "prefix_p": 50,
                        "soh": 0.95,
                    }
                ]
            ),
        ],
        ignore_index=True,
    )

    with pytest.raises(EarlyCycleRobustnessError, match="grid"):
        perturb_synthetic_target_prefix(
            attacked,
            prefix_p=50,
            scenario_id="baseline_unperturbed",
            robustness_seed=FROZEN_ROBUSTNESS_SEEDS[0],
            execution_scope="synthetic_test",
        )


def test_frozen_robustness_plan_matches_code_and_never_authorizes() -> None:
    plan_path = (
        WORKSPACE
        / "research"
        / "early_cycle_shift"
        / "ROBUSTNESS_ANALYSIS_PLAN_V0.json"
    )
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    payload = dict(plan)
    content_hash = payload.pop("plan_content_sha256")

    assert canonical_json_sha256(payload) == content_hash
    assert plan["scenarios"] == {
        key: dict(value) for key, value in ROBUSTNESS_SCENARIOS.items()
    }
    assert plan["robustness_seeds"] == list(FROZEN_ROBUSTNESS_SEEDS)
    assert plan["implementation"]["file_sha256"] == _sha256_file(
        WORKSPACE / plan["implementation"]["file"]
    )
    assert plan["implementation"]["test_file_sha256"] == _sha256_file(Path(__file__))
    assert not any(plan["authorization_boundary"].values())
    assert not any(plan["result_exposure_state"].values())
