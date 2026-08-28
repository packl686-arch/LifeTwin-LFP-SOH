from __future__ import annotations

import json
from pathlib import Path
import shutil

import pytest

from lifetwin.experiments.q1_interval_evaluation_lock import (
    LOCK_JSON,
    LOCK_MARKDOWN,
    IntervalEvaluationLockError,
    validate_interval_evaluation_lock,
)
from lifetwin.experiments.q1_protocol_v2_a4 import (
    A4_JSON,
    A4_MARKDOWN,
    CLAIM_LADDER,
    ENDPOINT_SCHEMA,
    SOURCE_CUTOFF,
)
from lifetwin.experiments.q1_survival_evaluation_lock import (
    LOCK_MARKDOWN_RELATIVE_PATH,
    LOCK_RELATIVE_PATH,
)


ROOT = Path(__file__).resolve().parents[1]


def test_current_interval_lock_matches_a4_and_code() -> None:
    result = validate_interval_evaluation_lock(ROOT)
    assert result["assertions"]["interval_likelihood_primary"] is True
    assert result["assertions"]["training_authorized"] is False
    assert result["assertions"]["holdout_authorized"] is False


def _copy_minimum_workspace(tmp_path: Path) -> Path:
    paths = [
        LOCK_JSON,
        LOCK_MARKDOWN,
        A4_JSON,
        A4_MARKDOWN,
        CLAIM_LADDER,
        ENDPOINT_SCHEMA,
        SOURCE_CUTOFF,
        LOCK_RELATIVE_PATH,
        LOCK_MARKDOWN_RELATIVE_PATH,
        Path("research/early_cycle_shift/q1_protocol_v2/TRANSPORT_ESTIMAND_AND_SENSITIVITY_SPEC_V2_0_20260823.md"),
    ]
    # A4 validation also checks the immutable base/A1-A3 bundles.
    protocol_dir = ROOT / "research/early_cycle_shift/q1_protocol_v2"
    for source in protocol_dir.iterdir():
        if source.name.startswith("PROTOCOL_V2_0") or source.name.startswith(
            "SOURCE_ROLE_LOCK_V2_0"
        ) or source.name in {
            "KNOWN_INFORMATION_AT_FREEZE_V2_0_20260823.md",
            "LOCAL_DATA_SOURCE_AUDIT_V0_20260823.md",
            "BASELINE_AND_SURVIVAL_METRIC_SPEC_V2_0_20260823.md",
            "DATA_ACQUISITION_PLAN_V2_0_20260823.md",
        }:
            paths.append(source.relative_to(ROOT))
    lock_payload = json.loads((ROOT / LOCK_JSON).read_text(encoding="utf-8"))
    exact_payload = json.loads((ROOT / LOCK_RELATIVE_PATH).read_text(encoding="utf-8"))
    paths.extend(Path(path) for path in lock_payload["implementation_sha256"])
    paths.extend(Path(path) for path in exact_payload["implementation_sha256"])
    paths.append(
        Path(
            "research/early_cycle_shift/q1_v2_outputs/"
            "nasa_ames_aging_qualification_v2_a1/aggregate_qualification.json"
        )
    )
    for relative in set(paths):
        destination = tmp_path / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / relative, destination)
    return tmp_path


def test_interval_source_change_without_new_lock_fails(tmp_path: Path) -> None:
    copied = _copy_minimum_workspace(tmp_path)
    source = copied / "src/lifetwin/evaluation/interval_survival.py"
    source.write_text(source.read_text(encoding="utf-8") + "\n# drift\n", encoding="utf-8")
    with pytest.raises(IntervalEvaluationLockError, match="hash mismatch"):
        validate_interval_evaluation_lock(copied)
