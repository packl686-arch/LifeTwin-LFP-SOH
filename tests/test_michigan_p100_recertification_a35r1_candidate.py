from __future__ import annotations

import csv
from dataclasses import replace
import json
from pathlib import Path

import pytest

from lifetwin.data.michigan_p100_recertification_a35r1_candidate import (
    EXPECTED_ITT_CELL_COUNT,
    EXPECTED_VARIANT_IDS,
    MichiganA35R1CandidateError,
    MichiganCellSeries,
    MichiganDevelopmentInput,
    assert_suffix_invariant_prefix,
    derive_reproducible_pseudonym_key,
    hmac_pseudonymous_cell_key,
    load_michigan_development_input,
    prefix_jsonl_bytes,
    recertify_michigan_development_input,
)
from lifetwin.data.multi_source_left_truncation import CapacityObservation


PSEUDONYM_KEY = derive_reproducible_pseudonym_key(
    effective_protocol_chain_sha256="a" * 64,
    capacity_input_sha256="b" * 64,
    cell_input_sha256="c" * 64,
)


def _observations(
    updates: dict[int, float] | None = None,
    *,
    last_coordinate: int = 102,
) -> tuple[CapacityObservation, ...]:
    values = {coordinate: 1.0 for coordinate in range(1, last_coordinate + 1)}
    values.update({101: 0.79, 102: 0.78})
    if updates:
        values.update(updates)
    return tuple(
        CapacityObservation(coordinate, capacity)
        for coordinate, capacity in sorted(values.items())
        if coordinate <= last_coordinate
    )


def _input(
    *,
    first_updates: dict[int, float] | None = None,
    first_last_coordinate: int = 102,
) -> MichiganDevelopmentInput:
    cells = []
    for index in range(EXPECTED_ITT_CELL_COUNT):
        cells.append(
            MichiganCellSeries(
                physical_cell_id=f"MICH-{index:03d}",
                observations=_observations(
                    first_updates if index == 0 else None,
                    last_coordinate=(first_last_coordinate if index == 0 else 102),
                ),
            )
        )
    return MichiganDevelopmentInput(cells=tuple(cells))


def _first_variants(source: MichiganDevelopmentInput):
    result = recertify_michigan_development_input(source, pseudonym_key=PSEUDONYM_KEY)
    key = hmac_pseudonymous_cell_key(PSEUDONYM_KEY, "MICH-000")
    return next(
        row
        for row in result.endpoint_objects_by_cell
        if next(iter(row.values())).anonymous_cell_key == key
    )


def test_full_40_cell_itt_four_variant_flow_and_dense_entry() -> None:
    result = recertify_michigan_development_input(_input(), pseudonym_key=PSEUDONYM_KEY)

    assert len(result.prefix_records) == 40
    assert len(result.endpoint_records) == 160
    assert result.aggregate["ITT_physical_cell_count"] == 40
    assert result.aggregate["endpoint_row_count"] == 160
    assert result.aggregate["analysis_eligible_comparable_family_increment"] == 0
    assert result.aggregate["model_ready_family_increment"] == 0
    assert result.aggregate["training_authorized"] is False
    assert set(result.aggregate["variant_flows"]) == set(EXPECTED_VARIANT_IDS)
    for flow in result.aggregate["variant_flows"].values():
        assert flow["total"] == 40
        assert sum(flow["terminal_reason_counts"].values()) == 40
        assert flow["terminal_reason_counts"]["at_risk"] == (
            flow["interval_event"] + flow["right_censored"]
        )
        assert flow["total_terminal_reason_equation_passed"] is True
        assert flow["at_risk_event_censor_equation_passed"] is True
        assert flow["stage_denominators_nonincreasing"] is True
    for row in result.endpoint_records:
        if row["at_risk"]:
            assert row["entry_mode"] == "exact_p100_entry"
            assert row["entry_absolute_coordinate"] == 100
            assert row["entry_remaining_coordinate"] == 0
            assert row["left_risk_confirmation_anchor_coordinate"] == 100
            assert row["right_risk_confirmation_anchor_coordinate"] == 100


