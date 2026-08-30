"""Build A74R10 presentation-polished manuscript figures.

Presentation-only regeneration from the same frozen A74 attribution payload
used by the A74R2/A74R8/A74R9 assets. Changes versus the earlier assets:

- serif figure fonts (DejaVu Serif) matching the serif body text;
- in-figure bold declarative titles/suptitles removed (captions carry them);
- in-figure prose sentences removed (fig1 footer, fig3 disclaimer block,
  fig4 bottom note) — they already live in the captions;
- fig2 labels only the two decisive reversals (Farasis, MATR) plus the
  Michigan ``reject`` marker; near-zero ISU/RWTH bars are unlabeled and
  their exact values remain in Table 2;
- fig3 gains a sixth substantive panel (coverage-accuracy trade-off over
  the same eight frozen margins) replacing the former empty disclaimer
  cell.

No scientific computation, no new numbers, no overwrite of earlier asset
directories. Outputs go to manuscript/a74r10_assets/.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
A74_PATH = ROOT / (
    "research/early_cycle_shift/q1_v2_outputs/a74_attribution_ablation_a1/"
    "attribution_ablation.json"
)
OUT_DIR = ROOT / "research/early_cycle_shift/manuscript/a74r10_assets"

PRIMARY = "#2166AC"
DIRECT = "#B2182B"
NEUTRAL = "#4D4D4D"
LIGHT = "#D9D9D9"
POSITIVE = "#1B7837"
NEGATIVE = "#762A83"

plt.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["DejaVu Serif"],
        "mathtext.fontset": "dejavuserif",
        "axes.titlesize": 10.5,
        "axes.labelsize": 9.5,
        "xtick.labelsize": 9.0,
        "ytick.labelsize": 9.0,
        "legend.fontsize": 8.5,
    }
)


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


def _save_figure(fig: plt.Figure, stem: str) -> list[Path]:
    paths = []
    for suffix in ("png", "pdf", "svg"):
        path = OUT_DIR / f"{stem}.{suffix}"
        kwargs: dict[str, Any] = {"bbox_inches": "tight"}
        if suffix == "png":
            # Opaque RGB at 600 dpi metadata, matching the A74R9 validator
            # convention (RGBA transparency is flattened onto white).
            kwargs["dpi"] = 600
            kwargs["facecolor"] = "white"
        fig.savefig(path, **kwargs)
        paths.append(path)
        if suffix == "png":
            with Image.open(path) as img:
                if img.mode != "RGB":
                    background = Image.new("RGB", img.size, (255, 255, 255))
                    background.paste(img, mask=img.split()[-1] if img.mode == "RGBA" else None)
                    background.save(path, dpi=(600, 600))
    plt.close(fig)
    return paths


def _fig1_data_flow(data: dict[str, Any]) -> list[Path]:
    flow = data["RWTH_all_pair_flow"]
    fig, ax = plt.subplots(figsize=(12.0, 3.4))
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
    return _save_figure(fig, "fig1_data_flow_a74r10")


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
    # Only the two decisive reversals keep printed values; the near-zero
    # ISU/RWTH differences are reported in Table 2.
    labeled = {"Farasis", "MATR"}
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
        for xi, (label_text, value) in enumerate(zip(labels, values, strict=True)):
            is_nan = np.isnan(value)
            if is_nan:
                label = "reject"
            elif label_text not in labeled:
                continue
            else:
                label = f"{value:+.3f}"
            y = 0 if is_nan else value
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
    return _save_figure(fig, "fig2_source_reversal_a74r10")


def _fig3_margin_sensitivity(data: dict[str, Any]) -> list[Path]:
    records = [
        record
        for record in data["margin_sensitivity_records"]
        if record["dataset"] == "RWTH_holdout"
    ]
    records.sort(key=lambda record: record["margin"])
    margins = np.asarray([record["margin"] for record in records])
    coverage = np.asarray(
        [record["coverage_of_identifiable_pairs"] for record in records]
    )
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
            ax.plot(margins, coverage, color=NEUTRAL, marker="o", label="Issued coverage")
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
        ax.set_title(title)
        ax.set_xlabel("Issuance margin |p − 0.5|")
        if ylim is not None:
            ax.set_ylim(*ylim)
        ax.grid(color=LIGHT, linewidth=0.6)
        ax.set_axisbelow(True)
        ax.legend(frameon=False)
    # Sixth substantive panel: coverage-accuracy trade-off over the same
    # frozen margins (re-plotting of existing values, no new computation).
    tradeoff_ax = axes.ravel()[-1]
    for model, color, marker, label in (
        ("primary", PRIMARY, "o", "Primary / pooled logistic"),
        ("direct_pos5", DIRECT, "s", "Direct position-5"),
    ):
        tradeoff_ax.plot(
            coverage,
            [record["models"][model]["accuracy"] for record in records],
            color=color,
            marker=marker,
            label=label,
        )
    for annotate_at in (0.00, 0.05, 0.10, 0.20, 0.40):
        index = int(np.where(np.isclose(margins, annotate_at))[0][0])
        at_right_edge = np.isclose(coverage[index], 1.0)
        tradeoff_ax.annotate(
            f"{annotate_at:.2f}",
            (coverage[index], records[index]["models"]["primary"]["accuracy"]),
            xytext=(-4 if at_right_edge else 4, -10 if not at_right_edge else 6),
            textcoords="offset points",
            ha="right" if at_right_edge else "left",
            fontsize=8.0,
            color=NEUTRAL,
        )
    tradeoff_ax.set_title("Accuracy vs. coverage")
    tradeoff_ax.set_xlabel("Coverage of identifiable pairs")
    tradeoff_ax.set_ylabel("Accuracy")
    tradeoff_ax.set_xlim(-0.02, 1.04)
    tradeoff_ax.grid(color=LIGHT, linewidth=0.6)
    tradeoff_ax.set_axisbelow(True)
    tradeoff_ax.legend(frameon=False, loc="lower right")
    return _save_figure(fig, "fig3_rwth_margin_sensitivity_a74r10")


def _fig4_sealed_chronology() -> list[Path]:
    fig, ax = plt.subplots(figsize=(12.0, 4.2))
    ax.set_xlim(0, 10)
    ax.set_ylim(-0.8, 1.8)
    ax.set_yticks(
        [0, 1],
        ["Tongji\n(model generation A63)", "RWTH\n(model generation A67)"],
    )
    ax.set_xticks([])
    ax.tick_params(axis="y", length=0)
    ax.spines[["top", "right", "bottom", "left"]].set_visible(False)
    lanes = {
        0: [
            (1.0, "A63\nprediction commitment", PRIMARY, "o"),
            (4.0, "A64\ntruth opened", NEUTRAL, "s"),
            (7.3, "Committed outcome retained\ngate failed; holdout consumed", NEGATIVE, "D"),
        ],
        1: [
            (1.0, "A67\nmodel frozen", PRIMARY, "o"),
            (3.4, "A71R3\npredictions committed", PRIMARY, "o"),
            (6.1, "A72R2\ntruth opened", NEUTRAL, "s"),
            (8.5, "Committed outcome retained\ntask gate passed", POSITIVE, "D"),
        ],
    }
    for y, points in lanes.items():
        ax.hlines(y, points[0][0], points[-1][0], color=LIGHT, lw=4, zorder=1)
        for x, label, color, marker in points:
            ax.scatter(
                [x], [y], s=90, color=color, marker=marker,
                edgecolor="white", zorder=2,
            )
            ax.text(x, y + 0.18, label, ha="center", va="bottom", fontsize=9)
    return _save_figure(fig, "fig4_pretruth_commitment_chronology_a74r10")


def build() -> dict[str, Any]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    data = _load_json(A74_PATH)

    outputs: list[Path] = []
    outputs.extend(_fig1_data_flow(data))
    outputs.extend(_fig2_source_reversal(data))
    outputs.extend(_fig3_margin_sensitivity(data))
    outputs.extend(_fig4_sealed_chronology())

    manifest = {
        "schema_version": "lifetwin.manuscript.a74r10.assets.v1",
        "status": "completed_presentation_only_figure_polish_no_new_scientific_analysis",
        "source": {
            "path": A74_PATH.relative_to(ROOT).as_posix(),
            "sha256": _sha256(A74_PATH),
            "run_id": data["run_id"],
        },
        "presentation_changes": [
            "serif fonts (DejaVu Serif) matching serif body text",
            "in-figure bold declarative titles removed",
            "in-figure prose sentences removed (moved to captions)",
            "fig2 value labels restricted to Farasis, MATR, and Michigan reject",
            "fig3 sixth panel is a coverage-accuracy re-plot of frozen values",
        ],
        "outputs": [
            {
                "path": path.relative_to(ROOT).as_posix(),
                "bytes": path.stat().st_size,
                "sha256": _sha256(path),
            }
            for path in outputs
        ],
        "superseded_assets": {
            "fig1": "a74r8_assets/fig1_data_flow_a74r8.png",
            "fig2": "a74r2_assets/fig2_source_reversal.png",
            "fig3": "a74r2_assets/fig3_rwth_margin_sensitivity.png",
            "fig4": "a74r9_assets/fig4_pretruth_commitment_chronology_a74r9.png",
        },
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
