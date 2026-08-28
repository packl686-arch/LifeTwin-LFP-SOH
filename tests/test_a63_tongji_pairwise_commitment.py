from __future__ import annotations

import csv
from pathlib import Path

import pytest

from lifetwin.experiments import a63_tongji_pairwise_commitment as a63
from lifetwin.experiments.a59_trajectory_source_within_efficacy import Row


def _write_prefix(path: Path, *, cells: int = 3, suffix_shift: float = 0.0) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=a63.PREFIX_COLUMNS)
        writer.writeheader()
        for cell_index in range(cells):
            for cycle in range(1, 101):
                capacity = 1.0 - cell_index / 100.0 - cycle / 10000.0
                if cycle > 10:
                    capacity += suffix_shift
                writer.writerow(
                    {
                        "opaque_cell_id": f"OPAQUE_{cell_index:02d}",
                        "cycle_index": cycle,
                        "prefix_p": 100,
                        "discharge_capacity_ah": capacity,
                        "q_ref_ah": 1.0,
                        "soh": capacity,
                        "chemistry_domain": "fixture",
                    }
                )


def _development_rows(source: str) -> list[Row]:
    rows = []
    for index in range(1, 10):
        signal = index / 10.0
        early = (signal, signal - 0.01, signal / 100.0, signal - 0.005, 10.0)
        trajectory = (signal, signal, signal, signal / 100.0, signal / 200.0)
        rows.append(
            Row(
                source,
                f"{source}-{index:02d}",
                early,
                trajectory,
                0.0,
                float(index * 2),
                float(index * 2) + 0.25,
                None,
                True,
            )
        )
    return rows


def test_tongji_loader_is_exact_and_suffix_invariant(tmp_path: Path) -> None:
    first_path = tmp_path / "first.csv"
    second_path = tmp_path / "second.csv"
    _write_prefix(first_path)
    _write_prefix(second_path, suffix_shift=-0.05)

    first, first_qc = a63.load_tongji_prefix(
        first_path, expected_rows=300, expected_cells=3
    )
    second, second_qc = a63.load_tongji_prefix(
        second_path, expected_rows=300, expected_cells=3
    )

    assert first == second
    assert first_qc == second_qc
    assert a63.feature_matrix_digest(first) == a63.feature_matrix_digest(second)


def test_tongji_soh_mismatch_fails_closed(tmp_path: Path) -> None:
    path = tmp_path / "bad.csv"
    _write_prefix(path, cells=1)
    rows = path.read_text(encoding="utf-8").splitlines()
    fields = rows[1].split(",")
    fields[5] = "0.1"
    rows[1] = ",".join(fields)
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")

    with pytest.raises(ValueError, match="SOH does not match"):
        a63.load_tongji_prefix(path, expected_rows=100, expected_cells=1)


def test_commitment_contains_every_pair_and_no_truth(tmp_path: Path) -> None:
    path = tmp_path / "prefix.csv"
    _write_prefix(path)
    prefixes, _ = a63.load_tongji_prefix(
        path, expected_rows=300, expected_cells=3
    )
    development = {
        source: _development_rows(source) for source in ("A", "B", "C")
    }
    model_records, experts = a63.fit_final_experts(development)
    summary, cell_rows, pair_rows = a63.create_commitment(prefixes, experts)

    assert len(model_records) == 3
    assert len(cell_rows) == 3
    assert len(pair_rows) == 3
    assert summary["all_unordered_pair_count"] == 3
    assert all(row["truth_label_accessed"] is False for row in pair_rows)
    assert all("label_first_later" not in row for row in pair_rows)


def test_target_pair_orientation_is_deterministic(tmp_path: Path) -> None:
    path = tmp_path / "prefix.csv"
    _write_prefix(path)
    prefixes, _ = a63.load_tongji_prefix(
        path, expected_rows=300, expected_cells=3
    )

    assert a63.target_pairs(prefixes) == a63.target_pairs(list(reversed(prefixes)))
