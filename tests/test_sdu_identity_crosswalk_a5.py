from __future__ import annotations

import io

from lifetwin.data.sdu_identity_crosswalk_a5 import read_sdu_first_row_identity
from lifetwin.data.sdu_interval_qualification_v2 import EXPECTED_HEADER


def test_identity_reader_selects_only_declared_identity_fields() -> None:
    values = ["0"] * len(EXPECTED_HEADER)
    values[EXPECTED_HEADER.index("Battery_ID")] = "9"
    values[EXPECTED_HEADER.index("Protocol_ID")] = "2"
    payload = (",".join(EXPECTED_HEADER) + "\n" + ",".join(values) + "\n").encode()
    battery_id, protocol_id = read_sdu_first_row_identity(io.BytesIO(payload))
    assert battery_id == 9
    assert protocol_id == "2"


def test_identity_reader_rejects_nonintegral_battery_id() -> None:
    values = ["0"] * len(EXPECTED_HEADER)
    values[EXPECTED_HEADER.index("Battery_ID")] = "9.5"
    values[EXPECTED_HEADER.index("Protocol_ID")] = "2"
    payload = (",".join(EXPECTED_HEADER) + "\n" + ",".join(values) + "\n").encode()
    try:
        read_sdu_first_row_identity(io.BytesIO(payload))
    except ValueError as exc:
        assert "integral" in str(exc)
    else:
        raise AssertionError("nonintegral Battery_ID was accepted")
