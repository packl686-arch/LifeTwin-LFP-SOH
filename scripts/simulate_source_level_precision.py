from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import matplotlib as mpl
import numpy as np
from scipy.stats import t


mpl.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


MASTER_SEED = 20260823
REPLICATES = 20_000
HOLDOUT_FAMILY_COUNTS = (2, 3, 5, 8, 10)
BETWEEN_FAMILY_SD = (0.02, 0.05, 0.10, 0.20)
TRUE_DELTAS = (0.0, -0.03, -0.05)
WITHIN_FAMILY_SE = 0.02
PRECISION_TARGETS = (0.03, 0.05, 0.10)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def simulate() -> list[dict[str, Any]]:
    rng = np.random.default_rng(MASTER_SEED)
    rows: list[dict[str, Any]] = []
    for true_delta in TRUE_DELTAS:
        for tau in BETWEEN_FAMILY_SD:
            total_sd = float(np.hypot(tau, WITHIN_FAMILY_SE))
            for family_count in HOLDOUT_FAMILY_COUNTS:
                estimates = rng.normal(
                    loc=true_delta,
                    scale=total_sd,
                    size=(REPLICATES, family_count),
                )
                means = estimates.mean(axis=1)
                standard_errors = estimates.std(axis=1, ddof=1) / np.sqrt(family_count)
                critical = float(t.ppf(0.975, df=family_count - 1))
                half_widths = critical * standard_errors
                lowers = means - half_widths
                uppers = means + half_widths
                row: dict[str, Any] = {
                    "true_delta": true_delta,
                    "between_family_sd": tau,
                    "within_family_se": WITHIN_FAMILY_SE,
                    "total_observed_family_sd": total_sd,
                    "holdout_family_count": family_count,
                    "replicates": REPLICATES,
                    "mean_estimated_delta": float(means.mean()),
                    "mean_ci_half_width": float(half_widths.mean()),
                    "median_ci_half_width": float(np.median(half_widths)),
                    "ci95_coverage_probability": float(
                        np.mean((lowers <= true_delta) & (uppers >= true_delta))
                    ),
                    "probability_ci_entirely_below_zero": float(np.mean(uppers < 0.0)),
                    "probability_ci_entirely_above_zero": float(np.mean(lowers > 0.0)),
                }
                for target in PRECISION_TARGETS:
                    key = f"probability_half_width_le_{str(target).replace('.', 'p')}"
                    row[key] = float(np.mean(half_widths <= target))
                rows.append(row)
    return rows


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def make_figure(path_base: Path, rows: list[dict[str, Any]]) -> list[Path]:
    mpl.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titlesize": 12,
            "axes.labelsize": 11,
            "svg.hashsalt": "lifetwin-source-precision-v1",
        }
    )
    selected = [row for row in rows if row["true_delta"] == -0.03]
    half_width = np.array(
        [
            [
                next(
                    row["mean_ci_half_width"]
                    for row in selected
                    if row["between_family_sd"] == tau
                    and row["holdout_family_count"] == count
                )
                for count in HOLDOUT_FAMILY_COUNTS
            ]
            for tau in BETWEEN_FAMILY_SD
        ]
    )
    power = np.array(
        [
            [
                next(
                    row["probability_ci_entirely_below_zero"]
                    for row in selected
                    if row["between_family_sd"] == tau
                    and row["holdout_family_count"] == count
                )
                for count in HOLDOUT_FAMILY_COUNTS
            ]
            for tau in BETWEEN_FAMILY_SD
        ]
    )

    fig, axes = plt.subplots(1, 2, figsize=(10.8, 4.4), constrained_layout=True)
    for axis, values, title, colour_map, fmt in (
        (
            axes[0],
            half_width,
            "A  Mean 95% CI half-width",
            "magma_r",
            ".3f",
        ),
        (
            axes[1],
            power,
            "B  P(95% CI entirely below zero)\nwhen true delta = -0.03",
            "viridis",
            ".2f",
        ),
    ):
        image = axis.imshow(values, aspect="auto", cmap=colour_map)
        axis.set_title(title)
        axis.set_xticks(range(len(HOLDOUT_FAMILY_COUNTS)), HOLDOUT_FAMILY_COUNTS)
        axis.set_yticks(
            range(len(BETWEEN_FAMILY_SD)),
            [f"{value:.2f}" for value in BETWEEN_FAMILY_SD],
        )
        axis.set_xlabel("Independent holdout source families")
        axis.set_ylabel("Between-family SD")
        for row_index in range(values.shape[0]):
            for column_index in range(values.shape[1]):
                value = values[row_index, column_index]
                normalized = image.norm(value)
                colour = "white" if normalized < 0.25 or normalized > 0.75 else "black"
                axis.text(
                    column_index,
                    row_index,
                    format(value, fmt),
                    ha="center",
                    va="center",
                    color=colour,
                    fontsize=9,
                )
        fig.colorbar(image, ax=axis, fraction=0.047, pad=0.03)
    fig.suptitle(
        "Prospective source-level precision sensitivity (illustrative; within-family SE 0.02)",
        fontsize=14,
        fontweight="bold",
    )
    outputs: list[Path] = []
    fixed_datetime = datetime(2026, 8, 23, tzinfo=UTC)
    for suffix in ("png", "svg", "pdf"):
        path = path_base.with_suffix(f".{suffix}")
        metadata: dict[str, object]
        if suffix == "svg":
            metadata = {"Date": "2026-08-23", "Creator": "LifeTwin"}
        elif suffix == "pdf":
            metadata = {
                "CreationDate": fixed_datetime,
                "ModDate": fixed_datetime,
                "Creator": "LifeTwin",
                "Producer": "Matplotlib",
            }
        else:
            metadata = {"Software": "LifeTwin deterministic figure generator"}
        fig.savefig(
            path,
            dpi=220 if suffix == "png" else None,
            bbox_inches="tight",
            metadata=metadata,
        )
        outputs.append(path)
    plt.close(fig)
    return outputs


