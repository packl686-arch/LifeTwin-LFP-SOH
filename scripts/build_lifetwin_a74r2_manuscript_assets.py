from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
A74_PATH = ROOT / (
    "research/early_cycle_shift/q1_v2_outputs/a74_attribution_ablation_a1/"
    "attribution_ablation.json"
)
OUT_DIR = ROOT / "research/early_cycle_shift/manuscript/a74r2_assets"

PRIMARY = "#2166AC"
DIRECT = "#B2182B"
NEUTRAL = "#4D4D4D"
LIGHT = "#D9D9D9"
POSITIVE = "#1B7837"
NEGATIVE = "#762A83"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise TypeError(f"expected object: {path}")
    return value


def _fmt(value: Any) -> Any:
    if value is None:
        return "NA"
    if isinstance(value, float):
        return f"{value:.8f}"
    return value


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: _fmt(row.get(key)) for key in fieldnames})


def _flatten_record(record: dict[str, Any], *, include_margin: bool) -> dict[str, Any]:
    primary = record["models"]["primary"]
    direct = record["models"]["direct_pos5"]
    rf = record["models"]["random_forest"]
    paired = record["primary_paired_comparisons"]["direct_pos5"]
    row: dict[str, Any] = {
        "dataset": record["dataset"],
        "source_family_id": record["source_family_id"],
        "same_pair_count": record["same_pair_identity_count"],
        "primary_status": primary["status"],
        "primary_accuracy": primary["accuracy"],
        "direct_accuracy": direct["accuracy"],
        "rf_accuracy": rf["accuracy"],
        "primary_auc": primary["auc"],
        "direct_auc": direct["auc"],
        "rf_auc": rf["auc"],
        "primary_log_loss": primary["log_loss"],
        "direct_log_loss": direct["log_loss"],
        "rf_log_loss": rf["log_loss"],
        "primary_brier": primary["brier_score"],
        "direct_brier": direct["brier_score"],
        "rf_brier": rf["brier_score"],
        "primary_minus_direct_accuracy": paired["primary_minus_comparator_accuracy"],
        "primary_minus_direct_auc": paired["primary_minus_comparator_auc"],
        "direct_minus_primary_log_loss": paired["comparator_minus_primary_log_loss"],
        "direct_minus_primary_brier": paired["comparator_minus_primary_brier"],
    }
    if include_margin:
        row.update(
            {
                "margin": record["margin"],
                "identifiable_pair_count": record["identifiable_pair_count"],
                "accepted_pair_count": record["accepted_pair_count"],
                "coverage": record["coverage_of_identifiable_pairs"],
                "margin_0p10_is_post_result": record["margin_0p10_is_post_result"],
            }
        )
    else:
        row.update(
            {
                "fixed_margin": record["fixed_margin"],
                "stratum_kind": record["stratum_kind"],
                "stratum_value": record["stratum_value"],
            }
        )
    return row


def _save_figure(fig: plt.Figure, stem: str) -> list[Path]:
    paths = []
    for suffix in ("png", "pdf", "svg"):
        path = OUT_DIR / f"{stem}.{suffix}"
        kwargs: dict[str, Any] = {"bbox_inches": "tight"}
        if suffix == "png":
            kwargs["dpi"] = 320
        fig.savefig(path, **kwargs)
        paths.append(path)
    plt.close(fig)
    return paths


def _fig1_data_flow(data: dict[str, Any]) -> list[Path]:
    flow = data["RWTH_all_pair_flow"]
    fig, ax = plt.subplots(figsize=(12.0, 4.5))
    ax.set_axis_off()
    boxes = [
        (0.02, "4 development\nfamilies\n480 at-risk cells"),
        (0.21, "A67 model freeze\n25,943 pair rows\n9 prefix features"),
        (0.40, "A71R3 commitment\n48 RWTH cells\n1,128 pair scores"),
        (0.60, f"Issuance at 0.10\n{flow['fixed_margin_accepted_pair_count']} accepted\n310 rejected"),
        (0.79, f"Truth identifiability\n{flow['fixed_margin_accepted_identifiable_pair_count']} scored\n{flow['fixed_margin_accepted_unidentifiable_pair_count']} unscored"),
    ]
    for index, (x, text) in enumerate(boxes):
        ax.text(
            x,
            0.56,
            text,
            ha="left",
            va="center",
            fontsize=10.5,
            color="white" if index in (1, 2) else "black",
            bbox={
                "boxstyle": "round,pad=0.55",
                "facecolor": PRIMARY if index in (1, 2) else "#F2F2F2",
                "edgecolor": NEUTRAL,
                "linewidth": 1.0,
            },
        )
        if index < len(boxes) - 1:
            ax.annotate(
                "",
                xy=(x + 0.175, 0.56),
                xytext=(x + 0.145, 0.56),
                arrowprops={"arrowstyle": "->", "color": NEUTRAL, "lw": 1.4},
            )
    ax.text(
        0.5,
        0.12,
        "Performance is computed only after source support, issuance, and interval-order identifiability are resolved.",
        ha="center",
        va="center",
        fontsize=10,
        color=NEUTRAL,
    )
    ax.set_title(
        "From heterogeneous test campaigns to committed, identifiable pair scores",
        fontsize=13,
        weight="bold",
        pad=12,
    )
    return _save_figure(fig, "fig1_data_flow")