def test_hmac_identity_is_stable_across_variants_and_plain_ids_are_absent() -> None:
    source = _input()
    result = recertify_michigan_development_input(source, pseudonym_key=PSEUDONYM_KEY)
    serialized = json.dumps(
        {
            "prefix": result.prefix_records,
            "endpoint": result.endpoint_records,
            "aggregate": result.aggregate,
        },
        sort_keys=True,
    )

    assert all(cell.physical_cell_id not in serialized for cell in source.cells)
    grouped: dict[str, set[str]] = {}
    for row in result.endpoint_records:
        grouped.setdefault(row["anonymous_cell_key"], set()).add(
            row["endpoint_variant_id"]
        )
    assert len(grouped) == 40
    assert all(variants == set(EXPECTED_VARIANT_IDS) for variants in grouped.values())
    assert hmac_pseudonymous_cell_key(PSEUDONYM_KEY, "MICH-000") in grouped
    assert hmac_pseudonymous_cell_key(b"x" * 32, "MICH-000") not in grouped


def test_public_domain_pseudonym_derivation_is_byte_reproducible_not_anonymous() -> (
    None
):
    first = derive_reproducible_pseudonym_key(
        effective_protocol_chain_sha256="a" * 64,
        capacity_input_sha256="b" * 64,
        cell_input_sha256="c" * 64,
    )
    second = derive_reproducible_pseudonym_key(
        effective_protocol_chain_sha256="a" * 64,
        capacity_input_sha256="b" * 64,
        cell_input_sha256="c" * 64,
    )
    changed = derive_reproducible_pseudonym_key(
        effective_protocol_chain_sha256="a" * 64,
        capacity_input_sha256="b" * 64,
        cell_input_sha256="d" * 64,
    )
    first_result = recertify_michigan_development_input(_input(), pseudonym_key=first)
    second_result = recertify_michigan_development_input(_input(), pseudonym_key=second)

    assert first == second
    assert first != changed
    assert prefix_jsonl_bytes(first_result.prefix_records) == prefix_jsonl_bytes(
        second_result.prefix_records
    )
    assert first_result.endpoint_records == second_result.endpoint_records
    assert first_result.aggregate["pseudonymous_not_privacy_anonymous"] is True
    assert (
        first_result.aggregate[
            "pseudonymous_row_keys_byte_reproducible_from_bound_public_inputs"
        ]
        is True
    )


@pytest.mark.parametrize("bad_hash", ["A" * 64, "0" * 63, "g" * 64, ""])
def test_pseudonym_derivation_hash_attack_fails_closed(bad_hash: str) -> None:
    with pytest.raises(MichiganA35R1CandidateError, match="lowercase SHA-256"):
        derive_reproducible_pseudonym_key(
            effective_protocol_chain_sha256=bad_hash,
            capacity_input_sha256="b" * 64,
            cell_input_sha256="c" * 64,
        )


@pytest.mark.parametrize("salt", [b"", b"x" * 31, b"x" * 33])
def test_hmac_pseudonym_key_is_exactly_32_bytes(salt: bytes) -> None:
    with pytest.raises(MichiganA35R1CandidateError, match="exactly 32 bytes"):
        hmac_pseudonymous_cell_key(salt, "MICH-000")


def test_prefix_exports_only_positions_at_or_before_p100_and_no_endpoint_keys() -> None:
    result = recertify_michigan_development_input(_input(), pseudonym_key=PSEUDONYM_KEY)
    forbidden = {
        "terminal_reason",
        "event_observed",
        "censor_type",
        "right_censor_bound",
        "entry_mode",
    }
    for record in result.prefix_records:
        assert forbidden.isdisjoint(record)
        assert max(item["coordinate"] for item in record["prefix_observations"]) == 100
        assert all(item["coordinate"] <= 100 for item in record["prefix_observations"])


