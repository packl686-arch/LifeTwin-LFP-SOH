from __future__ import annotations

import csv
import json
from pathlib import Path
import zipfile

import pytest

from lifetwin.experiments import a64_tongji_custody_pairwise_score as a64


HEADER = (
    "time/s",
    "control/V/mA",
    "Ecell/V",
    "<I>/mA",
    "Q discharge/mA.h",
    "Q charge/mA.h",
    "control/V",
    "control/mA",
    "cycle number",
)


def _truth(
    cell: str,
    *,
    event: bool,
    l80: int | None,
    followup: int,
) -> a64.TruthRow:
    return a64.TruthRow(cell, "fixture", event, l80, followup)


def _member_bytes(*, event_cycle: int | None) -> bytes:
    rows = [list(HEADER)]
    for cycle in range(1, 106):
        capacity = 900.0
        if event_cycle is not None and cycle >= event_cycle:
            capacity = 790.0
        rows.append(
            [
                str(cycle),
                "0",
                "3.5",
                "-1000",
                str(capacity),
                "0",
                "0",
                "0",
                str(cycle),
            ]
        )
    output = []
    for row in rows:
        output.append(",".join(row))
    return ("\n".join(output) + "\n").encode("utf-8")


def test_pair_truth_contract_all_censoring_branches() -> None:
    early = _truth("tj_early", event=True, l80=120, followup=120)
    late = _truth("tj_late", event=True, l80=160, followup=160)
    tied = _truth("tj_tied", event=True, l80=120, followup=120)
    censor_after = _truth("tj_c1", event=False, l80=None, followup=140)
    censor_before = _truth("tj_c2", event=False, l80=None, followup=110)

    assert a64.pair_truth_label(early, late) == 0
    assert a64.pair_truth_label(late, early) == 1
    assert a64.pair_truth_label(early, tied) is None
    assert a64.pair_truth_label(early, censor_after) == 0
    assert a64.pair_truth_label(early, censor_before) is None
    assert a64.pair_truth_label(censor_after, early) == 1
    assert a64.pair_truth_label(censor_before, early) is None
    assert a64.pair_truth_label(censor_after, censor_before) is None


def test_truth_derivation_uses_frozen_raw_cycle_rule(tmp_path: Path) -> None:
    archive_path = tmp_path / "fixture.zip"
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("folder/cell_a.csv", _member_bytes(event_cycle=102))
        archive.writestr("folder/cell_b.csv", _member_bytes(event_cycle=None))
    cells = {"tj_a", "tj_b"}
    rows, qc = a64.derive_truth_rows(
        archive_paths={"fixture.zip": archive_path},
        archive_rules={
            "fixture.zip": {
                "stratum_id": "fixture_stratum",
                "q_ref_mah": 1000.0,
                "l80_threshold_mah": 800.0,
                "chemistry_domain": "fixture",
            }
        },
        expected_member_counts={"fixture.zip": 2},
        custody_map={
            "tj_a": "fixture_stratum:cell_a",
            "tj_b": "fixture_stratum:cell_b",
        },
        committed_cells=cells,
    )

    by_cell = {row.opaque_cell_id: row for row in rows}
    assert by_cell["tj_a"].event_observed is True
    assert by_cell["tj_a"].l80_cycle == 102
    assert by_cell["tj_b"].event_observed is False
    assert by_cell["tj_b"].followup_cycle == 105
    assert qc["event_count"] == 1
    assert qc["right_censored_count"] == 1
    assert qc["raw_identity_exported_to_workspace"] is False


def test_score_gate_uses_only_identifiable_pairs_and_is_deterministic() -> None:
    truth = [
        _truth(f"tj_{index:02d}", event=True, l80=101 + index, followup=101 + index)
        for index in range(12)
    ]
    committed = []
    ordinal = 0
    for first_index in range(len(truth)):
        for second_index in range(first_index + 1, len(truth)):
            first = truth[first_index]
            second = truth[second_index]
            if ordinal % 2:
                first, second = second, first
            label = int(first.l80_cycle > second.l80_cycle)  # type: ignore[operator]
            accepted = ordinal < 30
            correct_probability = 0.95 if label else 0.05
            probability = correct_probability if accepted else 1.0 - correct_probability
            committed.append(
                a64.CommittedPair(
                    first.opaque_cell_id,
                    second.opaque_cell_id,
                    probability,
                    accepted,
                )
            )
            ordinal += 1

    first_score = a64.score_commitment(committed, truth)
    second_score = a64.score_commitment(committed, truth)

    assert first_score == second_score
    assert first_score["advance_gate_passed"] is True
    assert first_score["truth_identifiable_pair_count"] == 66
    assert first_score["accepted_truth_identifiable_pair_count"] == 30
    assert first_score["selective_metrics"]["accuracy"] == 1.0
    assert first_score["selective_metrics"]["auc"] == 1.0
    serialized = json.dumps(first_score, sort_keys=True)
    assert "tj_" not in serialized
    assert "l80_cycle" not in serialized


def test_commitment_duplicate_and_nonboolean_fail_closed(tmp_path: Path) -> None:
    path = tmp_path / "pairs.jsonl"
    base = {
        "source_family_id": a64.TONGJI_SOURCE,
        "first_cell": "tj_a",
        "second_cell": "tj_b",
        "ensemble_probability_first_later": 0.7,
        "accepted_at_margin_0p10": True,
        "truth_label_accessed": False,
    }
    path.write_text(json.dumps(base) + "\n" + json.dumps(base) + "\n", encoding="utf-8")
    with pytest.raises(a64.A64ContractError, match="duplicate"):
        a64.load_committed_pairs(path, expected_pair_count=2, expected_accepted_count=2)

    base["accepted_at_margin_0p10"] = "true"
    path.write_text(json.dumps(base) + "\n", encoding="utf-8")
    with pytest.raises(a64.A64ContractError, match="JSON boolean"):
        a64.load_committed_pairs(path, expected_pair_count=1, expected_accepted_count=1)


def test_custody_map_hash_and_uniqueness_are_strict(tmp_path: Path) -> None:
    path = tmp_path / "map.csv"
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(a64.MAP_COLUMNS)
        writer.writerow(("tj_a", "stratum:a"))
    expected = a64.sha256_file(path)
    assert a64.load_custody_map(path, expected_sha256=expected) == {
        "tj_a": "stratum:a"
    }
    with path.open("a", encoding="utf-8", newline="") as stream:
        csv.writer(stream).writerow(("tj_b", "stratum:b"))
    with pytest.raises(a64.A64ContractError, match="hash changed"):
        a64.load_custody_map(path, expected_sha256=expected)
