from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from lifetwin.data.early_cycle_contract import (
    EarlyCycleContractError,
    validate_early_cycle_rows,
    validate_l80_labels,
)
from lifetwin.data.early_cycle_split import (
    EarlyCycleSplitError,
    assert_family_lodo_isolation,
    family_lodo_split,
    summarize_family_lodo,
)
from lifetwin.data.integrity import canonical_frame_sha256
from lifetwin.data.l80_labels import build_landmark_bundle, derive_l80_labels
from lifetwin.data.prefix_readers import read_prefix_with_receipt
from lifetwin.data.source_transforms import (
    SourceTransformError,
    apply_training_standardizer,
    fit_training_standardizer,
)
from lifetwin.data.snapshot_manifest import (
    SnapshotManifestError,
    build_snapshot_manifest,
    verify_snapshot_manifest,
)


def _cell_rows(
    *,
    family: str,
    campaign: str,
    cell: str,
    first_crossing: int | None = None,
    recovery_cycle: int | None = None,
    missing_cycles: tuple[int, ...] = (),
    final_cycle: int = 110,
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for cycle in range(1, final_cycle + 1):
        if cycle in missing_cycles:
            continue
        capacity = 0.95
        if first_crossing is not None and cycle >= first_crossing:
            capacity = 0.79
        if recovery_cycle is not None and cycle == recovery_cycle:
            capacity = 0.86
        rows.append(
            {
                "source_family_id": family,
                "campaign_id": campaign,
                "snapshot_id": f"snapshot-{family}",
                "physical_cell_id": cell,
                "cycle_index": cycle,
                "discharge_capacity_ah": capacity,
                "temperature_avg_c": 25.0,
            }
        )
    return rows


@pytest.fixture
def canonical_tables() -> tuple[pd.DataFrame, pd.DataFrame]:
    rows = [
        *_cell_rows(
            family="family-a",
            campaign="campaign-a",
            cell="event-after-prefix",
            first_crossing=80,
            recovery_cycle=81,
        ),
        *_cell_rows(
            family="family-a",
            campaign="campaign-a",
            cell="right-censored",
        ),
        *_cell_rows(
            family="family-b",
            campaign="campaign-b",
            cell="event-before-prefix",
            first_crossing=45,
            recovery_cycle=50,
        ),
        *_cell_rows(
            family="family-b",
            campaign="campaign-b",
            cell="incomplete-prefix",
            missing_cycles=(25,),
        ),
    ]
    cycles = pd.DataFrame(rows)
    qrefs = (
        cycles.loc[
            :,
            [
                "source_family_id",
                "campaign_id",
                "snapshot_id",
                "physical_cell_id",
            ],
        ]
        .drop_duplicates()
        .assign(q_ref_ah=1.0, q_ref_rule_id="frozen-per-campaign-rule-v1")
        .reset_index(drop=True)
    )
    return cycles, qrefs


def test_l80_uses_first_recorded_crossing_and_preserves_censoring(
    canonical_tables: tuple[pd.DataFrame, pd.DataFrame],
) -> None:
    cycles, qrefs = canonical_tables

    labels = derive_l80_labels(cycles, qrefs)
    indexed = labels.set_index("physical_cell_id")

    assert indexed.loc["event-after-prefix", "l80_cycle"] == 80
    assert bool(indexed.loc["event-after-prefix", "event_observed"])
    assert not bool(indexed.loc["event-after-prefix", "is_right_censored"])
    assert pd.isna(indexed.loc["right-censored", "l80_cycle"])
    assert not bool(indexed.loc["right-censored", "event_observed"])
    assert bool(indexed.loc["right-censored", "is_right_censored"])
    assert indexed.loc["right-censored", "followup_cycle"] == 110


def test_landmark_separates_prefix_features_from_outcomes(
    canonical_tables: tuple[pd.DataFrame, pd.DataFrame],
) -> None:
    cycles, qrefs = canonical_tables
    labels = derive_l80_labels(cycles, qrefs)

    bundle = build_landmark_bundle(
        cycles, qrefs, labels, landmark_cycle=50
    )

    assert set(bundle.prefix_rows["physical_cell_id"]) == {
        "event-after-prefix",
        "right-censored",
    }
    assert bundle.prefix_rows["cycle_index"].max() == 50
    assert bundle.prefix_rows.groupby("physical_cell_id").size().eq(50).all()
    assert not {
        "l80_cycle",
        "followup_cycle",
        "event_observed",
        "is_right_censored",
        "time_to_event_or_censor",
    } & set(bundle.prefix_rows.columns)
    assert set(bundle.outcome_rows["physical_cell_id"]) == {
        "event-after-prefix",
        "right-censored",
    }
    assert bundle.qualification_summary == {
        "total_cells": 4,
        "complete_prefix_cells": 3,
        "incomplete_prefix_cells": 1,
        "early_l80_or_not_at_risk_cells": 1,
        "no_post_landmark_followup_cells": 0,
        "eligible_cells": 2,
        "eligible_observed_events": 1,
        "eligible_right_censored": 1,
    }


def test_future_capacity_changes_do_not_change_landmark_prefix(
    canonical_tables: tuple[pd.DataFrame, pd.DataFrame],
) -> None:
    cycles, qrefs = canonical_tables
    original = build_landmark_bundle(
        cycles,
        qrefs,
        derive_l80_labels(cycles, qrefs),
        landmark_cycle=50,
    )
    changed = cycles.copy()
    future = changed["cycle_index"] > 50
    changed.loc[
        future & changed["physical_cell_id"].eq("event-after-prefix"),
        "discharge_capacity_ah",
    ] = 0.95
    changed.loc[
        future & changed["physical_cell_id"].eq("right-censored"),
        "discharge_capacity_ah",
    ] = 0.70
    perturbed = build_landmark_bundle(
        changed,
        qrefs,
        derive_l80_labels(changed, qrefs),
        landmark_cycle=50,
    )

    pd.testing.assert_frame_equal(original.prefix_rows, perturbed.prefix_rows)
    assert not original.outcome_rows.equals(perturbed.outcome_rows)


def test_cycle_contract_rejects_outcome_side_channel(
    canonical_tables: tuple[pd.DataFrame, pd.DataFrame],
) -> None:
    cycles, _ = canonical_tables
    leaked = cycles.assign(cycle_life=110)

    with pytest.raises(EarlyCycleContractError, match="side-channel"):
        validate_early_cycle_rows(leaked)


def test_label_contract_rejects_event_censor_disagreement(
    canonical_tables: tuple[pd.DataFrame, pd.DataFrame],
) -> None:
    cycles, qrefs = canonical_tables
    labels = derive_l80_labels(cycles, qrefs)
    labels.loc[0, "is_right_censored"] = labels.loc[0, "event_observed"]

    with pytest.raises(EarlyCycleContractError, match="exact complements"):
        validate_l80_labels(labels)


def test_landmark_rejects_structurally_valid_but_tampered_l80(
    canonical_tables: tuple[pd.DataFrame, pd.DataFrame],
) -> None:
    cycles, qrefs = canonical_tables
    labels = derive_l80_labels(cycles, qrefs)
    event_row = labels["physical_cell_id"].eq("event-after-prefix")
    labels.loc[event_row, "l80_cycle"] = 90

    with pytest.raises(EarlyCycleContractError, match="does not match"):
        build_landmark_bundle(cycles, qrefs, labels, landmark_cycle=50)


def test_family_lodo_holds_out_all_campaigns_with_shared_ancestry() -> None:
    cells = pd.DataFrame(
        [
            ("matr", "matr-campaign-1", "m1"),
            ("matr", "matr-campaign-2", "m2"),
            ("hust", "hust-campaign", "h1"),
            ("uconn", "uconn-campaign", "u1"),
        ],
        columns=["source_family_id", "campaign_id", "physical_cell_id"],
    )

    split = family_lodo_split(
        cells,
        target_campaign_id="matr-campaign-1",
        validation_source_family_ids=("hust",),
    )
    split_cells = cells.assign(split=split)

    assert set(split_cells.loc[split == "test", "campaign_id"]) == {
        "matr-campaign-1",
        "matr-campaign-2",
    }
    assert split_cells.loc[split_cells["source_family_id"] == "hust", "split"].eq(
        "validation"
    ).all()
    assert split_cells.loc[split_cells["source_family_id"] == "uconn", "split"].eq(
        "train"
    ).all()
    summary = summarize_family_lodo(
        split_cells, target_campaign_id="matr-campaign-1"
    )
    assert summary.test_cells == 2
    assert summary.validation_cells == 1
    assert summary.train_cells == 1


def test_family_lodo_rejects_duplicate_physical_cell_aliases() -> None:
    rows = pd.DataFrame(
        [
            ("matr", "campaign-a", "same-cell", "test"),
            ("matr", "campaign-b", "same-cell", "test"),
            ("hust", "campaign-c", "other-cell", "train"),
        ],
        columns=[
            "source_family_id",
            "campaign_id",
            "physical_cell_id",
            "split",
        ],
    )

    with pytest.raises(EarlyCycleSplitError, match="duplicated across campaigns"):
        assert_family_lodo_isolation(rows)


def test_standardizer_is_fitted_on_source_training_rows_only() -> None:
    frame = pd.DataFrame(
        {
            "source_family_id": ["source", "source", "target", "target"],
            "physical_cell_id": ["s1", "s2", "t1", "t2"],
            "split": ["train", "train", "test", "test"],
            "feature_a": [1.0, 3.0, 1_000.0, 2_000.0],
            "feature_b": [10.0, 10.0, -5_000.0, 8_000.0],
        }
    )
    state = fit_training_standardizer(
        frame, feature_columns=("feature_a", "feature_b")
    )
    changed_target = frame.copy()
    changed_target.loc[changed_target["split"] == "test", "feature_a"] *= 1_000
    changed_state = fit_training_standardizer(
        changed_target, feature_columns=("feature_a", "feature_b")
    )

    assert state == changed_state
    assert state.location == (2.0, 10.0)
    assert state.scale == (1.0, 1.0)
    transformed = apply_training_standardizer(frame, state)
    np.testing.assert_allclose(
        transformed.loc[transformed["split"] == "train", "feature_a"],
        [-1.0, 1.0],
    )


def test_standardizer_rejects_tampered_serialized_state() -> None:
    frame = pd.DataFrame(
        {
            "source_family_id": ["source", "source"],
            "physical_cell_id": ["s1", "s2"],
            "split": ["train", "train"],
            "feature": [1.0, 2.0],
        }
    )
    state = fit_training_standardizer(frame, feature_columns=("feature",))
    tampered = replace(state, location=(999.0,))

    with pytest.raises(SourceTransformError, match="state hash"):
        apply_training_standardizer(frame, tampered)


def test_canonical_frame_hash_is_independent_of_row_order() -> None:
    frame = pd.DataFrame({"cell": ["b", "a"], "value": [2.0, 1.0]})
    original = canonical_frame_sha256(
        frame, columns=("cell", "value"), sort_by=("cell",)
    )
    reordered = canonical_frame_sha256(
        frame.iloc[::-1], columns=("cell", "value"), sort_by=("cell",)
    )

    assert original == reordered


class _SpyDirectPrefixReader:
    reader_id = "synthetic-spy-v1"
    snapshot_id = "snapshot-family-a"
    direct_read_capable = True

    def __init__(self) -> None:
        self.requested_landmarks: list[int] = []

    def read_prefix(self, landmark_cycle: int) -> pd.DataFrame:
        self.requested_landmarks.append(landmark_cycle)
        return pd.DataFrame(
            _cell_rows(
                family="family-a",
                campaign="campaign-a",
                cell=f"cell-p{landmark_cycle}",
                final_cycle=landmark_cycle,
            )
        )

    def read_all(self) -> pd.DataFrame:
        raise AssertionError("The common path must never request a full trajectory")


def test_direct_prefix_adapter_is_called_separately_for_p50_and_p100() -> None:
    reader = _SpyDirectPrefixReader()

    prefix_50, receipt_50 = read_prefix_with_receipt(
        reader, landmark_cycle=50
    )
    prefix_100, receipt_100 = read_prefix_with_receipt(
        reader, landmark_cycle=100
    )

    assert reader.requested_landmarks == [50, 100]
    assert prefix_50["cycle_index"].max() == 50
    assert prefix_100["cycle_index"].max() == 100
    assert receipt_50.row_count == 50
    assert receipt_100.row_count == 100
    assert receipt_50.content_sha256 != receipt_100.content_sha256


def test_direct_prefix_adapter_rejects_future_rows() -> None:
    class FutureLeakingReader(_SpyDirectPrefixReader):
        def read_prefix(self, landmark_cycle: int) -> pd.DataFrame:
            self.requested_landmarks.append(landmark_cycle)
            return pd.DataFrame(
                _cell_rows(
                    family="family-a",
                    campaign="campaign-a",
                    cell="leaking-cell",
                    final_cycle=landmark_cycle + 1,
                )
            )

    reader = FutureLeakingReader()

    with pytest.raises(EarlyCycleContractError, match="future cycle"):
        read_prefix_with_receipt(reader, landmark_cycle=50)


def _snapshot_manifest(root) -> dict[str, object]:
    return build_snapshot_manifest(
        root,
        campaign_id="synthetic-campaign",
        source_family_id="synthetic-family",
        snapshot_id="synthetic-snapshot-v1",
        source_uri="https://example.invalid/frozen-record",
        license_id="CC-BY-4.0",
        expected_files={
            "metadata/identity.csv": "identity_crosswalk",
            "raw/prefix.bin": "raw_cycle_measurements",
        },
    )


def test_snapshot_manifest_is_deterministic_and_verifiable(tmp_path) -> None:
    (tmp_path / "metadata").mkdir()
    (tmp_path / "raw").mkdir()
    (tmp_path / "metadata" / "identity.csv").write_bytes(b"cell_id\nA\n")
    (tmp_path / "raw" / "prefix.bin").write_bytes(b"synthetic-prefix")

    first = _snapshot_manifest(tmp_path)
    second = _snapshot_manifest(tmp_path)

    assert first == second
    assert first["file_count"] == 2
    assert first["assertions"]["semantic_content_parse_performed"] is False
    assert first["assertions"]["training_authorized_by_manifest"] is False
    verify_snapshot_manifest(tmp_path, first)


def test_snapshot_manifest_rejects_byte_tampering(tmp_path) -> None:
    (tmp_path / "metadata").mkdir()
    (tmp_path / "raw").mkdir()
    (tmp_path / "metadata" / "identity.csv").write_bytes(b"cell_id\nA\n")
    prefix = tmp_path / "raw" / "prefix.bin"
    prefix.write_bytes(b"synthetic-prefix")
    manifest = _snapshot_manifest(tmp_path)
    prefix.write_bytes(b"tampered-prefix")

    with pytest.raises(SnapshotManifestError, match="changed"):
        verify_snapshot_manifest(tmp_path, manifest)


def test_snapshot_manifest_rejects_unexpected_files(tmp_path) -> None:
    (tmp_path / "metadata").mkdir()
    (tmp_path / "raw").mkdir()
    (tmp_path / "metadata" / "identity.csv").write_bytes(b"cell_id\nA\n")
    (tmp_path / "raw" / "prefix.bin").write_bytes(b"synthetic-prefix")
    (tmp_path / "unregistered-labels.csv").write_bytes(b"outcome\n999\n")

    with pytest.raises(SnapshotManifestError, match="unexpected files"):
        _snapshot_manifest(tmp_path)


def test_snapshot_manifest_rejects_parent_traversal(tmp_path) -> None:
    with pytest.raises(SnapshotManifestError, match="Unsafe snapshot"):
        build_snapshot_manifest(
            tmp_path,
            campaign_id="campaign",
            source_family_id="family",
            snapshot_id="snapshot",
            source_uri="https://example.invalid/record",
            license_id="CC-BY-4.0",
            expected_files={"../outside.bin": "raw"},
        )
