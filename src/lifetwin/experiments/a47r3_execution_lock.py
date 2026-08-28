"""A47R3 preflight and paired-OOF contract helpers; no data runner."""

from __future__ import annotations

import hashlib
import math
from pathlib import Path
from typing import Mapping


class A47R3LockError(ValueError):
    pass


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_preflight_bindings(protocol: Mapping[str, object], *, protocol_path: Path, runner_path: Path, environment_path: Path) -> None:
    if protocol.get("execution", {}).get("execution_authorized") is not False:  # type: ignore[union-attr]
        raise A47R3LockError("A47R3 is not yet authorized for execution")
    for source, item in protocol["exact_input_bindings"].items():  # type: ignore[index]
        for path_key, hash_key in (("prefix_path", "prefix_sha256"), ("endpoint_path", "endpoint_sha256")):
            path = Path(str(item[path_key]))  # type: ignore[index]
            if not path.is_file() or sha256_file(path) != item[hash_key]:  # type: ignore[index]
                raise A47R3LockError(f"input drift for {source}.{path_key}")
    implementation = protocol.get("implementation_bindings")
    if not isinstance(implementation, Mapping):
        raise A47R3LockError("missing implementation bindings")
    expected = {
        runner_path: implementation.get("runner_sha256"),
        environment_path: implementation.get("environment_sha256"),
    }
    for path in (protocol_path, runner_path, environment_path):
        if not path.is_file():
            raise A47R3LockError(f"missing runtime binding: {path}")
    for path, expected_hash in expected.items():
        if not isinstance(expected_hash, str) or sha256_file(path) != expected_hash:
            raise A47R3LockError(f"runtime hash drift: {path}")


def paired_oof_delta(rows: list[Mapping[str, object]]) -> float:
    required = {"source_family_id", "anonymous_cell_key", "model_log_probability", "intercept_log_probability"}
    if not rows or any(not required.issubset(row) for row in rows):
        raise A47R3LockError("OOF rows are incomplete")
    values = []
    for row in rows:
        model = row["model_log_probability"]
        baseline = row["intercept_log_probability"]
        if not isinstance(model, (int, float)) or isinstance(model, bool) or not math.isfinite(float(model)):
            raise A47R3LockError("nonfinite model OOF value")
        if not isinstance(baseline, (int, float)) or isinstance(baseline, bool) or not math.isfinite(float(baseline)):
            raise A47R3LockError("nonfinite intercept OOF value")
        values.append(float(-model + baseline))
    return sum(values) / len(values)