def _fig2_source_reversal(data: dict[str, Any]) -> list[Path]:
    records = data["same_pair_source_records"]
    order = [
        "FARASIS_COMMERCIAL_NMC",
        "MATR_A123_FASTCHARGE",
        "MICHIGAN_BATTERY_LAB_NMC",
        "UCONN_ISU_ILCC_AGING",
        "RWTH_NMC",
    ]
    labels = ["Farasis", "MATR", "Michigan", "ISU", "RWTH"]
    indexed = {record["source_family_id"]: record for record in records}
    metrics = [
        ("accuracy", "Primary − direct accuracy", "higher is better"),
        ("auc", "Primary − direct AUC", "higher is better"),
        ("log_loss", "Primary − direct log loss", "lower is better"),
        ("brier_score", "Primary − direct Brier score", "lower is better"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 7.5), constrained_layout=True)
    for ax, (metric, title, direction) in zip(axes.ravel(), metrics, strict=True):
        values = []
        for source in order:
            record = indexed[source]
            p = record["models"]["primary"][metric]
            d = record["models"]["direct_pos5"][metric]
            values.append(np.nan if p is None or d is None else p - d)
        colors = []
        for value in values:
            if np.isnan(value):
                colors.append(LIGHT)
            elif (metric in ("accuracy", "auc") and value >= 0) or (
                metric in ("log_loss", "brier_score") and value <= 0
            ):
                colors.append(POSITIVE)
            else:
                colors.append(NEGATIVE)
        x = np.arange(len(labels))
        ax.axhline(0.0, color=NEUTRAL, lw=1.0)
        ax.bar(x, np.nan_to_num(values), color=colors, width=0.68)
        for xi, value in zip(x, values, strict=True):
            label = "reject" if np.isnan(value) else f"{value:+.3f}"
            y = 0 if np.isnan(value) else value
            ax.annotate(
                label,
                (xi, y),
                xytext=(0, 5 if y >= 0 else -14),
                textcoords="offset points",
                ha="center",
                fontsize=8.5,
            )
        ax.set_xticks(x, labels, rotation=20, ha="right")
        ax.set_title(f"{title}\n({direction})", fontsize=10.5)
        ax.grid(axis="y", color=LIGHT, linewidth=0.6)
        ax.set_axisbelow(True)
    fig.suptitle(
        "Source-dependent reversal relative to the fair direct position-5 baseline (margin 0.10)",
        fontsize=13,
        weight="bold",
    )
    return _save_figure(fig, "fig2_source_reversal")


def _fig3_margin_sensitivity(data: dict[str, Any]) -> list[Path]:
    records = [
        record
        for record in data["margin_sensitivity_records"]
        if record["dataset"] == "RWTH_holdout"
    ]
    records.sort(key=lambda record: record["margin"])
    margins = np.asarray([record["margin"] for record in records])
    fig, axes = plt.subplots(3, 2, figsize=(11.5, 10.0), constrained_layout=True)
    panels = [
        ("coverage", "Coverage of identifiable pairs", (0.0, 1.04)),
        ("accuracy", "Accuracy", (0.86, 1.01)),
        ("auc", "AUC", (0.94, 1.005)),
        ("log_loss", "Log loss", None),
        ("brier_score", "Brier score", None),
    ]
    for ax, (metric, title, ylim) in zip(axes.ravel(), panels, strict=False):
        ax.axvline(0.10, color=NEUTRAL, linestyle="--", lw=1.0)
        if metric == "coverage":
            ax.plot(
                margins,
                [record["coverage_of_identifiable_pairs"] for record in records],
                color=NEUTRAL,
                marker="o",
                label="Issued coverage",
            )
        else:
            for model, color, marker, label in (
                ("primary", PRIMARY, "o", "Primary / pooled logistic"),
                ("direct_pos5", DIRECT, "s", "Direct position-5"),
            ):
                ax.plot(
                    margins,
                    [record["models"][model][metric] for record in records],
                    color=color,
                    marker=marker,
                    label=label,
                )
        ax.set_title(title, fontsize=10.5)
        ax.set_xlabel("Issuance margin |p − 0.5|")
        if ylim is not None:
            ax.set_ylim(*ylim)
        ax.grid(color=LIGHT, linewidth=0.6)
        ax.set_axisbelow(True)
        ax.legend(frameon=False, fontsize=8.5)
    axes.ravel()[-1].set_axis_off()
    axes.ravel()[-1].text(
        0.5,
        0.58,
        "Margin 0.10 was selected\nafter development results were seen.\n\nHigher margins select easier pairs;\nthis is not model-specific value-add.",
        ha="center",
        va="center",
        fontsize=11,
        color=NEUTRAL,
    )
    fig.suptitle(
        "RWTH issuance margin trades coverage for easier accepted pairs",
        fontsize=13,
        weight="bold",
    )
    return _save_figure(fig, "fig3_rwth_margin_sensitivity")