def test_suffix_event_recovery_and_truncation_cannot_change_prefix_bytes() -> None:
    baseline = _input()
    changed_event = _input(first_updates={101: 0.95, 102: 0.79})
    changed_recovery = _input(first_updates={101: 0.79, 102: 0.95})
    truncated = _input(first_updates={101: 0.95}, first_last_coordinate=101)

    for changed in (changed_event, changed_recovery, truncated):
        assert_suffix_invariant_prefix(baseline, changed, pseudonym_key=PSEUDONYM_KEY)
        before = recertify_michigan_development_input(
            baseline, pseudonym_key=PSEUDONYM_KEY
        )
        after = recertify_michigan_development_input(
            changed, pseudonym_key=PSEUDONYM_KEY
        )
        assert prefix_jsonl_bytes(before.prefix_records) == prefix_jsonl_bytes(
            after.prefix_records
        )


def test_pre_p100_crossing_then_recovery_is_excluded_without_deleting_cell() -> None:
    variants = _first_variants(_input(first_updates={50: 0.79, 51: 1.0}))

    assert variants["primary_80"].terminal_reason == "crossing_before_p100"
    assert variants["primary_80"].first_raw_crossing_recovery_observed is True
    assert variants["persistence_80"].terminal_reason == "at_risk"


def test_p100_crossing_p101_event_and_right_censor_are_distinct() -> None:
    at_p100 = _first_variants(_input(first_updates={100: 0.80}))
    at_p101 = _first_variants(_input(first_updates={100: 0.90, 101: 0.79}))
    censored = _first_variants(_input(first_updates={101: 0.90, 102: 0.89}))

    assert at_p100["primary_80"].terminal_reason == "crossing_at_p100"
    assert at_p101["primary_80"].terminal_reason == "at_risk"
    assert at_p101["primary_80"].event_observed is True
    assert at_p101["primary_80"].left_bound_coordinate == 100
    assert at_p101["primary_80"].right_bound_coordinate == 101
    assert censored["primary_80"].terminal_reason == "at_risk"
    assert censored["primary_80"].event_observed is False
    assert censored["primary_80"].right_censor_bound == 102


def test_79_80_81_and_persistence_have_independent_risk_sets() -> None:
    variants = _first_variants(
        _input(
            first_updates={
                100: 0.805,
                101: 0.795,
                102: 0.795,
            }
        )
    )

    assert variants["threshold_81"].terminal_reason == "crossing_at_p100"
    assert variants["primary_80"].terminal_reason == "at_risk"
    assert variants["primary_80"].right_bound_coordinate == 101
    assert variants["persistence_80"].terminal_reason == "at_risk"
    assert variants["persistence_80"].right_bound_coordinate == 101
    assert variants["persistence_80"].first_variant_event_confirmation_coordinate == 102
    assert variants["threshold_79"].terminal_reason == "at_risk"
    assert variants["threshold_79"].event_observed is False


def test_missing_prefix_member_is_retained_as_one_terminal_row_per_variant() -> None:
    source = _input()
    first = source.cells[0]
    missing = replace(
        first,
        observations=tuple(
            item for item in first.observations if item.coordinate != 77
        ),
    )
    changed = MichiganDevelopmentInput(cells=(missing, *source.cells[1:]))
    result = recertify_michigan_development_input(changed, pseudonym_key=PSEUDONYM_KEY)
    key = hmac_pseudonymous_cell_key(PSEUDONYM_KEY, first.physical_cell_id)
    rows = [row for row in result.endpoint_records if row["anonymous_cell_key"] == key]

    assert len(rows) == 4
    assert {row["terminal_reason"] for row in rows} == {"prefix_incomplete"}
    assert all(
        flow["total"] == 40 for flow in result.aggregate["variant_flows"].values()
    )


def test_population_count_and_duplicate_identity_attacks_fail_closed() -> None:
    source = _input()
    with pytest.raises(MichiganA35R1CandidateError, match="all 40"):
        recertify_michigan_development_input(
            MichiganDevelopmentInput(cells=source.cells[:-1]),
            pseudonym_key=PSEUDONYM_KEY,
        )
    duplicate = MichiganDevelopmentInput(cells=(*source.cells[:-1], source.cells[0]))
    with pytest.raises(MichiganA35R1CandidateError, match="duplicated"):
        recertify_michigan_development_input(duplicate, pseudonym_key=PSEUDONYM_KEY)


