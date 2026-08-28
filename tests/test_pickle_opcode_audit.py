from __future__ import annotations

import io
import pickle

import pandas as pd
import pytest

from lifetwin.data.pickle_opcode_audit import (
    PickleOpcodeAuditError,
    audit_pickle_opcodes,
)


def test_opcode_audit_accepts_primitive_pickle_without_globals() -> None:
    payload = pickle.dumps({"cycle": [1, 2], "capacity": [1.1, 1.0]})

    audit = audit_pickle_opcodes(io.BytesIO(payload))

    assert audit.stop_opcode_count == 1
    assert audit.trailing_byte_count_at_least_one == 0
    assert audit.global_references == ()
    assert audit.persistent_reference_opcode_count == 0


def test_opcode_audit_resolves_pandas_stack_globals_without_loading() -> None:
    frame = pd.DataFrame({"cycle": [1, 2], "capacity": [1.1, 1.0]})
    payload = pickle.dumps({"data": frame}, protocol=pickle.HIGHEST_PROTOCOL)

    audit = audit_pickle_opcodes(io.BytesIO(payload))

    assert any(
        reference.module.startswith("pandas") and reference.name == "DataFrame"
        for reference in audit.global_references
    )
    assert audit.reduce_opcode_count > 0
    assert audit.trailing_byte_count_at_least_one == 0


def test_opcode_audit_reports_trailing_serialized_object() -> None:
    payload = pickle.dumps({"first": 1}) + pickle.dumps({"second": 2})

    audit = audit_pickle_opcodes(io.BytesIO(payload))

    assert audit.trailing_byte_count_at_least_one == 1


def test_opcode_audit_rejects_truncated_pickle() -> None:
    payload = pickle.dumps({"cycle": [1, 2]})[:-1]

    with pytest.raises(PickleOpcodeAuditError, match="malformed"):
        audit_pickle_opcodes(io.BytesIO(payload))
