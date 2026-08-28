"""A2 execution-repair wrapper for the ISU A35R1 adapter.

The only change from A1 is the runner's archive-verification call.  Endpoint
and prefix rules are imported unchanged; A1's execution failure remains
immutable and is never relabelled as a scientific result.
"""

from __future__ import annotations

import hashlib
import json

from lifetwin.data.isu_p100_recertification_a35r1_candidate import *  # noqa: F401,F403
from lifetwin.data.isu_p100_recertification_a35r1_candidate import (
    IsuDevelopmentInput,
    IsuRecertificationResult,
    _pseudonym,
    _canonical,
    recertify_isu_development_input as _a1_recertify,
)


RUN_ID = "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2"
RUN_BASENAME = "isu35r1a2"


def derive_reproducible_pseudonym_key(*, protocol_chain_sha256: str, snapshot_manifest_sha256: str, inventory_sha256: str) -> bytes:
    values = (protocol_chain_sha256, snapshot_manifest_sha256, inventory_sha256)
    if any(not isinstance(item, str) or len(item) != 64 or any(char not in "0123456789abcdef" for char in item) for item in values):
        raise IsuA35R1CandidateError("pseudonym inputs must be lowercase SHA-256 values")
    return hashlib.sha256(_canonical({"domain": "lifetwin.isu.a35r1.reproducible_pseudonym.v1", "run_id": RUN_ID, "source_family_id": SOURCE_FAMILY_ID, "protocol": protocol_chain_sha256, "snapshot": snapshot_manifest_sha256, "inventory": inventory_sha256})).digest()


def recertify_isu_development_input(source: IsuDevelopmentInput, *, pseudonym_key: bytes) -> IsuRecertificationResult:
    result = _a1_recertify(source, pseudonym_key=pseudonym_key)
    aggregate = dict(result.aggregate)
    aggregate["run_id"] = RUN_ID
    aggregate["schema_version"] = "lifetwin.isu_a35r1_a2.aggregate.v0.1"
    aggregate["execution_repair_erratum"] = "A1 failed before payload access because the wrong snapshot verifier was called; A2 uses the frozen ISU archive verifier; endpoint rules unchanged."
    return IsuRecertificationResult(result.prefix_records, result.endpoint_records, result.endpoint_objects_by_cell, aggregate)

