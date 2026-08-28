"""Post-result decision-stability analysis for frozen Week-13 predictions.

This script never reads target outcomes or Tongji data. It compares each frozen
perturbation scenario with its matching baseline using physical-cell identity.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

EXPECTED_INPUT_SHA256 = "D403DD1B9EE0FDCC99068E2DD5FFC98EF8486819103A6CD48BDFFEEDF2183C01"
EXPECTED_ROWS = 152_000
BASELINE_SCENARIO = "baseline_unperturbed"
IDENTITY = "physical_cell_id"
PAIR_KEYS = [
    "source_family_id",
    "campaign_id",
    "prefix_p",
    "model_seed",
    "robustness_seed",
]
REQUIRED_COLUMNS = {
    *PAIR_KEYS,
    IDENTITY,
    "scenario_id",
    "perturbed_prefix_valid",
    "joint_risk_score",
    "decision",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def _as_bool(series: pd.Series) -> pd.Series:
    if series.dtype == bool:
        return series
    normalized = series.astype(str).str.strip().str.lower()
    if not normalized.isin({"true", "false"}).all():
        bad = sorted(normalized[~normalized.isin({"true", "false"})].unique())
        raise ValueError(f"Invalid perturbed_prefix_valid values: {bad}")
    return normalized.eq("true")


def compute_pair_metrics(baseline: pd.DataFrame, perturbed: pd.DataFrame) -> dict[str, Any]:
    """Compute identity-aligned stability metrics for one comparison unit."""
    for name, frame in (("baseline", baseline), ("perturbed", perturbed)):
        if frame[IDENTITY].duplicated().any():
            duplicates = frame.loc[frame[IDENTITY].duplicated(), IDENTITY].tolist()[:5]
            raise ValueError(f"Duplicate {IDENTITY} in {name}: {duplicates}")

    base_ids = set(baseline[IDENTITY])
    pert_ids = set(perturbed[IDENTITY])
    if base_ids != pert_ids:
        raise ValueError(
            "Physical-cell sets differ between baseline and perturbation: "
            f"baseline_only={len(base_ids - pert_ids)}, perturbed_only={len(pert_ids - base_ids)}"
        )

    base = baseline.set_index(IDENTITY).sort_index()
    pert = perturbed.set_index(IDENTITY).sort_index()
    if not base.index.equals(pert.index):
        raise AssertionError("Identity alignment failed after sorting")

    allowed = {"accept", "abstain"}
    observed_decisions = set(base["decision"]) | set(pert["decision"])
    if not observed_decisions <= allowed:
        raise ValueError(f"Unexpected decision values: {sorted(observed_decisions - allowed)}")

    base_accept = set(base.index[base["decision"].eq("accept")])
    pert_accept = set(pert.index[pert["decision"].eq("accept")])
    union = base_accept | pert_accept
    intersection = base_accept & pert_accept
    jaccard = np.nan if not union else len(intersection) / len(union)

    base_accept_mask = base["decision"].eq("accept")
    pert_accept_mask = pert["decision"].eq("accept")
    changed = base_accept_mask.ne(pert_accept_mask)
    accept_to_abstain = base_accept_mask & ~pert_accept_mask
    abstain_to_accept = ~base_accept_mask & pert_accept_mask

    base_score = pd.to_numeric(base["joint_risk_score"], errors="raise")
    pert_score = pd.to_numeric(pert["joint_risk_score"], errors="raise")
    if not np.isfinite(base_score).all() or not np.isfinite(pert_score).all():
        raise ValueError("Non-finite joint_risk_score encountered")

    unique_base = int(base_score.nunique(dropna=False))
    unique_pert = int(pert_score.nunique(dropna=False))
    if unique_base < 2 or unique_pert < 2:
        spearman = np.nan
        spearman_status = "not_estimable_constant_score"
    else:
        base_rank = base_score.rank(method="average")
        pert_rank = pert_score.rank(method="average")
        spearman = float(base_rank.corr(pert_rank, method="pearson"))
        spearman_status = "estimable" if np.isfinite(spearman) else "not_estimable_zero_rank_variance"
        if not np.isfinite(spearman):
            spearman = np.nan

    return {
        "aligned_cell_count": int(len(base)),
        "baseline_accept_count": int(len(base_accept)),
        "perturbed_accept_count": int(len(pert_accept)),
        "accepted_intersection_count": int(len(intersection)),
        "accepted_union_count": int(len(union)),
        "accepted_set_jaccard": float(jaccard) if np.isfinite(jaccard) else np.nan,
        "decision_flip_count": int(changed.sum()),
        "decision_flip_rate": float(changed.mean()),
        "accept_to_abstain_count": int(accept_to_abstain.sum()),
        "abstain_to_accept_count": int(abstain_to_accept.sum()),
        "baseline_unique_risk_count": unique_base,
        "perturbed_unique_risk_count": unique_pert,
        "baseline_max_tie_ratio": float(base_score.value_counts(dropna=False).max() / len(base_score)),
        "perturbed_max_tie_ratio": float(pert_score.value_counts(dropna=False).max() / len(pert_score)),
        "risk_rank_spearman": spearman,
        "risk_rank_status": spearman_status,
    }


def analyze(input_csv: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    observed_hash = sha256_file(input_csv)
    if observed_hash != EXPECTED_INPUT_SHA256:
        raise ValueError(f"Input SHA-256 mismatch: expected {EXPECTED_INPUT_SHA256}, got {observed_hash}")

    data = pd.read_csv(input_csv, low_memory=False)
    missing = sorted(REQUIRED_COLUMNS - set(data.columns))
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    if len(data) != EXPECTED_ROWS:
        raise ValueError(f"Expected {EXPECTED_ROWS} rows, found {len(data)}")

    data["perturbed_prefix_valid"] = _as_bool(data["perturbed_prefix_valid"])
    if not data["perturbed_prefix_valid"].all():
        raise ValueError("Invalid perturbed prefixes are present; analysis is fail-closed")

    scenarios = sorted(data["scenario_id"].unique())
    if BASELINE_SCENARIO not in scenarios:
        raise ValueError("Baseline scenario is missing")
    nonbaseline = [scenario for scenario in scenarios if scenario != BASELINE_SCENARIO]

    baseline_groups = {
        key if isinstance(key, tuple) else (key,): group.copy()
        for key, group in data.loc[data["scenario_id"].eq(BASELINE_SCENARIO)].groupby(PAIR_KEYS, sort=True)
    }

    unit_rows: list[dict[str, Any]] = []
    for key, group in data.loc[~data["scenario_id"].eq(BASELINE_SCENARIO)].groupby(
        [*PAIR_KEYS, "scenario_id"], sort=True
    ):
        pair_key = tuple(key[:-1])
        scenario_id = key[-1]
        if pair_key not in baseline_groups:
            raise ValueError(f"Missing matching baseline for {pair_key}")
        metrics = compute_pair_metrics(baseline_groups[pair_key], group)
        unit_rows.append({**dict(zip(PAIR_KEYS, pair_key, strict=True)), "scenario_id": scenario_id, **metrics})

    units = pd.DataFrame(unit_rows).sort_values([*PAIR_KEYS, "scenario_id"]).reset_index(drop=True)
    expected_units = len(baseline_groups) * len(nonbaseline)
    if len(units) != expected_units:
        raise AssertionError(f"Expected {expected_units} comparison units, found {len(units)}")

    summary_rows: list[dict[str, Any]] = []
    summary_keys = ["source_family_id", "campaign_id", "prefix_p", "scenario_id"]
    for key, group in units.groupby(summary_keys, sort=True):
        estimable = group.loc[group["risk_rank_status"].eq("estimable"), "risk_rank_spearman"]
        summary_rows.append({
            **dict(zip(summary_keys, key, strict=True)),
            "unit_count": int(len(group)),
            "median_accepted_set_jaccard": float(group["accepted_set_jaccard"].median()),
            "min_accepted_set_jaccard": float(group["accepted_set_jaccard"].min()),
            "median_decision_flip_rate": float(group["decision_flip_rate"].median()),
            "max_decision_flip_rate": float(group["decision_flip_rate"].max()),
            "median_risk_rank_spearman": float(estimable.median()) if len(estimable) else np.nan,
            "min_risk_rank_spearman": float(estimable.min()) if len(estimable) else np.nan,
            "risk_rank_estimable_unit_count": int(len(estimable)),
            "risk_rank_not_estimable_unit_count": int(len(group) - len(estimable)),
            "risk_rank_not_estimable_fraction": float(1 - len(estimable) / len(group)),
            "median_baseline_max_tie_ratio": float(group["baseline_max_tie_ratio"].median()),
            "median_perturbed_max_tie_ratio": float(group["perturbed_max_tie_ratio"].median()),
        })
    summary = pd.DataFrame(summary_rows).sort_values(summary_keys).reset_index(drop=True)

    worst_rows: list[dict[str, Any]] = []
    for key, group in summary.groupby(["prefix_p", "scenario_id"], sort=True):
        j_row = group.sort_values(["min_accepted_set_jaccard", "source_family_id"]).iloc[0]
        f_row = group.sort_values(["max_decision_flip_rate", "source_family_id"], ascending=[False, True]).iloc[0]
        worst_rows.append({
            "prefix_p": int(key[0]),
            "scenario_id": key[1],
            "worst_jaccard_family": j_row["source_family_id"],
            "worst_min_accepted_set_jaccard": float(j_row["min_accepted_set_jaccard"]),
            "worst_flip_family": f_row["source_family_id"],
            "worst_max_decision_flip_rate": float(f_row["max_decision_flip_rate"]),
        })

    report = {
        "schema_version": "lifetwin.post_result_decision_stability.v1",
        "analysis_role": "post_result_supplementary_descriptive_not_confirmatory",
        "input_path": input_csv.as_posix(),
        "input_bytes": input_csv.stat().st_size,
        "input_sha256": observed_hash,
        "input_row_count": len(data),
        "baseline_scenario": BASELINE_SCENARIO,
        "nonbaseline_scenarios": nonbaseline,
        "baseline_unit_count": len(baseline_groups),
        "comparison_unit_count": len(units),
        "summary_row_count": len(summary),
        "risk_rank_estimable_unit_count": int(units["risk_rank_status"].eq("estimable").sum()),
        "risk_rank_not_estimable_unit_count": int(units["risk_rank_status"].ne("estimable").sum()),
        "worst_by_prefix_scenario": worst_rows,
        "assertions": {
            "tongji_input_read": False,
            "target_outcomes_read": False,
            "models_retrained": False,
            "thresholds_reselected": False,
            "all_perturbed_prefixes_valid": True,
            "physical_cell_sets_matched": True,
            "constant_risk_correlations_imputed": False,
            "original_week13_outputs_overwritten": False,
        },
    }
    return units, summary, report


def write_outputs(input_csv: Path, output_dir: Path) -> None:
    if output_dir.exists():
        raise FileExistsError(f"Output directory already exists: {output_dir}")
    units_path = output_dir / "decision_stability_units.csv"
    summary_path = output_dir / "decision_stability_summary.csv"
    report_path = output_dir / "decision_stability_report.json"
    manifest_path = output_dir / "decision_stability_manifest.json"

    candidate_paths = [units_path, summary_path, report_path, manifest_path]
    if platform.system() == "Windows" and max(len(str(path)) for path in candidate_paths) >= 260:
        longest = max(candidate_paths, key=lambda path: len(str(path)))
        raise ValueError(
            "Output path reaches the conservative Windows 260-character limit; "
            f"use a shorter new output directory (longest={len(str(longest))}): {longest}"
        )

    units, summary, report = analyze(input_csv)
    output_dir.mkdir(parents=True)

    units.to_csv(units_path, index=False, float_format="%.12g")
    summary.to_csv(summary_path, index=False, float_format="%.12g")
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    outputs = [units_path, summary_path, report_path]
    manifest = {
        "schema_version": "lifetwin.post_result_decision_stability_manifest.v1",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "input": {
            "path": input_csv.as_posix(),
            "bytes": input_csv.stat().st_size,
            "sha256": sha256_file(input_csv),
        },
        "outputs": [
            {"path": path.name, "bytes": path.stat().st_size, "sha256": sha256_file(path)}
            for path in outputs
        ],
        "runtime": {
            "python": platform.python_version(),
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "platform": platform.platform(),
        },
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output_dir": str(output_dir.resolve()),
        "comparison_units": len(units),
        "summary_rows": len(summary),
        "manifest_sha256": sha256_file(manifest_path),
    }, ensure_ascii=False, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    write_outputs(args.input.resolve(), args.output_dir.resolve())


if __name__ == "__main__":
    main()
