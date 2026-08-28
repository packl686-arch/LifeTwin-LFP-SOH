from __future__ import annotations

import json
from pathlib import Path

import pytest

from lifetwin.experiments import a74_attribution_ablation as a74


def test_completed_A74_payload_recomputes_exactly() -> None:
    root = Path(__file__).resolve().parents[1]
    from scripts.validate_a74_attribution_ablation import validate

    result = validate(
        root,
        root
        / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A74_ATTRIBUTION_ABLATION_20260828.json",
        root / "research/early_cycle_shift/q1_v2_outputs/a74_attribution_ablation_a1",
    )
    assert result["validation_status"] == "passed"
    assert result["machine_readable_conclusion"] == (
        "no_clear_general_holdout_value_add_over_direct_pos5"
    )
    assert result["RWTH_fixed_margin_same_pair_count"] == 603
    assert result["RWTH_primary_minus_direct_accuracy"] == 0.0


def test_manifest_tamper_fails_closed(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    source = root / "research/early_cycle_shift/q1_v2_outputs/a74_attribution_ablation_a1"
    copied = tmp_path / "a74"
    copied.mkdir()
    for path in source.iterdir():
        (copied / path.name).write_bytes(path.read_bytes())
    aggregate = copied / "attribution_ablation.json"
    aggregate.write_text(aggregate.read_text(encoding="utf-8") + " ", encoding="utf-8")
    from scripts.validate_a74_attribution_ablation import validate

    with pytest.raises(a74.A74ContractError, match="size mismatch|hash mismatch"):
        validate(
            root,
            root
            / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A74_ATTRIBUTION_ABLATION_20260828.json",
            copied,
        )


def test_machine_result_has_no_exported_pair_identities() -> None:
    root = Path(__file__).resolve().parents[1]
    output = root / "research/early_cycle_shift/q1_v2_outputs/a74_attribution_ablation_a1"
    for name in (
        "same_pair_metrics.jsonl",
        "margin_sensitivity.jsonl",
        "pair_difficulty_metrics.jsonl",
    ):
        for line in (output / name).read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            assert "first_cell" not in row
            assert "second_cell" not in row