@pytest.mark.parametrize(
    "bad_observation",
    [
        CapacityObservation(True, 1.0),
        CapacityObservation(0, 1.0),
        CapacityObservation(101, float("nan")),
        CapacityObservation(101, -1.0),
    ],
)
def test_direct_invalid_observation_attack_fails_closed(
    bad_observation: CapacityObservation,
) -> None:
    source = _input()
    first = source.cells[0]
    attacked = replace(first, observations=(*first.observations, bad_observation))
    changed = MichiganDevelopmentInput(cells=(attacked, *source.cells[1:]))

    with pytest.raises(MichiganA35R1CandidateError, match="valid coordinates"):
        recertify_michigan_development_input(changed, pseudonym_key=PSEUDONYM_KEY)


def _write_fixture_csvs(
    root: Path,
    *,
    suffix_capacity_for_first: str = "0.79",
) -> tuple[Path, Path]:
    cell_path = root / "cells.csv"
    capacity_path = root / "capacity.csv"
    with cell_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["cell_id", "campaign_id"])
        writer.writeheader()
        for index in range(40):
            writer.writerow({"cell_id": f"MICH-{index:03d}", "campaign_id": "dev"})
    fields = [
        "cell_id",
        "stored_cycle_number",
        "capacity_eligible",
        "capacity_reason",
        "published_capacity_ah",
        "sample_count",
    ]
    with capacity_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for index in range(40):
            for coordinate in range(1, 103):
                capacity: str | float = 1.0
                if coordinate == 101:
                    capacity = suffix_capacity_for_first if index == 0 else 0.79
                elif coordinate == 102:
                    capacity = 0.78
                writer.writerow(
                    {
                        "cell_id": f"MICH-{index:03d}",
                        "stored_cycle_number": coordinate,
                        "capacity_eligible": "true",
                        "capacity_reason": "qualified",
                        "published_capacity_ah": capacity,
                        "sample_count": 2,
                    }
                )
    return capacity_path, cell_path