def _fig4_sealed_chronology() -> list[Path]:
    fig, ax = plt.subplots(figsize=(12.0, 4.8))
    ax.set_xlim(0, 10)
    ax.set_ylim(-0.8, 1.8)
    ax.set_yticks([0, 1], ["Tongji\nmodel generation A63", "RWTH\nmodel generation A67"])
    ax.set_xticks([])
    ax.spines[["top", "right", "bottom", "left"]].set_visible(False)
    lanes = {
        0: [
            (1.0, "A63\nprediction commitment", PRIMARY),
            (4.0, "A64\ntruth opened", NEUTRAL),
            (7.3, "Gate failed\nconsumed holdout", NEGATIVE),
        ],
        1: [
            (1.0, "A67\nmodel frozen", PRIMARY),
            (3.4, "A71R3\npredictions committed", PRIMARY),
            (6.1, "A72R2\ntruth opened", NEUTRAL),
            (8.5, "Task gate passed\nno clear model value-add", POSITIVE),
        ],
    }
    for y, points in lanes.items():
        ax.hlines(y, points[0][0], points[-1][0], color=LIGHT, lw=4, zorder=1)
        for x, label, color in points:
            ax.scatter([x], [y], s=90, color=color, edgecolor="white", zorder=2)
            ax.text(x, y + 0.18, label, ha="center", va="bottom", fontsize=9)
    ax.text(
        5.0,
        -0.55,
        "Both sequences committed predictions before truth. They used different frozen model generations and are not a head-to-head efficacy comparison.",
        ha="center",
        fontsize=9.5,
        color=NEUTRAL,
    )
    ax.set_title(
        "Two process-sealed internal holdout sequences: one failed, one passed the task gate",
        fontsize=13,
        weight="bold",
        pad=12,
    )
    return _save_figure(fig, "fig4_sealed_holdout_chronology")


def build() -> dict[str, Any]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    data = _load_json(A74_PATH)

    margin_rows = [
        _flatten_record(record, include_margin=True)
        for record in data["margin_sensitivity_records"]
    ]
    margin_fields = [
        "dataset",
        "source_family_id",
        "margin",
        "identifiable_pair_count",
        "accepted_pair_count",
        "coverage",
        "margin_0p10_is_post_result",
        "same_pair_count",
        "primary_status",
        "primary_accuracy",
        "direct_accuracy",
        "rf_accuracy",
        "primary_auc",
        "direct_auc",
        "rf_auc",
        "primary_log_loss",
        "direct_log_loss",
        "rf_log_loss",
        "primary_brier",
        "direct_brier",
        "rf_brier",
        "primary_minus_direct_accuracy",
        "primary_minus_direct_auc",
        "direct_minus_primary_log_loss",
        "direct_minus_primary_brier",
    ]
    margin_path = OUT_DIR / "table_s1_all_margin_records.csv"
    _write_csv(margin_path, margin_fields, margin_rows)

    difficulty_rows = [
        _flatten_record(record, include_margin=False)
        for record in data["pair_difficulty_records"]
    ]
    difficulty_fields = [
        "dataset",
        "source_family_id",
        "fixed_margin",
        "stratum_kind",
        "stratum_value",
        "same_pair_count",
        "primary_status",
        "primary_accuracy",
        "direct_accuracy",
        "rf_accuracy",
        "primary_auc",
        "direct_auc",
        "rf_auc",
        "primary_log_loss",
        "direct_log_loss",
        "rf_log_loss",
        "primary_brier",
        "direct_brier",
        "rf_brier",
        "primary_minus_direct_accuracy",
        "primary_minus_direct_auc",
        "direct_minus_primary_log_loss",
        "direct_minus_primary_brier",
    ]
    difficulty_path = OUT_DIR / "table_s2_all_difficulty_records.csv"
    _write_csv(difficulty_path, difficulty_fields, difficulty_rows)

    outputs = [margin_path, difficulty_path]
    outputs.extend(_fig1_data_flow(data))
    outputs.extend(_fig2_source_reversal(data))
    outputs.extend(_fig3_margin_sensitivity(data))
    outputs.extend(_fig4_sealed_chronology())

    manifest = {
        "schema_version": "lifetwin.manuscript.a74r2.assets.v1",
        "status": "completed_manuscript_assets_no_new_scientific_analysis",
        "source": {
            "path": A74_PATH.relative_to(ROOT).as_posix(),
            "sha256": _sha256(A74_PATH),
            "run_id": data["run_id"],
        },
        "margin_record_count": len(margin_rows),
        "difficulty_record_count": len(difficulty_rows),
        "outputs": [
            {
                "path": path.relative_to(ROOT).as_posix(),
                "bytes": path.stat().st_size,
                "sha256": _sha256(path),
            }
            for path in outputs
        ],
        "scientific_evidence_increment": 0,
        "new_model_fit_or_statistical_test": False,
    }
    manifest_path = OUT_DIR / "asset_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return manifest


def main() -> int:
    manifest = build()
    print(json.dumps(manifest, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
