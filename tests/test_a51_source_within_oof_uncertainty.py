from __future__ import annotations

import json
from pathlib import Path

import pytest

from lifetwin.experiments.a51_source_within_oof_uncertainty import (
    A51ContractError,
    render_report,
    run_a51,
)


def _protocol(input_path: Path, reps: int = 200) -> dict:
    import hashlib

    digest = hashlib.sha256(input_path.read_bytes()).hexdigest()
    return {
        "protocol_id": "TEST_A51",
        "run_id": "TEST_A51_A1",
        "parent_run_id": "PARENT_A47R14",
        "input": {"path": str(input_path), "sha256": digest},
        "sources": ["S1"],
        "models": ["weibull", "lognormal"],
        "bootstrap": {"replicates": reps, "seed": 1234},
    }


def _input(path: Path, *, duplicate: bool = False) -> None:
    rows = [
        {
            "source_family_id": "S1",
            "anonymous_cell_key": "a",
            "outer_fold": 0,
            "model_log_probability": -1.0,
            "baseline_log_probability": -2.0,
            "model": "weibull",
        },
        {
            "source_family_id": "S1",
            "anonymous_cell_key": "b",
            "outer_fold": 1,
            "model_log_probability": -3.0,
            "baseline_log_probability": -2.0,
            "model": "weibull",
        },
    ]
    if duplicate:
        rows[1]["anonymous_cell_key"] = "a"
    value = {
        "sources": {
            "S1": {
                "models": {
                    "weibull": {"status": "complete", "oof_rows": rows},
                    "lognormal": {
                        "status": "NA",
                        "failure_reason": "parent nonfinite metric",
                        "oof_rows": [],
                    },
                }
            }
        }
    }
    path.write_text(json.dumps(value), encoding="utf-8")


def test_row_pooled_metrics_and_na_are_explicit(tmp_path: Path) -> None:
    input_path = tmp_path / "input.json"
    _input(input_path)
    protocol_path = tmp_path / "protocol.json"
    protocol_path.write_text(json.dumps(_protocol(input_path)), encoding="utf-8")
    result = run_a51(protocol_path, input_path, tmp_path / "out")
    unit = result["sources"]["S1"]["models"]
    assert unit["weibull"]["status"] == "complete"
    assert unit["weibull"]["n_oof_rows"] == 2
    assert unit["weibull"]["metrics"]["model_nll"] == pytest.approx(2.0)
    assert unit["weibull"]["metrics"]["baseline_nll"] == pytest.approx(2.0)
    assert unit["weibull"]["metrics"]["delta_nll"] == pytest.approx(0.0)
    assert unit["weibull"]["metrics"]["model_better_fraction"] == pytest.approx(0.5)
    assert unit["lognormal"]["status"] == "NA"
    assert unit["lognormal"]["bootstrap"] is None
    assert result["scientific_evidence_increment"] == 0
    assert result["cross_source_ranking_performed"] is False


def test_bootstrap_is_deterministic(tmp_path: Path) -> None:
    input_path = tmp_path / "input.json"
    _input(input_path)
    protocol_path = tmp_path / "protocol.json"
    protocol_path.write_text(json.dumps(_protocol(input_path)), encoding="utf-8")
    a = run_a51(protocol_path, input_path, tmp_path / "out_a")
    b = run_a51(protocol_path, input_path, tmp_path / "out_b")
    assert (
        a["sources"]["S1"]["models"]["weibull"]["bootstrap"]
        == b["sources"]["S1"]["models"]["weibull"]["bootstrap"]
    )


def test_duplicate_cell_fails_closed(tmp_path: Path) -> None:
    input_path = tmp_path / "input.json"
    _input(input_path, duplicate=True)
    protocol_path = tmp_path / "protocol.json"
    protocol_path.write_text(json.dumps(_protocol(input_path)), encoding="utf-8")
    with pytest.raises(A51ContractError, match="duplicate cell"):
        run_a51(protocol_path, input_path, tmp_path / "out")


def test_input_hash_drift_fails_before_output(tmp_path: Path) -> None:
    input_path = tmp_path / "input.json"
    _input(input_path)
    protocol_path = tmp_path / "protocol.json"
    protocol_path.write_text(json.dumps(_protocol(input_path)), encoding="utf-8")
    input_path.write_text(input_path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(A51ContractError, match="input hash mismatch"):
        run_a51(protocol_path, input_path, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_report_is_rendered_from_canonical_json_and_asymmetric_fraction(tmp_path: Path) -> None:
    input_path = tmp_path / "input.json"
    _input(input_path)
    value = json.loads(input_path.read_text(encoding="utf-8"))
    value["sources"]["S1"]["models"]["weibull"]["oof_rows"][0][
        "model_log_probability"
    ] = -1.5
    value["sources"]["S1"]["models"]["weibull"]["oof_rows"][1][
        "model_log_probability"
    ] = -1.0
    input_path.write_text(json.dumps(value), encoding="utf-8")
    protocol_path = tmp_path / "protocol.json"
    protocol_path.write_text(json.dumps(_protocol(input_path)), encoding="utf-8")
    output_dir = tmp_path / "out"
    result = run_a51(protocol_path, input_path, output_dir)
    metric = result["sources"]["S1"]["models"]["weibull"]["metrics"]
    assert metric["model_better_fraction"] == pytest.approx(1.0)
    report = (output_dir / "source_within_oof_uncertainty_report.md").read_text(
        encoding="utf-8"
    )
    assert report == render_report(result)
    assert "1.0000000000" in report
