from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2 import (
    AMENDMENT_A1_FILES,
    AMENDMENT_A2_FILES,
    AMENDMENT_A3_FILES,
    CANONICAL_FILES,
    ProtocolValidationError,
    validate_amendment_a1,
    validate_amendment_a2,
    validate_amendment_a3,
    validate_protocol_bundle,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_DIR = ROOT / "research" / "early_cycle_shift" / "q1_protocol_v2"


def test_canonical_protocol_bundle_is_frozen_but_source_gate_is_closed() -> None:
    receipt = validate_protocol_bundle(PROTOCOL_DIR)
    assert set(receipt["files"]) == set(CANONICAL_FILES)
    assert receipt["assertions"]["right_censoring_primary"] is True
    assert receipt["assertions"]["current_source_gate_passed"] is False
    assert receipt["current_counts"] == {
        "qualified_evaluable_development_families": 2,
        "qualified_untouched_holdout_families": 1,
    }


def test_tongji_opened_flag_is_a_hard_failure(tmp_path: Path) -> None:
    copied = tmp_path / "protocol"
    copied.mkdir()
    for name in CANONICAL_FILES:
        (copied / name).write_bytes((PROTOCOL_DIR / name).read_bytes())
    payload = json.loads((copied / "PROTOCOL_V2_0_20260823.json").read_text())
    payload["tongji"]["model_input_opened"] = True
    (copied / "PROTOCOL_V2_0_20260823.json").write_text(
        json.dumps(payload), encoding="utf-8"
    )
    with pytest.raises(ProtocolValidationError, match="Tongji input"):
        validate_protocol_bundle(copied)


def test_seen_source_relabelled_as_holdout_is_a_hard_failure(tmp_path: Path) -> None:
    copied = tmp_path / "protocol"
    copied.mkdir()
    for name in CANONICAL_FILES:
        (copied / name).write_bytes((PROTOCOL_DIR / name).read_bytes())
    csv_path = copied / "SOURCE_ROLE_LOCK_V2_0_20260823.csv"
    with csv_path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
        fieldnames = list(rows[0])
    rows[0]["v2_role"] = "untouched_holdout_fake"
    with csv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    with pytest.raises(ProtocolValidationError, match="MATR_A123_FASTCHARGE role"):
        validate_protocol_bundle(copied)


def test_amendment_corrects_nasa_exposure_without_changing_roles() -> None:
    receipt = validate_amendment_a1(PROTOCOL_DIR)
    assert set(receipt["files"]) == set(AMENDMENT_A1_FILES)
    assert receipt["assertions"]["base_bundle_unchanged"] is True
    assert receipt["assertions"]["nasa_still_development_only"] is True


def test_amendment_cannot_promote_nasa_to_holdout(tmp_path: Path) -> None:
    copied = tmp_path / "protocol"
    copied.mkdir()
    for name in (*CANONICAL_FILES, *AMENDMENT_A1_FILES):
        (copied / name).write_bytes((PROTOCOL_DIR / name).read_bytes())
    (copied / "PROTOCOL_V2_0_FREEZE_RECEIPT.json").write_bytes(
        (PROTOCOL_DIR / "PROTOCOL_V2_0_FREEZE_RECEIPT.json").read_bytes()
    )
    amendment_path = copied / "PROTOCOL_V2_0_AMENDMENT_A1_20260823.json"
    payload = json.loads(amendment_path.read_text(encoding="utf-8"))
    payload["effects"]["nasa_can_be_holdout"] = True
    amendment_path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ProtocolValidationError, match="nasa_can_be_holdout"):
        validate_amendment_a1(copied)


def test_a2_discloses_post_nasa_timing_and_keeps_training_closed() -> None:
    receipt = validate_amendment_a2(PROTOCOL_DIR)
    assert set(receipt["files"]) == set(AMENDMENT_A2_FILES)
    assert receipt["assertions"]["post_qualification_timing_disclosed"] is True
    assert receipt["assertions"]["nasa_failed_gate_preserved"] is True
    assert receipt["assertions"]["michigan_two_campaigns_one_family"] is True
    assert receipt["assertions"]["imported_life_labels_forbidden"] is True
    assert receipt["assertions"]["training_still_no_go"] is True


def test_a3_excludes_unresolved_twelve_cell_michigan_representation() -> None:
    receipt = validate_amendment_a3(PROTOCOL_DIR)
    assert set(receipt["files"]) == set(AMENDMENT_A3_FILES)
    assert receipt["assertions"]["readme_only_timing"] is True
    assert receipt["assertions"]["mich_40_candidate"] is True
    assert receipt["assertions"]["mich_exp_12_excluded_pending_crosswalk"] is True
    assert receipt["assertions"]["michigan_one_source_family"] is True
    assert receipt["assertions"]["training_still_no_go"] is True
