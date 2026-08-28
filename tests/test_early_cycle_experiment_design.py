from __future__ import annotations

import json
from pathlib import Path

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.experiments.early_cycle_design import (
    load_experiment_design_lock,
    validate_experiment_design_lock,
)


ROOT = Path(__file__).resolve().parents[1]
DESIGN = (
    ROOT / "research/early_cycle_shift/EXPERIMENT_DESIGN_LOCK_V0.json"
)


def _write_with_fresh_hash(path: Path, value: dict[str, object]) -> None:
    payload = dict(value)
    payload.pop("lock_content_sha256", None)
    attacked = {
        **payload,
        "lock_content_sha256": canonical_json_sha256(payload),
    }
    path.write_text(json.dumps(attacked, indent=2) + "\n", encoding="utf-8")


def test_frozen_experiment_design_is_valid_but_cannot_authorize_training() -> None:
    design = load_experiment_design_lock(DESIGN)
    report = validate_experiment_design_lock(DESIGN)

    assert design["metrics"]["primary_point_risk"] == (
        "absolute_natural_log_L80_error"
    )
    assert report["status"] == "valid_design_implementation_incomplete"
    assert report["machine_design_valid"] is True
    assert report["training_authorized_by_validation"] is False
    assert report["holdout_input_open_authorized"] is False
    assert report["missing_required_model_implementations"]


def test_content_byte_tampering_is_detected(tmp_path: Path) -> None:
    copied = tmp_path / "design.json"
    copied.write_bytes(DESIGN.read_bytes())
    copied.write_text(
        copied.read_text(encoding="utf-8").replace(
            "absolute_natural_log_L80_error", "MAE_cycles", 1
        ),
        encoding="utf-8",
    )

    report = validate_experiment_design_lock(copied)

    assert report["machine_design_valid"] is False
    assert "content hash changed" in report["issues"][0]


def test_rehashed_metric_change_still_fails_semantic_gate(tmp_path: Path) -> None:
    value = json.loads(DESIGN.read_text(encoding="utf-8"))
    value["metrics"]["primary_point_risk"] = "MAE_cycles"
    attacked = tmp_path / "design.json"
    _write_with_fresh_hash(attacked, value)

    report = validate_experiment_design_lock(attacked)

    assert report["machine_design_valid"] is False
    assert "primary point risk changed" in report["issues"][0]


def test_rehashed_training_authorization_flip_fails(tmp_path: Path) -> None:
    value = json.loads(DESIGN.read_text(encoding="utf-8"))
    value["authorization"]["model_training_authorized"] = True
    attacked = tmp_path / "design.json"
    _write_with_fresh_hash(attacked, value)

    report = validate_experiment_design_lock(attacked)

    assert report["machine_design_valid"] is False
    assert "cannot authorize execution" in report["issues"][0]


def test_required_strong_model_slot_cannot_be_removed(tmp_path: Path) -> None:
    value = json.loads(DESIGN.read_text(encoding="utf-8"))
    value["model_candidate_grid"] = [
        item
        for item in value["model_candidate_grid"]
        if item["model_id"] != "batterylife_cyclepatch_replication"
    ]
    attacked = tmp_path / "design.json"
    _write_with_fresh_hash(attacked, value)

    report = validate_experiment_design_lock(attacked)

    assert report["machine_design_valid"] is False
    assert "model candidate inventory changed" in report["issues"][0]
