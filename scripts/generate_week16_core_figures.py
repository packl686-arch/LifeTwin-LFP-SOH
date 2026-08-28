"""Generate six Week-16 development-evidence figures without reading Tongji.

Outputs are descriptive manuscript figures. All numeric source files are
SHA-256 pinned and read-only; figures are written to a new output directory.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import numpy as np
import pandas as pd

from lifetwin.evaluation.selective import (
    absolute_log_lifetime_error,
    hashed_tie_breakers,
    selective_risk_curve,
)

SOURCE_HASHES = {
    "research/early_cycle_shift/authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/formal_development_v0/lodo_v1/selection_record.json": "C25BE457BCAA442F81047F8C9D711C0CB41DF7AC5BE66827016755DF907E7692",
    "research/early_cycle_shift/authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/formal_development_v0/analysis_v3/h2_development_report.json": "CC631173480CC38D496DD846BC029ABDD22A0AB586E017183A97E7E754E36E15",
    "research/early_cycle_shift/authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/formal_development_v0/analysis_v3/truth_free/h2_risk_scores.csv": "9E33687782FDA49E1F809404E8FA52717AF067B98FA41BA45E0DCEAAAB4269AB",
    "research/early_cycle_shift/authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/formal_development_v0/analysis_v3/truth_free/lodo_predictions.csv": "5BE901BDFC92AD2D0E7B90BAFE44C7E4D879D3C3FF06FCAA7336E88341C05610",
    "research/early_cycle_shift/authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/formal_development_v0/prepared_inputs_v1/outcomes.csv": "4A40B663061E3541A95D1C8B9DBB81DE5830BDDD62959DFEF9E528E1C012CB68",
    "research/early_cycle_shift/authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/formal_development_v0/robustness_v1/robustness_report.json": "DC14D346F6867DD9B62BA0A238D3D628995C7A23878C517379FF557A15A697D7",
    "research/early_cycle_shift/authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/formal_development_v0/analysis_v3/h1_report.json": "54511352822B2D23CFFD45A34589302E3E84D2028E55D1B367D80A56278CDBE8",
    "research/early_cycle_shift/week16_outputs/decision_stability_v1_a2/decision_stability_report.json": "05B5501E7DD2297D0D0702E5297CE8C83C6BD65527ABDB638390116DB8D32B55",
    "research/early_cycle_shift/week16_outputs/decision_stability_v1_a2/decision_stability_summary.csv": "05BD9EBA05DC817CECE3AF30982429FDEFA92DCE0057A31E6751C2E46BA19A4B",
}

TIE_BREAK_SEED = 2026082391
ARTIFACT_DATE = "2026-08-23"
ARTIFACT_DATETIME = datetime(2026, 8, 23, tzinfo=timezone.utc)
METHOD_COLUMNS = {
    "ambiguity_only": "ambiguity_percentile",
    "domain_only": "domain_percentile",
    "uncertainty_only": "uncertainty_percentile",
    "joint_ambiguity_domain_uncertainty": "joint_risk_score",
}
METHOD_LABELS = {
    "ambiguity_only": "Ambiguity only",
    "domain_only": "Domain only",
    "uncertainty_only": "Uncertainty only",
    "joint_ambiguity_domain_uncertainty": "Joint score",
}
MODEL_LABELS = {
    "source_observed_median": "Source median",
    "ridge_early_features": "Ridge",
    "elastic_net_early_features": "Elastic Net",
    "random_forest_early_features": "Random Forest",
    "hist_gradient_boosting_early_features": "Hist. gradient boosting",
    "gaussian_process_early_features": "Gaussian process",
    "lognormal_aft_early_features": "Log-normal AFT",
}
SCENARIO_ORDER = [
    "noise_sigma_soh_0p0025",
    "noise_sigma_soh_0p005",
    "noise_sigma_soh_0p01",
    "missing_internal_cycles_0p05",
    "missing_internal_cycles_0p10",
    "missing_internal_cycles_0p20",
    "combined_noise_0p005_missing_0p10",
]
SCENARIO_LABELS = {
    "noise_sigma_soh_0p0025": "σ=.0025",
    "noise_sigma_soh_0p005": "σ=.005",
    "noise_sigma_soh_0p01": "σ=.01",
    "missing_internal_cycles_0p05": "miss 5%",
    "missing_internal_cycles_0p10": "miss 10%",
    "missing_internal_cycles_0p20": "miss 20%",
    "combined_noise_0p005_missing_0p10": "Combined",
}

COLORS = {
    "blue": "#0072B2",
    "orange": "#E69F00",
    "green": "#009E73",
    "red": "#D55E00",
    "purple": "#CC79A7",
    "grey": "#7A7A7A",
    "light_grey": "#D9D9D9",
    "dark": "#222222",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_sources(workspace: Path) -> dict[str, Path]:
    paths: dict[str, Path] = {}
    for relative, expected in SOURCE_HASHES.items():
        path = workspace / relative
        if not path.is_file():
            raise FileNotFoundError(path)
        observed = sha256_file(path)
        if observed != expected:
            raise ValueError(f"Source SHA-256 mismatch for {relative}: {observed}")
        paths[relative] = path
    return paths


def configure_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 8.5,
            "axes.titlesize": 10,
            "axes.labelsize": 9,
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "legend.fontsize": 7.5,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.linewidth": 0.8,
            "grid.color": "#D8D8D8",
            "grid.linewidth": 0.5,
            "grid.alpha": 0.7,
            "savefig.facecolor": "white",
            "figure.facecolor": "white",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.hashsalt": "lifetwin-week16-core-figures-v4",
        }
    )


def save_figure(fig: plt.Figure, output_dir: Path, stem: str, outputs: list[Path]) -> None:
    for suffix in ("png", "svg", "pdf"):
        path = output_dir / f"{stem}.{suffix}"
        kwargs: dict[str, Any] = {"bbox_inches": "tight"}
        if suffix == "png":
            kwargs["dpi"] = 300
            kwargs["metadata"] = {
                "Software": "LifeTwin deterministic figure generator",
            }
        elif suffix == "svg":
            kwargs["metadata"] = {
                "Creator": "LifeTwin deterministic figure generator",
                "Date": ARTIFACT_DATE,
            }
        else:
            kwargs["metadata"] = {
                "Creator": "LifeTwin deterministic figure generator",
                "CreationDate": ARTIFACT_DATETIME,
                "ModDate": ARTIFACT_DATETIME,
            }
        fig.savefig(path, **kwargs)
        outputs.append(path)
    plt.close(fig)


def add_box(ax: plt.Axes, xy: tuple[float, float], width: float, height: float, text: str, *,
            face: str, edge: str = "#555555", weight: str = "normal",
            fontsize: float = 8.2) -> None:
    patch = FancyBboxPatch(
        xy, width, height, boxstyle="round,pad=0.015,rounding_size=0.018",
        linewidth=0.9, edgecolor=edge, facecolor=face, transform=ax.transAxes
    )
    ax.add_patch(patch)
    ax.text(xy[0] + width / 2, xy[1] + height / 2, text, transform=ax.transAxes,
            ha="center", va="center", fontsize=fontsize, weight=weight, color=COLORS["dark"])


def add_arrow(ax: plt.Axes, start: tuple[float, float], end: tuple[float, float], *, color: str = "#666666") -> None:
    ax.add_patch(FancyArrowPatch(start, end, transform=ax.transAxes, arrowstyle="-|>",
                                 mutation_scale=10, linewidth=1.0, color=color))


def figure1_evidence_roles(output_dir: Path, data_dir: Path, outputs: list[Path]) -> None:
    roles = pd.DataFrame(
        [
            {"dataset": "MATR", "chemistry": "LFP", "role": "development", "p50_cells": 134, "p50_events": 83, "p100_cells": 134, "p100_events": 83, "model_access": True},
            {"dataset": "ISU-ILCC", "chemistry": "NMC", "role": "development", "p50_cells": 249, "p50_events": 203, "p100_cells": 243, "p100_events": 203, "model_access": True},
            {"dataset": "Tongji", "chemistry": "multi-chemistry", "role": "untouched candidate holdout", "p50_cells": 100, "p50_events": np.nan, "p100_cells": 78, "p100_events": np.nan, "model_access": False},
        ]
    )
    roles_path = data_dir / "fig1_evidence_roles.csv"
    roles.to_csv(roles_path, index=False)
    outputs.append(roles_path)

    fig, ax = plt.subplots(figsize=(7.4, 4.65))
    ax.set_axis_off()
    ax.set_title("Evidence roles and access boundaries", loc="left", weight="bold", pad=10)
    add_box(
        ax,
        (0.04, 0.70),
        0.22,
        0.17,
        "Frozen raw snapshots\nidentity · rights · SHA-256",
        face="#EEF5FA",
        weight="bold",
        fontsize=7.0,
    )
    add_box(
        ax,
        (0.33, 0.67),
        0.23,
        0.23,
        "Qualification\nobserved L80 only\nright censoring retained",
        face="#F4F4F4",
        fontsize=7.2,
    )
    add_arrow(ax, (0.26, 0.785), (0.33, 0.785))

    add_box(
        ax,
        (0.65, 0.68),
        0.32,
        0.21,
        "DEVELOPMENT (opened)\nMATR LFP/graphite: n=134; events=83\nISU NMC/graphite: n=249→243; events=203",
        face="#E6F3EC",
        edge=COLORS["green"],
        weight="bold",
        fontsize=7.0,
    )
    add_arrow(ax, (0.56, 0.785), (0.65, 0.785), color=COLORS["green"])
    add_box(
        ax,
        (0.62, 0.35),
        0.35,
        0.20,
        "UNTOUCHED (not opened)\nTongji package: p50 n=100; p100 n=78\nno model input · no truth · no score",
        face="#FFF4DD",
        edge=COLORS["orange"],
        weight="bold",
        fontsize=7.1,
    )
    add_arrow(ax, (0.52, 0.67), (0.70, 0.55), color=COLORS["orange"])

    add_box(
        ax,
        (0.04, 0.36),
        0.27,
        0.19,
        "Failed qualification gates\nHUST: no observed L80\nSNL: event count below gate",
        face="#F7E9E5",
        edge=COLORS["red"],
        fontsize=7.1,
    )
    add_arrow(ax, (0.39, 0.67), (0.25, 0.55), color=COLORS["red"])
    add_box(
        ax,
        (0.35, 0.34),
        0.20,
        0.21,
        "Family-LODO\n2 families × 2 prefixes\n× 5 seeds = 20 units",
        face="#EEF5FA",
        weight="bold",
        fontsize=7.2,
    )
    add_arrow(ax, (0.76, 0.68), (0.53, 0.55), color=COLORS["blue"])
    add_box(
        ax,
        (0.18, 0.07),
        0.64,
        0.15,
        "DEVELOPMENT EVIDENCE ONLY\nH1 not estimable · H2 no joint-score gain\nintervals under-cover · robustness descriptive",
        face="#F1F1F1",
        weight="bold",
        fontsize=7.3,
    )
    add_arrow(ax, (0.45, 0.34), (0.45, 0.22), color=COLORS["blue"])
    ax.text(0.03, 0.01, "Counts are landmark-specific. Events are observed-L80 complete cases; Tongji values are package sizes only.",
            transform=ax.transAxes, ha="left", va="bottom", fontsize=7, color="#555555")
    save_figure(fig, output_dir, "fig1_evidence_roles", outputs)


def figure2_model_baselines(selection: dict[str, Any], output_dir: Path, data_dir: Path, outputs: list[Path]) -> None:
    rows: list[dict[str, Any]] = []
    for prefix in (50, 100):
        block = selection["model_selection_by_prefix"][str(prefix)]
        selected = block["selected_model_id"]
        for row in block["candidate_reports"]:
            rows.append(
                {
                    "prefix_p": prefix,
                    "model_id": row["model_id"],
                    "model_label": MODEL_LABELS[row["model_id"]],
                    "mean_seed_campaign_macro_MALE": row["mean_seed_campaign_macro_mean_absolute_log_error"],
                    "worst_seed_campaign_MALE": row["worst_seed_campaign_mean_absolute_log_error"],
                    "selected": row["model_id"] == selected,
                }
            )
    data = pd.DataFrame(rows)
    path = data_dir / "fig2_model_baselines.csv"
    data.to_csv(path, index=False, float_format="%.12g")
    outputs.append(path)

    fig, axes = plt.subplots(1, 2, figsize=(7.6, 4.75), sharey=True)
    model_order = list(MODEL_LABELS)
    for ax, prefix in zip(axes, (50, 100), strict=True):
        part = data.loc[data["prefix_p"].eq(prefix)].set_index("model_id").loc[model_order].reset_index()
        y = np.arange(len(part))
        colors = [COLORS["blue"] if flag else COLORS["light_grey"] for flag in part["selected"]]
        ax.barh(y, part["mean_seed_campaign_macro_MALE"], color=colors, height=0.62, edgecolor="none")
        ax.scatter(part["worst_seed_campaign_MALE"], y, marker="D", s=24, color=COLORS["red"], zorder=3, label="Worst seed × campaign")
        for yi, value in zip(y, part["mean_seed_campaign_macro_MALE"], strict=True):
            ax.text(value * 1.08, yi, f"{value:.2f}", va="center", ha="left", fontsize=7)
        ax.set_xscale("log")
        ax.set_xlim(0.45, 42)
        ax.set_yticks(y, part["model_label"])
        ax.grid(axis="x", which="major")
        ax.set_title(f"p{prefix}")
        selected_label = part.loc[part["selected"], "model_label"].iloc[0]
        ax.text(0.98, 0.98, f"Selected: {selected_label}", transform=ax.transAxes, ha="right", va="top", color=COLORS["blue"], weight="bold")
    axes[0].invert_yaxis()
    handles = [
        Line2D([0], [0], color=COLORS["blue"], lw=7, label="Mean across frozen seeds (selected model in blue)"),
        Line2D([0], [0], marker="D", color="none", markerfacecolor=COLORS["red"], markeredgecolor=COLORS["red"], label="Worst seed × campaign"),
    ]
    fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.53, 0.91), ncol=2, frameon=False)
    fig.suptitle("Seven predeclared model baselines under family-LODO", x=0.08, ha="left", weight="bold")
    fig.supxlabel("Campaign-macro absolute log error (lower is better; log scale)", y=0.02)
    fig.tight_layout(rect=(0, 0.07, 1, 0.84))
    save_figure(fig, output_dir, "fig2_model_baselines", outputs)


def build_risk_curve_data(scores: pd.DataFrame, outcomes: pd.DataFrame, h2: dict[str, Any]) -> tuple[pd.DataFrame, pd.DataFrame]:
    join_keys = ["source_family_id", "campaign_id", "physical_cell_id", "prefix_p"]
    outcome_cols = [*join_keys, "event_observed", "l80_cycle"]
    merged = scores.merge(outcomes[outcome_cols], on=join_keys, how="left", validate="many_to_one")
    if merged["event_observed"].isna().any():
        raise ValueError("H2 score rows failed to match outcomes")
    observed = merged.loc[merged["event_observed"].astype(bool)].copy()
    observed["absolute_log_error"] = absolute_log_lifetime_error(
        observed["l80_cycle"], observed["predicted_l80_cycle"]
    )

    grids = np.linspace(0.02, 1.0, 50)
    unit_curves: dict[tuple[int, str, int, str], tuple[np.ndarray, np.ndarray, float]] = {}
    aurc_rows: list[dict[str, Any]] = []
    group_keys = ["prefix_p", "model_seed", "source_family_id", "campaign_id"]
    for key, unit in observed.groupby(group_keys, sort=True):
        prefix, seed, family, campaign = key
        identities = (
            unit["source_family_id"].astype(str) + "\0" +
            unit["campaign_id"].astype(str) + "\0" +
            unit["physical_cell_id"].astype(str)
        ).tolist()
        tie = hashed_tie_breakers(identities, seed=TIE_BREAK_SEED)
        for method, column in METHOD_COLUMNS.items():
            curve = selective_risk_curve(
                unit["absolute_log_error"], unit[column], tie_breakers=tie, target_coverage=0.8
            )
            coverage = np.asarray(curve["selective_coverage"], dtype=float)
            risk = np.asarray(curve["accepted_risk"], dtype=float)
            unit_curves[(int(prefix), method, int(seed), str(family))] = (coverage, risk, float(curve["aurc"]))
            aurc_rows.append({"prefix_p": int(prefix), "method_id": method, "model_seed": int(seed), "source_family_id": family, "aurc": float(curve["aurc"])})

    aurc_units = pd.DataFrame(aurc_rows)
    macro_aurc = aurc_units.groupby(["prefix_p", "method_id", "model_seed"], as_index=False)["aurc"].mean()
    summary_rows: list[dict[str, Any]] = []
    curve_rows: list[dict[str, Any]] = []
    families = sorted(observed["source_family_id"].unique())
    seeds = sorted(int(value) for value in observed["model_seed"].unique())
    for prefix in (50, 100):
        for method in METHOD_COLUMNS:
            seed_curves: list[np.ndarray] = []
            for seed in seeds:
                family_curves = []
                for family in families:
                    coverage, risk, _ = unit_curves[(prefix, method, seed, family)]
                    family_curves.append(np.interp(grids, coverage, risk))
                seed_curves.append(np.mean(family_curves, axis=0))
            values = np.asarray(seed_curves)
            q25, median, q75 = np.quantile(values, [0.25, 0.5, 0.75], axis=0)
            for x, lo, mid, hi in zip(grids, q25, median, q75, strict=True):
                curve_rows.append({"prefix_p": prefix, "method_id": method, "selective_coverage": x, "risk_q25": lo, "risk_median": mid, "risk_q75": hi})

            seed_values = macro_aurc.loc[(macro_aurc["prefix_p"].eq(prefix)) & (macro_aurc["method_id"].eq(method)), "aurc"]
            recomputed = float(seed_values.median())
            official = float(h2["prefix_reports"][str(prefix)]["aggregate_reports"]["method_reports"][method]["median_seed_campaign_macro_aurc"])
            if not math.isclose(recomputed, official, rel_tol=0, abs_tol=1e-12):
                raise AssertionError(f"AURC mismatch p{prefix} {method}: {recomputed} vs {official}")
            summary_rows.append({"prefix_p": prefix, "method_id": method, "median_seed_campaign_macro_aurc": official})

        no_rejection = h2["prefix_reports"][str(prefix)]["aggregate_reports"]["no_rejection_seed_campaign_macro_reports"]
        summary_rows.append({
            "prefix_p": prefix,
            "method_id": "no_rejection",
            "median_seed_campaign_macro_aurc": float(np.median([row["campaign_macro_full_coverage_risk"] for row in no_rejection])),
        })
    return pd.DataFrame(curve_rows), pd.DataFrame(summary_rows)


def figure3_risk_coverage(curves: pd.DataFrame, aurc: pd.DataFrame, output_dir: Path, data_dir: Path, outputs: list[Path]) -> None:
    cpath = data_dir / "fig3_risk_coverage.csv"
    apath = data_dir / "fig3_aurc_summary.csv"
    curves.to_csv(cpath, index=False, float_format="%.12g")
    aurc.to_csv(apath, index=False, float_format="%.12g")
    outputs.extend([cpath, apath])

    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.7), sharey=False)
    for ax, prefix in zip(axes, (50, 100), strict=True):
        part = curves.loc[curves["prefix_p"].eq(prefix)]
        if prefix == 50:
            value = float(aurc.loc[(aurc["prefix_p"].eq(prefix)) & (aurc["method_id"].eq("joint_ambiguity_domain_uncertainty")), "median_seed_campaign_macro_aurc"].iloc[0])
            ax.set_facecolor("#F3F3F3")
            ax.text(
                0.5,
                0.58,
                "NON-IDENTIFIABLE\n1 unique score in every unit",
                transform=ax.transAxes,
                ha="center",
                va="center",
                fontsize=9,
                weight="bold",
                color="#555555",
            )
            ax.text(
                0.5,
                0.39,
                f"Four apparent curves coincide (AURC {value:.3f})\n"
                "Ordering comes only from the frozen identity hash\n"
                "Risk–coverage curve intentionally omitted",
                transform=ax.transAxes,
                ha="center",
                va="center",
                fontsize=7.2,
                color="#666666",
            )
            ax.set_ylim(0.46, 0.63)
        else:
            groups = [
                ("uncertainty_only", COLORS["blue"], "Uncertainty only"),
                ("joint_ambiguity_domain_uncertainty", COLORS["red"], "Joint = ambiguity = domain"),
            ]
            for method, color, label in groups:
                row = part.loc[part["method_id"].eq(method)]
                value = float(aurc.loc[(aurc["prefix_p"].eq(prefix)) & (aurc["method_id"].eq(method)), "median_seed_campaign_macro_aurc"].iloc[0])
                ax.fill_between(row["selective_coverage"], row["risk_q25"], row["risk_q75"], color=color, alpha=0.12)
                ax.plot(row["selective_coverage"], row["risk_median"], color=color, lw=1.8, label=f"{label} (AURC {value:.3f})")
        baseline = float(aurc.loc[(aurc["prefix_p"].eq(prefix)) & (aurc["method_id"].eq("no_rejection")), "median_seed_campaign_macro_aurc"].iloc[0])
        ax.axhline(baseline, color=COLORS["grey"], ls="--", lw=1.1, label=f"No-rejection risk ({baseline:.3f})")
        ax.axvline(0.8, color="#A0A0A0", ls=":", lw=0.9)
        ax.set_xlim(0.02, 1.0)
        ax.set_xlabel("Selective coverage")
        ax.set_ylabel("Accepted-set absolute log error")
        ax.set_title(f"p{prefix}")
        ax.grid(True)
        ax.legend(frameon=False, loc="best")
    fig.suptitle("Development risk–coverage under complete family shift", x=0.08, ha="left", weight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    save_figure(fig, output_dir, "fig3_risk_coverage", outputs)


def build_interval_points(predictions: pd.DataFrame, outcomes: pd.DataFrame, robustness: dict[str, Any]) -> pd.DataFrame:
    keys = ["source_family_id", "campaign_id", "physical_cell_id", "prefix_p"]
    merged = predictions.merge(outcomes[[*keys, "event_observed", "l80_cycle"]], on=keys, how="left", validate="many_to_one")
    observed = merged.loc[merged["event_observed"].astype(bool)].copy()
    observed["covered"] = observed["l80_cycle"].between(observed["lower_l80_cycle"], observed["upper_l80_cycle"], inclusive="both")
    observed["log_interval_width"] = np.log(observed["upper_l80_cycle"]) - np.log(observed["lower_l80_cycle"])
    unit = observed.groupby(["source_family_id", "campaign_id", "prefix_p", "model_seed"], as_index=False).agg(
        empirical_interval_coverage=("covered", "mean"),
        mean_log_interval_width=("log_interval_width", "mean"),
        observed_event_count=("physical_cell_id", "count"),
    )
    macro = unit.groupby(["prefix_p", "model_seed"], as_index=False).agg(
        empirical_interval_coverage=("empirical_interval_coverage", "mean"),
        mean_log_interval_width=("mean_log_interval_width", "mean"),
        observed_event_count=("observed_event_count", "sum"),
    )
    macro["source_family_id"] = "campaign_macro"
    macro["campaign_id"] = "campaign_macro"
    combined = pd.concat([unit, macro[unit.columns]], ignore_index=True)

    for prefix in (50, 100):
        baseline = next(row for row in robustness["frozen_seed_summaries"] if int(row["prefix_p"]) == prefix and row["scenario_id"] == "baseline_unperturbed")
        official_cov = float(baseline["frozen_seed_metric_summary"]["empirical_interval_coverage"]["mean"])
        official_width = float(baseline["frozen_seed_metric_summary"]["mean_log_interval_width"]["mean"])
        part = macro.loc[macro["prefix_p"].eq(prefix)]
        if not math.isclose(float(part["empirical_interval_coverage"].mean()), official_cov, abs_tol=1e-12):
            raise AssertionError(f"Interval coverage mismatch p{prefix}")
        if not math.isclose(float(part["mean_log_interval_width"].mean()), official_width, abs_tol=1e-12):
            raise AssertionError(f"Interval width mismatch p{prefix}")
    return combined


def figure4_interval_coverage(points: pd.DataFrame, output_dir: Path, data_dir: Path, outputs: list[Path]) -> None:
    path = data_dir / "fig4_interval_coverage_width.csv"
    points.to_csv(path, index=False, float_format="%.12g")
    outputs.append(path)

    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.55), sharey=True)
    marker_map = {"MATR_A123_FASTCHARGE": "o", "UCONN_ISU_ILCC_AGING": "s", "campaign_macro": "D"}
    color_map = {"MATR_A123_FASTCHARGE": COLORS["green"], "UCONN_ISU_ILCC_AGING": COLORS["purple"], "campaign_macro": COLORS["dark"]}
    for ax, prefix in zip(axes, (50, 100), strict=True):
        part = points.loc[points["prefix_p"].eq(prefix)]
        for family in marker_map:
            rows = part.loc[part["source_family_id"].eq(family)]
            ax.scatter(rows["mean_log_interval_width"], rows["empirical_interval_coverage"],
                       marker=marker_map[family], s=58 if family == "campaign_macro" else 30,
                       color=color_map[family], alpha=0.9 if family == "campaign_macro" else 0.65,
                       edgecolor="white", linewidth=0.4, zorder=3)
        macro = part.loc[part["source_family_id"].eq("campaign_macro")]
        ax.text(float(macro["mean_log_interval_width"].mean()) + 0.04, float(macro["empirical_interval_coverage"].mean()),
                f"macro {macro['empirical_interval_coverage'].mean():.3f}", va="center", fontsize=7.5, weight="bold")
        ax.axhline(0.9, color=COLORS["red"], ls="--", lw=1.2, label="Nominal 90%")
        ax.set_ylim(0, 1.02)
        xmin, xmax = part["mean_log_interval_width"].min(), part["mean_log_interval_width"].max()
        padding = max(0.08, (xmax - xmin) * 0.25)
        ax.set_xlim(xmin - padding, xmax + padding)
        ax.set_xlabel("Mean log-interval width")
        ax.set_ylabel("Empirical coverage")
        ax.set_title(f"p{prefix}")
        ax.grid(True)
    handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=COLORS["green"], label="MATR (LFP)"),
        Line2D([0], [0], marker="s", color="none", markerfacecolor=COLORS["purple"], label="ISU (NMC)"),
        Line2D([0], [0], marker="D", color="none", markerfacecolor=COLORS["dark"], label="Campaign macro"),
        Line2D([0], [0], color=COLORS["red"], ls="--", label="Nominal 90%"),
    ]
    axes[1].legend(handles=handles, frameon=False, loc="lower right")
    fig.suptitle("Source-calibrated 90% intervals under family shift", x=0.08, ha="left", weight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    save_figure(fig, output_dir, "fig4_interval_coverage_width", outputs)


def build_robustness_data(robustness: dict[str, Any]) -> pd.DataFrame:
    rows = []
    for row in robustness["frozen_seed_summaries"]:
        if row["scenario_id"] == "baseline_unperturbed":
            continue
        delta = row["frozen_seed_delta_from_baseline_summary"]
        rows.append(
            {
                "prefix_p": int(row["prefix_p"]),
                "scenario_id": row["scenario_id"],
                "mean_absolute_log_error_delta": float(delta["mean_absolute_log_l80_error"]["mean"]),
                "aurc_delta": float(delta["aurc"]["mean"]),
                "interval_coverage_delta": float(delta["empirical_interval_coverage"]["mean"]),
            }
        )
    return pd.DataFrame(rows)


def draw_heatmap(ax: plt.Axes, data: pd.DataFrame, value: str, title: str) -> None:
    matrix = np.asarray([
        [float(data.loc[(data["prefix_p"].eq(prefix)) & (data["scenario_id"].eq(scenario)), value].iloc[0]) for scenario in SCENARIO_ORDER]
        for prefix in (50, 100)
    ]) * 1000.0
    bound = max(abs(matrix.min()), abs(matrix.max()), 1e-6)
    image = ax.imshow(matrix, cmap="RdBu_r", vmin=-bound, vmax=bound, aspect="auto")
    ax.set_xticks(np.arange(len(SCENARIO_ORDER)), [SCENARIO_LABELS[item] for item in SCENARIO_ORDER])
    ax.tick_params(axis="x", labelrotation=35)
    for label in ax.get_xticklabels():
        label.set_horizontalalignment("right")
    ax.set_yticks([0, 1], ["p50", "p100"])
    ax.set_title(title)
    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            normalized = abs(matrix[i, j]) / bound
            color = "white" if normalized > 0.55 else COLORS["dark"]
            ax.text(j, i, format(matrix[i, j], "+.1f"), ha="center", va="center", fontsize=6.8, color=color)
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#B0B0B0")
        spine.set_linewidth(0.6)
    colorbar = plt.colorbar(image, ax=ax, fraction=0.046, pad=0.025)
    colorbar.ax.tick_params(labelsize=6.5)
    colorbar.set_label("Δ × 10⁻³", fontsize=6.8)


def figure5_robustness(robust_data: pd.DataFrame, stability_report: dict[str, Any], stability_summary: pd.DataFrame, output_dir: Path, data_dir: Path, outputs: list[Path]) -> None:
    rpath = data_dir / "fig5_robustness_deltas.csv"
    spath = data_dir / "fig5_decision_stability.csv"
    robust_data.to_csv(rpath, index=False, float_format="%.12g")
    min_jaccard = float(stability_summary["min_accepted_set_jaccard"].min())
    max_flip = float(stability_summary["max_decision_flip_rate"].max())
    estimable_fraction = stability_report["risk_rank_estimable_unit_count"] / stability_report["comparison_unit_count"]
    stability_data = pd.DataFrame([
        {"metric": "minimum_accepted_set_jaccard", "value": min_jaccard, "analysis_role": "post_result_supplementary"},
        {"metric": "maximum_decision_flip_rate", "value": max_flip, "analysis_role": "post_result_supplementary"},
        {"metric": "estimable_risk_rank_fraction", "value": estimable_fraction, "analysis_role": "post_result_supplementary"},
    ])
    stability_data.to_csv(spath, index=False, float_format="%.12g")
    outputs.extend([rpath, spath])

    fig = plt.figure(figsize=(10.6, 6.4))
    grid = fig.add_gridspec(2, 3, height_ratios=[1.0, 0.62], hspace=0.58, wspace=0.42)
    draw_heatmap(fig.add_subplot(grid[0, 0]), robust_data, "mean_absolute_log_error_delta", "A  Mean error Δ")
    draw_heatmap(fig.add_subplot(grid[0, 1]), robust_data, "aurc_delta", "B  AURC Δ")
    draw_heatmap(fig.add_subplot(grid[0, 2]), robust_data, "interval_coverage_delta", "C  Interval coverage Δ")

    ax = fig.add_subplot(grid[1, :])
    labels = ["Minimum accepted-set Jaccard", "Maximum decision flip rate", "Estimable rank correlation"]
    values = [min_jaccard, max_flip, estimable_fraction]
    colors = [COLORS["blue"], COLORS["light_grey"], COLORS["light_grey"]]
    y = np.arange(3)
    ax.barh(y, values, color=colors, height=0.48)
    ax.set_xlim(0, 1.02)
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.set_xlabel("Fraction across frozen perturbation comparisons")
    ax.grid(axis="x")
    ax.set_title("D  Decision identity (post-result supplementary)", loc="left")
    ax.text(0.5, 2, f"0 / {stability_report['comparison_unit_count']} units estimable", ha="center", va="center", fontsize=8, weight="bold")
    ax.text(1.0, 0, "1.00", ha="right", va="center", color="white", fontsize=8, weight="bold")
    ax.text(0.01, 1, "0.00", ha="left", va="center", fontsize=8, weight="bold")
    ax.text(0.0, -0.34, "Unchanged accept sets are mechanically stable because every joint-risk vector is constant; the same hash tie-break is reused.",
            transform=ax.transAxes, ha="left", va="top", fontsize=7.4, color="#555555")
    fig.suptitle("Frozen prefix perturbations: small average changes do not establish reliability", x=0.07, ha="left", weight="bold")
    fig.subplots_adjust(top=0.90, bottom=0.12, left=0.11, right=0.97)
    save_figure(fig, output_dir, "fig5_robustness_and_stability", outputs)


def figure6_failure_chain(h1: dict[str, Any], h2: dict[str, Any], stability_report: dict[str, Any], output_dir: Path, data_dir: Path, outputs: list[Path]) -> None:
    if h1["result_status"] != "not_estimable_constant_joint_risk_in_all_primary_units":
        raise AssertionError("Unexpected H1 status")
    failures = pd.DataFrame(
        [
            {"stage": "1", "diagnostic": "Complete family shift", "evidence": "2 development families; each fold trains on one source family", "implication": "Support is weak and chemistry is confounded"},
            {"stage": "2", "diagnostic": "Point prediction remains difficult", "evidence": "Campaign-macro MALE: p50 0.560; p100 0.667", "implication": "Low perturbation sensitivity cannot imply accuracy"},
            {"stage": "3", "diagnostic": "Risk score saturates", "evidence": "H1: 20/20 constant-score units; rank correlation N/E", "implication": "Selective ordering is not identifiable"},
            {"stage": "4", "diagnostic": "Threshold transfer degenerates", "evidence": "Source-threshold coverage frequently 0% or 100%", "implication": "Abstention action is unusable across families"},
            {"stage": "5", "diagnostic": "Intervals under-cover", "evidence": "Nominal 90% → empirical 62.8% (p50), 52.6% (p100)", "implication": "No cross-domain 90% guarantee"},
            {"stage": "6", "diagnostic": "Fail-closed governance", "evidence": f"Risk rank N/E in {stability_report['risk_rank_not_estimable_unit_count']}/{stability_report['comparison_unit_count']} perturbation units", "implication": "Preserve Tongji; redesign before confirmation"},
        ]
    )
    path = data_dir / "fig6_failure_modes.csv"
    failures.to_csv(path, index=False)
    outputs.append(path)

    fig, ax = plt.subplots(figsize=(7.4, 5.75))
    ax.set_axis_off()
    ax.set_title("Evidence map: observed diagnostics under complete family shift", loc="left", weight="bold", pad=10)
    y_positions = np.linspace(0.80, 0.08, len(failures))
    faces = ["#EEF5FA", "#EEF5FA", "#F7E9E5", "#F7E9E5", "#F7E9E5", "#FFF4DD"]
    edges = [COLORS["blue"], COLORS["blue"], COLORS["red"], COLORS["red"], COLORS["red"], COLORS["orange"]]
    for idx, (row, y, face, edge) in enumerate(zip(failures.to_dict("records"), y_positions, faces, edges, strict=True)):
        box_height = 0.115
        patch = FancyBboxPatch((0.04, y), 0.92, box_height, boxstyle="round,pad=0.010,rounding_size=0.015",
                               transform=ax.transAxes, facecolor=face, edgecolor=edge, linewidth=1.0)
        ax.add_patch(patch)
        ax.text(0.07, y + 0.088, f"{row['stage']}. {row['diagnostic']}", transform=ax.transAxes,
                ha="left", va="center", fontsize=8.5, weight="bold")
        ax.text(0.07, y + 0.052, row["evidence"], transform=ax.transAxes,
                ha="left", va="center", fontsize=7.2)
        ax.text(0.94, y + 0.018, row["implication"], transform=ax.transAxes,
                ha="right", va="center", fontsize=6.9, color="#555555", style="italic")
        if idx < len(failures) - 1:
            ax.plot(
                [0.50, 0.50],
                [y - 0.005, y_positions[idx + 1] + box_height + 0.005],
                transform=ax.transAxes,
                color="#999999",
                linewidth=0.9,
                linestyle=(0, (2, 3)),
            )
    ax.text(0.04, 0.01, "Rows are co-occurring audit findings; dotted connectors do not establish causation. Tongji remains untouched.",
            transform=ax.transAxes, ha="left", va="bottom", fontsize=7, color="#555555")
    save_figure(fig, output_dir, "fig6_failure_chain", outputs)


def build_manifest(workspace: Path, output_dir: Path, outputs: list[Path]) -> Path:
    manifest = {
        "schema_version": "lifetwin.week16_core_figures.v3",
        "artifact_date": ARTIFACT_DATE,
        "generation_time_policy": "omitted_for_deterministic_manifest_hashing",
        "analysis_role": "development_descriptive_and_explicit_post_result_supplement",
        "source_files": [
            {"path": relative, "bytes": (workspace / relative).stat().st_size, "sha256": expected}
            for relative, expected in SOURCE_HASHES.items()
        ],
        "generator": {
            "path": Path(__file__).resolve().relative_to(workspace).as_posix(),
            "sha256": sha256_file(Path(__file__).resolve()),
            "python": platform.python_version(),
            "matplotlib": matplotlib.__version__,
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "platform": platform.platform(),
        },
        "outputs": [
            {"path": path.relative_to(output_dir).as_posix(), "bytes": path.stat().st_size, "sha256": sha256_file(path)}
            for path in sorted(outputs)
        ],
        "assertions": {
            "tongji_input_read": False,
            "tongji_truth_read": False,
            "tongji_scored": False,
            "right_censored_rows_point_scored": False,
            "development_families_campaign_macro_aggregated": True,
            "h2_aurc_recomputed_matches_formal_report": True,
            "interval_summary_matches_formal_robustness_baseline": True,
            "original_outputs_overwritten": False,
            "post_result_decision_stability_labeled": True,
        },
    }
    path = output_dir / "figure_manifest.json"
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    workspace = args.workspace.resolve()
    output_dir = args.output_dir.resolve()
    if output_dir.exists():
        raise FileExistsError(f"Output directory already exists: {output_dir}")
    if platform.system() == "Windows" and len(str(output_dir / "fig5_robustness_and_stability.png")) >= 260:
        raise ValueError("Use a shorter output directory on Windows")

    validate_sources(workspace)
    output_dir.mkdir(parents=True)
    data_dir = output_dir / "data"
    data_dir.mkdir()
    configure_style()

    base = workspace / "research/early_cycle_shift/authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/formal_development_v0"
    selection = load_json(base / "lodo_v1/selection_record.json")
    h1 = load_json(base / "analysis_v3/h1_report.json")
    h2 = load_json(base / "analysis_v3/h2_development_report.json")
    robustness = load_json(base / "robustness_v1/robustness_report.json")
    stability_dir = workspace / "research/early_cycle_shift/week16_outputs/decision_stability_v1_a2"
    stability_report = load_json(stability_dir / "decision_stability_report.json")
    stability_summary = pd.read_csv(stability_dir / "decision_stability_summary.csv")
    outcomes = pd.read_csv(base / "prepared_inputs_v1/outcomes.csv")
    scores = pd.read_csv(base / "analysis_v3/truth_free/h2_risk_scores.csv")
    predictions = pd.read_csv(base / "analysis_v3/truth_free/lodo_predictions.csv")

    outputs: list[Path] = []
    figure1_evidence_roles(output_dir, data_dir, outputs)
    figure2_model_baselines(selection, output_dir, data_dir, outputs)
    curves, aurc = build_risk_curve_data(scores, outcomes, h2)
    figure3_risk_coverage(curves, aurc, output_dir, data_dir, outputs)
    interval_points = build_interval_points(predictions, outcomes, robustness)
    figure4_interval_coverage(interval_points, output_dir, data_dir, outputs)
    robustness_data = build_robustness_data(robustness)
    figure5_robustness(robustness_data, stability_report, stability_summary, output_dir, data_dir, outputs)
    figure6_failure_chain(h1, h2, stability_report, output_dir, data_dir, outputs)
    manifest_path = build_manifest(workspace, output_dir, outputs)

    print(json.dumps(
        {
            "output_dir": str(output_dir),
            "figure_files": len([path for path in outputs if path.suffix in {'.png', '.svg', '.pdf'}]),
            "data_files": len([path for path in outputs if path.parent == data_dir]),
            "manifest_sha256": sha256_file(manifest_path),
        },
        ensure_ascii=False, indent=2,
    ))


if __name__ == "__main__":
    main()
