from __future__ import annotations

import argparse
from pathlib import Path


FIGURE_INSERTIONS = (
    (
        "A 100-cell \\(p=50\\) and 78-cell \\(p=100\\) Tongji multi-chemistry prefix package had passed a separate process-sealing and schema audit. It was reserved as a candidate untouched holdout. Neither its model input, individual outcomes, nor scoring results were opened in the present study. It therefore contributed no fitted parameters, model choices, thresholds, or reported performance numbers.\n",
        "A 100-cell \\(p=50\\) and 78-cell \\(p=100\\) Tongji multi-chemistry prefix package had passed a separate process-sealing and schema audit. It was reserved as a candidate untouched holdout. Neither its model input, individual outcomes, nor scoring results were opened in the present study. It therefore contributed no fitted parameters, model choices, thresholds, or reported performance numbers.\n\n"
        "![Figure 1: Evidence roles and access boundaries](../week16_outputs/core_figures_v4_a1/fig1_evidence_roles.png)\n\n"
        "**Figure 1. Evidence roles and access boundaries.** MATR LFP/graphite and ISU-ILCC NMC/graphite were the two development source families; counts are landmark-specific, while event counts denote observed-\\(L_{80}\\) complete cases used for point evaluation. Failed qualification sources remained excluded. The Tongji package remained untouched: no model input, truth, or score was opened. Arrows show workflow and access roles, not a causal model.\n",
    ),
    (
        "The extreme ridge, elastic-net, and AFT errors were retained. They indicate unstable cross-family extrapolation in this small two-family design; they do not establish that these model classes are generally unsuitable for battery lifetime analysis. Likewise, the AFT candidate's poor point score does not negate its censoring-aware likelihood role. It only shows that this implementation did not transfer well between these two sources.\n",
        "The extreme ridge, elastic-net, and AFT errors were retained. They indicate unstable cross-family extrapolation in this small two-family design; they do not establish that these model classes are generally unsuitable for battery lifetime analysis. Likewise, the AFT candidate's poor point score does not negate its censoring-aware likelihood role. It only shows that this implementation did not transfer well between these two sources.\n\n"
        "![Figure 2: Seven predeclared model baselines](../week16_outputs/core_figures_v4_a1/fig2_model_baselines.png)\n\n"
        "**Figure 2. Seven predeclared model baselines under family-LODO.** Bars are campaign-macro mean absolute log error averaged over five frozen seeds; orange diamonds are the worst seed-by-campaign values, and blue marks the model selected separately at each landmark. Lower is better on the logarithmic x-axis. Point errors use observed-\\(L_{80}\\) complete cases; right-censored rows entered only the log-normal AFT likelihood and were not point-scored. MALE is an absolute log error, so large values indicate multiplicative extrapolation failure rather than a small cycle-count deviation.\n",
    ),
    (
        "Taken together, the development evidence did not support H2. This is a development conclusion; no untouched-holdout H2 score was generated.\n",
        "Taken together, the development evidence did not support H2. This is a development conclusion; no untouched-holdout H2 score was generated.\n\n"
        "![Figure 3: Development risk coverage](../week16_outputs/core_figures_v4_a1/fig3_risk_coverage.png)\n\n"
        "**Figure 3. Development risk--coverage behaviour on observed-\\(L_{80}\\) complete cases.** Curves aggregate campaign risk across the frozen model seeds; shaded bands show the across-seed range. At \\(p=50\\), all four non-random scores had one unique value per unit, so their apparent ordering was non-identifiable and came only from the frozen identity-hash tie-break; the pseudo-curve is intentionally omitted. At \\(p=100\\), uncertainty-only and the tied joint/ambiguity/domain scores are shown, with the dotted line marking requested 80% coverage and the dashed line showing no-rejection risk. These are two-family development diagnostics, not holdout confirmation.\n",
    ),
    (
        "These values are empirical complete-case results only. They do not satisfy, and were not presented as, a formal cross-domain conformal guarantee.\n",
        "These values are empirical complete-case results only. They do not satisfy, and were not presented as, a formal cross-domain conformal guarantee.\n\n"
        "![Figure 4: Source calibrated interval coverage](../week16_outputs/core_figures_v4_a1/fig4_interval_coverage_width.png)\n\n"
        "**Figure 4. Source-calibrated nominal 90% interval coverage and width.** Each coloured point is a held-out source-family by frozen-seed estimate on observed-\\(L_{80}\\) complete cases; black diamonds are campaign-macro values. The orange horizontal line is nominal 90% coverage. Width is measured on the log-lifetime scale. Family and seed are descriptive units within the same two observed campaigns, so the figure does not provide source-population inference or a distribution-free guarantee under arbitrary shift.\n",
    ),
    (
        "The perturbation analysis therefore supports only the statement that **mean metrics changed little within the frozen perturbation range**. It cannot establish accurate lifetime prediction, useful abstention, adequate interval calibration, robustness to new families, or operational reliability. A pipeline can be stably poor.\n",
        "The perturbation analysis therefore supports only the statement that **mean metrics changed little within the frozen perturbation range**. It cannot establish accurate lifetime prediction, useful abstention, adequate interval calibration, robustness to new families, or operational reliability. A pipeline can be stably poor.\n\n"
        "![Figure 5: Frozen perturbation and decision audit](../week16_outputs/core_figures_v4_a1/fig5_robustness_and_stability.png)\n\n"
        "**Figure 5. Frozen-prefix perturbation and post-result decision audit.** Panels A--C show changes from the unperturbed baseline in mean absolute log error, AURC, and empirical interval coverage; annotated values and colour bars are deltas multiplied by \\(10^{-3}\\), aggregated over the frozen family--cell--landmark and seed structure. Panel D is a post-result supplement: Jaccard 1 and zero decision flips occurred because every joint-risk vector was constant and the same hash tie-break was reused; risk-rank correlation was not estimable in 700/700 comparisons. Small average deltas therefore do not establish reliability.\n",
    ),
    (
        "Accordingly, we stopped the old H2 confirmation path before opening the untouched Tongji candidate input or outcomes. This was a scientific fail-closed decision, not a missing-authorization event. The present evidence supports an auditable account of failure modes under complete dataset shift; it does not support superiority of the proposed joint score or external validation of the lifetime predictor.\n",
        "Accordingly, we stopped the old H2 confirmation path before opening the untouched Tongji candidate input or outcomes. This was a scientific fail-closed decision, not a missing-authorization event. The present evidence supports an auditable account of failure modes under complete dataset shift; it does not support superiority of the proposed joint score or external validation of the lifetime predictor.\n\n"
        "![Figure 6: Non-causal evidence map](../week16_outputs/core_figures_v4_a1/fig6_failure_chain.png)\n\n"
        "**Figure 6. Non-causal evidence map for the two-family development audit.** Rows summarize co-occurring observations: complete family shift, substantial complete-case point error, score saturation, threshold degeneration, interval under-coverage, and fail-closed governance. Dotted connectors organize the evidence but do not assert a causal chain or identify chemistry effects. The Tongji candidate remained untouched, so no row is an external-confirmation result.\n",
    ),
)


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise ValueError(f"{label}: expected one anchor, found {count}")
    return text.replace(old, new, 1)


