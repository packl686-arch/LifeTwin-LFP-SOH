from __future__ import annotations

import hashlib
from importlib import metadata, util
import json
from pathlib import Path
import platform
import sys

from lifetwin.data.integrity import canonical_json_sha256


ENVIRONMENT_LOCK_SCHEMA_VERSION = "lifetwin.early_cycle_environment_lock.v0.1"


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_frozen_environment(
    lock_file: str | Path,
    *,
    repository_root: str | Path,
) -> dict[str, object]:
    """Validate a local environment lock without authorizing model execution."""
    issues: list[str] = []
    path = Path(lock_file)
    root = Path(repository_root)
    try:
        lock = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError) as exc:
        return {
            "status": "invalid",
            "machine_environment_valid": False,
            "issues": [str(exc)],
            "training_authorized_by_validation": False,
        }
    payload = dict(lock)
    content_hash = payload.pop("environment_lock_content_sha256", None)
    if canonical_json_sha256(payload) != content_hash:
        issues.append("environment lock content hash changed")
    if lock.get("schema_version") != ENVIRONMENT_LOCK_SCHEMA_VERSION:
        issues.append("environment lock schema changed")
    runtime = lock.get("runtime", {})
    observed_runtime = {
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
    }
    for field, observed in observed_runtime.items():
        if runtime.get(field) != observed:
            issues.append(f"runtime changed: {field}")
    expected_packages = lock.get("installed_distribution_versions", {})
    if not isinstance(expected_packages, dict):
        issues.append("installed distribution inventory is invalid")
    else:
        for distribution, expected in sorted(expected_packages.items()):
            try:
                observed = metadata.version(distribution)
            except metadata.PackageNotFoundError:
                issues.append(f"required distribution is missing: {distribution}")
                continue
            if observed != expected:
                issues.append(f"distribution version changed: {distribution}")
    torch_policy = lock.get("torch_policy", {})
    if torch_policy.get("expected_installed") is False and util.find_spec("torch"):
        issues.append("torch appeared despite the result-free amendment")
    expected_files = lock.get("repository_file_sha256", {})
    if not isinstance(expected_files, dict):
        issues.append("repository file hash inventory is invalid")
    else:
        for relative, expected in sorted(expected_files.items()):
            target = root / relative
            if not target.is_file():
                issues.append(f"locked repository file is missing: {relative}")
            elif _sha256_file(target) != expected:
                issues.append(f"locked repository file changed: {relative}")
    return {
        "status": "valid" if not issues else "invalid",
        "machine_environment_valid": not issues,
        "issues": issues,
        "python_executable": str(Path(sys.executable).resolve()),
        "training_authorized_by_validation": False,
        "holdout_open_authorized_by_validation": False,
    }