def write_outputs(output_dir: Path, rows: list[dict[str, Any]]) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "source_level_precision_scenarios.csv"
    write_csv(csv_path, rows)
    figure_paths = make_figure(output_dir / "source_level_precision_heatmap", rows)

    key_rows = [
        row
        for row in rows
        if row["true_delta"] == -0.03
        and row["between_family_sd"] in (0.05, 0.10, 0.20)
        and row["holdout_family_count"] in (2, 5, 10)
    ]
    summary_path = output_dir / "source_level_precision_summary.json"
    summary = {
        "schema_version": "lifetwin.source_level_precision_sensitivity.v1",
        "analysis_role": "prospective_design_sensitivity_not_empirical_model_evidence",
        "estimand": (
            "mean independent-source-family difference in AURC or risk between a "
            "candidate method and a prespecified comparator; negative favours candidate"
        ),
        "simulation": {
            "master_seed": MASTER_SEED,
            "replicates_per_scenario": REPLICATES,
            "holdout_family_counts": HOLDOUT_FAMILY_COUNTS,
            "between_family_sd": BETWEEN_FAMILY_SD,
            "within_family_se": WITHIN_FAMILY_SE,
            "true_deltas": TRUE_DELTAS,
            "interval": "two-sided source-level t interval with df=n_families-1",
        },
        "key_scenarios": key_rows,
        "interpretation": {
            "five_total_families_is_only_a_workflow_floor": True,
            "two_holdout_families_support_precise_population_inference": False,
            "new_data_or_holdout_used": False,
            "tongji_input_read": False,
            "tongji_truth_read": False,
            "tongji_scored": False,
        },
    }
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    declared = [csv_path, summary_path, *figure_paths]
    manifest_path = output_dir / "source_level_precision_manifest.json"
    manifest = {
        "schema_version": "lifetwin.source_level_precision_manifest.v1",
        "analysis_role": "prospective_design_sensitivity_not_empirical_model_evidence",
        "outputs": [
            {
                "path": path.name,
                "bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            }
            for path in sorted(declared)
        ],
        "assertions": {
            "individual_battery_rows_read": False,
            "new_source_family_opened": False,
            "tongji_input_read": False,
            "tongji_truth_read": False,
            "tongji_scored": False,
            "scientific_evidence_grade_changed": False,
        },
    }
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Simulate source-level interval precision for the next protocol."
    )
    parser.add_argument("--output-dir", required=True, type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    rows = simulate()
    write_outputs(args.output_dir.resolve(), rows)
    print(f"scenario_count={len(rows)}")
    print(f"replicates_per_scenario={REPLICATES}")
    print("analysis_role=prospective_design_sensitivity_not_empirical_model_evidence")


if __name__ == "__main__":
    main()
