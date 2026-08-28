from __future__ import annotations

from pathlib import Path

import pytest

from scripts.audit_stanford_positional_prefix_suffix_firewall_a32 import (
    A31_OUTPUT_PARENT,
    _validate_a31_unexecuted,
)


def test_a32_requires_a31_run_id_to_remain_unexecuted(tmp_path: Path) -> None:
    result = _validate_a31_unexecuted(tmp_path)
    assert result["A31_run_id_executed"] is False
    assert result["A31_output_or_inprogress_match_count"] == 0


@pytest.mark.parametrize("suffix", ["", ".inprogress-1234"])
def test_a32_rejects_any_a31_output_or_inprogress_directory(
    suffix: str, tmp_path: Path
) -> None:
    parent = tmp_path / A31_OUTPUT_PARENT
    parent.mkdir(parents=True)
    (parent / f"stanford_prefix_suffix_firewall_interval_support_v2_1_a31_a1{suffix}").mkdir()
    with pytest.raises(RuntimeError, match="A31 output or in-progress"):
        _validate_a31_unexecuted(tmp_path)
