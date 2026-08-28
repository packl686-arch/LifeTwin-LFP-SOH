from __future__ import annotations

import pytest

from lifetwin.experiments.calce_a48r1_identity_coverage import _identity_from_name


def test_calce_r1_identity_rule_and_temp_lock_boundary() -> None:
    assert _identity_from_name("A1-007-OCV0-20120618.xlsx") == "A1-007"
    assert _identity_from_name("A1-008-DST-US06-FUDS-20-20120817.xlsx") == "A1-008"
    with pytest.raises(ValueError):
        _identity_from_name("~$A1-007-DST-US06-FUDS-0-20120813.xlsx")