def revise(source: Path, output: Path) -> None:
    text = source.read_text(encoding="utf-8")
    text = replace_once(
        text,
        "**Full manuscript:** Version 2",
        "**Full manuscript:** Version 3",
        "version",
    )
    old_highlights = """- Complete-family shift made all 20 joint-risk rankings non-identifiable.
- Joint abstention was worse than uncertainty alone at 100 cycles.
- Nominal 90% intervals covered only 62.8% and 52.6% of held-out cells.
- Constant scores produced Jaccard 1 through deterministic tie-breaking.
- Identifiability gates exposed tie-driven pseudo-stability before confirmation."""
    new_highlights = """- A two-family development audit found all 20 joint-risk rankings saturated.
- At p100, joint abstention trailed uncertainty in two-family development.
- Two-family development intervals covered 62.8% (p50) and 52.6% (p100).
- Hash tie-breaking created Jaccard 1 after risk scores became constant.
- Identifiability gates stopped confirmation before Tongji was opened."""
    text = replace_once(text, old_highlights, new_highlights, "highlights")
    for index, (anchor, insertion) in enumerate(FIGURE_INSERTIONS, start=1):
        text = replace_once(text, anchor, insertion, f"figure_{index}")

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(text, encoding="utf-8", newline="\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create the Week 20 manuscript V3.")
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    revise(args.source.resolve(), args.output.resolve())
    print(f"output={args.output.resolve()}")


if __name__ == "__main__":
    main()
