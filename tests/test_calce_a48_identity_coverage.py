from __future__ import annotations

import pytest

from lifetwin.experiments.calce_a48_identity_coverage import _identity_from_name


def test_calce_identity_token_is_fixed_to_filename_prefix() -> None:
    assert _identity_from_name("A1-007-OCV0-20120618.xlsx") == "A1-007"
    assert _identity_from_name("A1-008-DST-US06-FUDS-20-20120817.xlsx") == "A1-008"
    with pytest.raises(ValueError):
        _identity_from_name("unknown-cell.xlsx")
