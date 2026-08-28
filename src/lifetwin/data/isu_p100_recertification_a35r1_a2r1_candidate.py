"""ISU A2R1 forward wrapper bound to the post-MATR-A2 state.

Endpoint construction remains the frozen A35R1 adapter.  A2R1 changes only
the execution/state binding and uses the source-specific archive verifier in
the runner; it is not a model or comparability change.
"""

from __future__ import annotations

import hashlib

from lifetwin.data.isu_p100_recertification_a35r1_a2_candidate import (
    IsuDevelopmentInput,
    IsuRecertificationResult,
    _a1_recertify,
    _canonical,
)
from lifetwin.data.isu_p100_recertification_a35r1_candidate import SOURCE_FAMILY_ID


RUN_ID = "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2R1"
RUN_BASENAME = "isu35r1a2r1"


def derive_reproducible_pseudonym_key(
    *, protocol_chain_sha256: str, snapshot_manifest_sha256: str, inventory_sha256: str
) -> bytes:
    values = (protocol_chain_sha256, snapshot_manifest_sha256, inventory_sha256)
    if any(
        not isinstance(item, str)
        or len(item) != 64
        or any(char not in "0123456789abcdef" for char in item)
        for item in values
    ):
        raise ValueError("pseudonym inputs must be lowercase SHA-256 values")
    return hashlib.sha256(
        _canonical(
            {
                "domain": "lifetwin.isu.a35r1.a2r1.reproducible_pseudonym.v1",
                "run_id": RUN_ID,
                "source_family_id": SOURCE_FAMILY_ID,
                "protocol": protocol_chain_sha256,
                "snapshot": snapshot_manifest_sha256,
                "inventory": inventory_sha256,
            }
        )
    ).digest()


def recertify_isu_development_input(
    source: IsuDevelopmentInput, *, pseudonym_key: bytes
) -> IsuRecertificationResult:
    result = _a1_recertify(source, pseudonym_key=pseudonym_key)
    aggregate = dict(result.aggregate)
    aggregate["run_id"] = RUN_ID
    aggregate["schema_version"] = "lifetwin.isu_a35r1_a2r1.aggregate.v0.1"
    aggregate[
        "execution_repair_erratum"
    ] = "A1 failed before payload access; the superseded A2 candidate was never executed; A2R1 binds the post-MATR-A2 state and uses verify_archive_snapshot. Endpoint rules are unchanged."
    return IsuRecertificationResult(
        result.prefix_records,
        result.endpoint_records,
        result.endpoint_objects_by_cell,
        aggregate,
    )