def _read_capacity_fixture(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        assert reader.fieldnames is not None
        return list(reader.fieldnames), list(reader)


def _rewrite_capacity_fixture(
    path: Path, fields: list[str], rows: list[dict[str, str]]
) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


@pytest.mark.parametrize("bad_suffix", ["NaN", "-1", "not-a-number"])
def test_suffix_numeric_qc_failure_changes_endpoint_not_prefix(
    tmp_path: Path, bad_suffix: str
) -> None:
    before_dir = tmp_path / "before"
    after_dir = tmp_path / "after"
    before_dir.mkdir()
    after_dir.mkdir()
    before_capacity, before_cells = _write_fixture_csvs(before_dir)
    after_capacity, after_cells = _write_fixture_csvs(
        after_dir, suffix_capacity_for_first=bad_suffix
    )
    before = load_michigan_development_input(before_capacity, before_cells)
    after = load_michigan_development_input(after_capacity, after_cells)
    before_result = recertify_michigan_development_input(
        before, pseudonym_key=PSEUDONYM_KEY
    )
    after_result = recertify_michigan_development_input(
        after, pseudonym_key=PSEUDONYM_KEY
    )

    assert prefix_jsonl_bytes(before_result.prefix_records) == prefix_jsonl_bytes(
        after_result.prefix_records
    )
    key = hmac_pseudonymous_cell_key(PSEUDONYM_KEY, "MICH-000")
    changed_rows = [
        row for row in after_result.endpoint_records if row["anonymous_cell_key"] == key
    ]
    assert {row["terminal_reason"] for row in changed_rows} == {"semantic_QC_fail"}


def test_suffix_capacity_eligible_failure_does_not_change_prefix(
    tmp_path: Path,
) -> None:
    before_dir = tmp_path / "before"
    after_dir = tmp_path / "after"
    before_dir.mkdir()
    after_dir.mkdir()
    before_capacity, before_cells = _write_fixture_csvs(before_dir)
    after_capacity, after_cells = _write_fixture_csvs(after_dir)
    fields, rows = _read_capacity_fixture(after_capacity)
    target = next(
        row
        for row in rows
        if row["cell_id"] == "MICH-000" and row["stored_cycle_number"] == "101"
    )
    target["capacity_eligible"] = "not-a-boolean"
    _rewrite_capacity_fixture(after_capacity, fields, rows)
    before = load_michigan_development_input(before_capacity, before_cells)
    after = load_michigan_development_input(after_capacity, after_cells)
    before_result = recertify_michigan_development_input(
        before, pseudonym_key=PSEUDONYM_KEY
    )
    after_result = recertify_michigan_development_input(
        after, pseudonym_key=PSEUDONYM_KEY
    )

    assert prefix_jsonl_bytes(before_result.prefix_records) == prefix_jsonl_bytes(
        after_result.prefix_records
    )
    key = hmac_pseudonymous_cell_key(PSEUDONYM_KEY, "MICH-000")
    changed_rows = [
        row for row in after_result.endpoint_records if row["anonymous_cell_key"] == key
    ]
    assert {row["terminal_reason"] for row in changed_rows} == {"semantic_QC_fail"}


def test_suffix_duplicate_does_not_change_prefix(tmp_path: Path) -> None:
    before_dir = tmp_path / "before"
    after_dir = tmp_path / "after"
    before_dir.mkdir()
    after_dir.mkdir()
    before_capacity, before_cells = _write_fixture_csvs(before_dir)
    after_capacity, after_cells = _write_fixture_csvs(after_dir)
    fields, rows = _read_capacity_fixture(after_capacity)
    duplicate = dict(
        next(
            row
            for row in rows
            if row["cell_id"] == "MICH-000" and row["stored_cycle_number"] == "101"
        )
    )
    rows.append(duplicate)
    _rewrite_capacity_fixture(after_capacity, fields, rows)
    before = load_michigan_development_input(before_capacity, before_cells)
    after = load_michigan_development_input(after_capacity, after_cells)
    before_result = recertify_michigan_development_input(
        before, pseudonym_key=PSEUDONYM_KEY
    )
    after_result = recertify_michigan_development_input(
        after, pseudonym_key=PSEUDONYM_KEY
    )

    assert prefix_jsonl_bytes(before_result.prefix_records) == prefix_jsonl_bytes(
        after_result.prefix_records
    )
    key = hmac_pseudonymous_cell_key(PSEUDONYM_KEY, "MICH-000")
    changed_rows = [
        row for row in after_result.endpoint_records if row["anonymous_cell_key"] == key
    ]
    assert {row["terminal_reason"] for row in changed_rows} == {"semantic_QC_fail"}


def test_suffix_noneligible_row_is_ignored_without_changing_prefix(
    tmp_path: Path,
) -> None:
    before_dir = tmp_path / "before"
    after_dir = tmp_path / "after"
    before_dir.mkdir()
    after_dir.mkdir()
    before_capacity, before_cells = _write_fixture_csvs(before_dir)
    after_capacity, after_cells = _write_fixture_csvs(after_dir)
    fields, rows = _read_capacity_fixture(after_capacity)
    rows.append(
        {
            "cell_id": "MICH-000",
            "stored_cycle_number": "103",
            "capacity_eligible": "false",
            "capacity_reason": "fewer_than_minimum_samples",
            "published_capacity_ah": "NaN",
            "sample_count": "0",
        }
    )
    _rewrite_capacity_fixture(after_capacity, fields, rows)
    before = load_michigan_development_input(before_capacity, before_cells)
    after = load_michigan_development_input(after_capacity, after_cells)
    before_result = recertify_michigan_development_input(
        before, pseudonym_key=PSEUDONYM_KEY
    )
    after_result = recertify_michigan_development_input(
        after, pseudonym_key=PSEUDONYM_KEY
    )

    assert prefix_jsonl_bytes(before_result.prefix_records) == prefix_jsonl_bytes(
        after_result.prefix_records
    )
    assert before_result.endpoint_records == after_result.endpoint_records
    audit = after_result.aggregate["inspection_process_diagnostics"][
        "capacity_row_reason_and_position_audit"
    ]
    suffix = audit["domain_counts"]["suffix_positions_greater_than_100"]
    assert suffix["producer_reason_counts"]["fewer_than_minimum_samples"] == 1
    assert suffix["noneligible_or_invalid_position_counts"]["103"] == 1
    assert audit["total_recorded_capacity_rows"] == sum(
        domain["recorded_row_count"] for domain in audit["domain_counts"].values()
    )
    assert audit["planned_inspection_schedule_provenance"] == "not_established"
    assert audit["missing_planned_visit_vs_early_termination_identifiable"] is False


def test_unknown_suffix_reason_is_explicit_and_forces_scientific_gate_failure(
    tmp_path: Path,
) -> None:
    before_dir = tmp_path / "before"
    after_dir = tmp_path / "after"
    before_dir.mkdir()
    after_dir.mkdir()
    before_capacity, before_cells = _write_fixture_csvs(before_dir)
    after_capacity, after_cells = _write_fixture_csvs(after_dir)
    fields, rows = _read_capacity_fixture(after_capacity)
    rows.append(
        {
            "cell_id": "MICH-000",
            "stored_cycle_number": "103",
            "capacity_eligible": "false",
            "capacity_reason": "unknown_free_text_must_not_be_exported",
            "published_capacity_ah": "",
            "sample_count": "",
        }
    )
    _rewrite_capacity_fixture(after_capacity, fields, rows)
    before = recertify_michigan_development_input(
        load_michigan_development_input(before_capacity, before_cells),
        pseudonym_key=PSEUDONYM_KEY,
    )
    after = recertify_michigan_development_input(
        load_michigan_development_input(after_capacity, after_cells),
        pseudonym_key=PSEUDONYM_KEY,
    )

    assert prefix_jsonl_bytes(before.prefix_records) == prefix_jsonl_bytes(
        after.prefix_records
    )
    primary = after.aggregate["primary_support_gate"]
    assert primary["unknown_or_malformed_capacity_reason_rows"] == 1
    assert primary["scientific_support_gate_status"] == "failed_support_gate"
    serialized = json.dumps(after.aggregate, sort_keys=True)
    assert "unknown_free_text_must_not_be_exported" not in serialized


def test_eligible_reason_mismatch_is_not_silently_treated_as_noneligible(
    tmp_path: Path,
) -> None:
    capacity, cells = _write_fixture_csvs(tmp_path)
    fields, rows = _read_capacity_fixture(capacity)
    target = next(
        row
        for row in rows
        if row["cell_id"] == "MICH-000" and row["stored_cycle_number"] == "101"
    )
    target["capacity_eligible"] = "false"
    target["capacity_reason"] = "qualified"
    _rewrite_capacity_fixture(capacity, fields, rows)
    result = recertify_michigan_development_input(
        load_michigan_development_input(capacity, cells),
        pseudonym_key=PSEUDONYM_KEY,
    )
    suffix = result.aggregate["inspection_process_diagnostics"][
        "capacity_row_reason_and_position_audit"
    ]["domain_counts"]["suffix_positions_greater_than_100"]
    assert (
        suffix["row_classification_counts"]["capacity_eligible_reason_inconsistent"]
        == 1
    )
    assert suffix["metadata_contract_failure_row_count"] == 1
    assert (
        result.aggregate["primary_support_gate"]["scientific_support_gate_status"]
        == "failed_support_gate"
    )


def test_unparseable_coordinate_fails_whole_load_before_prefix_output(
    tmp_path: Path,
) -> None:
    capacity, cells = _write_fixture_csvs(tmp_path)
    fields, rows = _read_capacity_fixture(capacity)
    rows.append(
        {
            "cell_id": "MICH-000",
            "stored_cycle_number": "not-routable",
            "capacity_eligible": "true",
            "capacity_reason": "qualified",
            "published_capacity_ah": "0.9",
            "sample_count": "2",
        }
    )
    _rewrite_capacity_fixture(capacity, fields, rows)

    with pytest.raises(MichiganA35R1CandidateError, match="complete run before output"):
        load_michigan_development_input(capacity, cells)


def test_prefix_record_endpoint_field_injection_fails_closed() -> None:
    result = recertify_michigan_development_input(_input(), pseudonym_key=PSEUDONYM_KEY)
    attacked = dict(result.prefix_records[0])
    attacked["event_observed"] = False
    with pytest.raises(MichiganA35R1CandidateError, match="endpoint"):
        prefix_jsonl_bytes((attacked,))
