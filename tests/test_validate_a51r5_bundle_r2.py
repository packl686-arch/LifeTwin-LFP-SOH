from __future__ import annotations

import json
import shutil
import hashlib
from pathlib import Path

import pytest

from lifetwin.experiments.validate_a51r5_bundle_r2 import (
    A51BundleValidationError,
    validate_bundle,
)


ROOT = Path(__file__).parents[1]
OUT_REL = Path("research/early_cycle_shift/q1_v2_outputs/a51r5_source_within_oof_uncertainty_a1")
PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A51R5_SOURCE_WITHIN_OOF_UNCERTAINTY_20260826.json"
)
RECEIPT_REL = Path(
    "research/early_cycle_shift/reproducibility/A51R5_EXECUTION_RECEIPT_R2_20260826.json"
)
AUDIT_REL = Path(
    "research/early_cycle_shift/reproducibility/A51R5_PAYLOAD_SEMANTIC_AUDIT_R2_20260826.json"
)
VALIDATOR_REL = Path("src/lifetwin/experiments/validate_a51r5_bundle_r2.py")
INPUT_REL = Path(
    "research/early_cycle_shift/q1_v2_outputs/"
    "a47r14_source_within_finite_metric_diagnostic_a1/"
    "aggregate_source_within_censor_aware.json"
)


def _copy_bundle(tmp_path: Path) -> dict[str, Path]:
    project = tmp_path / "project"
    output = project / "o"
    output.mkdir(parents=True, exist_ok=True)
    for name in (
        "RUN_STARTED.json",
        "aggregate_oof_uncertainty.json",
        "source_within_oof_uncertainty_report.md",
        "PAYLOAD_MANIFEST.json",
        "COMPLETE.json",
    ):
        shutil.copy2(ROOT / OUT_REL / name, output / name)
    shutil.copy2(ROOT / VALIDATOR_REL, project / "validator.py")
    shutil.copy2(ROOT / "src/lifetwin/experiments/a51_source_within_oof_uncertainty.py", project / "runner.py")
    shutil.copy2(ROOT / "tests/test_a51_source_within_oof_uncertainty.py", project / "test.py")
    shutil.copy2(ROOT / INPUT_REL, project / "input.json")

    protocol = json.loads((ROOT / PROTOCOL_REL).read_text())
    protocol["input"]["path"] = "input.json"
    protocol["implementation_binding"]["runner_path"] = "runner.py"
    protocol["implementation_binding"]["test_path"] = "test.py"
    protocol_path = project / "protocol.json"
    protocol_path.write_text(json.dumps(protocol))

    receipt = json.loads((ROOT / RECEIPT_REL).read_text())
    receipt["protocol"]["path"] = "protocol.json"
    receipt["protocol"]["sha256"] = hashlib.sha256(protocol_path.read_bytes()).hexdigest()
    receipt["runner"]["path"] = "runner.py"
    receipt["tests"]["path"] = "test.py"
    receipt["input"]["path"] = "input.json"
    receipt["semantic_audit"]["path"] = "audit.json"
    receipt["semantic_audit"]["validator_path"] = "validator.py"
    receipt_path = project / "receipt.json"
    receipt_path.write_text(json.dumps(receipt))

    audit = json.loads((ROOT / AUDIT_REL).read_text())
    audit["receipt_path"] = "receipt.json"
    audit["validator_path"] = "validator.py"
    audit["protocol_path"] = "protocol.json"
    audit["parent_input_path"] = "input.json"
    audit_path = project / "audit.json"
    audit_path.write_text(json.dumps(audit))
    receipt["semantic_audit"]["sha256"] = hashlib.sha256(audit_path.read_bytes()).hexdigest()
    receipt_path.write_text(json.dumps(receipt))
    return {
        "project": project,
        "output": output,
        "protocol": protocol_path,
        "receipt": receipt_path,
        "audit": audit_path,
        "validator": project / "validator.py",
        "input": project / "input.json",
    }


def _validate(paths: dict[str, Path]) -> None:
    validate_bundle(
        paths["project"],
        paths["output"],
        paths["protocol"],
        paths["receipt"],
        paths["audit"],
        paths["validator"],
    )


def test_clean_copied_chain_passes(tmp_path: Path) -> None:
    paths = _copy_bundle(tmp_path)
    _validate(paths)


@pytest.mark.parametrize("mutation", ["input", "run_started", "complete", "protocol", "receipt"])
def test_external_binding_mutations_fail_closed(tmp_path: Path, mutation: str) -> None:
    paths = _copy_bundle(tmp_path)
    if mutation == "input":
        paths["input"].write_text(
            paths["input"].read_text(encoding="utf-8") + "\n", encoding="utf-8"
        )
    elif mutation == "run_started":
        value = json.loads(paths["output"].joinpath("RUN_STARTED.json").read_text())
        value["input_sha256"] = "0" * 64
        paths["output"].joinpath("RUN_STARTED.json").write_text(json.dumps(value))
    elif mutation == "complete":
        value = json.loads(paths["output"].joinpath("COMPLETE.json").read_text())
        value["input_sha256"] = "0" * 64
        paths["output"].joinpath("COMPLETE.json").write_text(json.dumps(value))
    elif mutation == "protocol":
        value = json.loads(paths["protocol"].read_text())
        value["run_id"] = "MUTATED_RUN_ID"
        paths["protocol"].write_text(json.dumps(value))
    else:
        value = json.loads(paths["receipt"].read_text())
        value["runner"]["sha256"] = "0" * 64
        paths["receipt"].write_text(json.dumps(value))
    with pytest.raises(A51BundleValidationError):
        _validate(paths)
