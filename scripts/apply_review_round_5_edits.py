"""Round-5 revision: repositioning per skeptical-novelty reviewer + bookkeeping repairs.

- Repair: re-insert the S2a provenance note (lost to an idempotency bug).
- Reposition: title verb, highlights, abstract hedges, contributions softened
  to the defensible case-study claim, single-model scoping, minor fixes.
Strict exact-match replacements; aborts if any anchor count != 1.
"""

import json
from pathlib import Path

DIR = Path(__file__).resolve().parents[1] / "research/early_cycle_shift/manuscript"
ROOT = Path(__file__).resolve().parents[1]
sub_path = DIR / "LIFETWIN_JES_SUBMISSION_A74R10_20260829.md"
sup9_path = DIR / "LIFETWIN_JES_SUPPLEMENT_SUBMISSION_A74R9_20260829.md"
sup10_path = DIR / "LIFETWIN_JES_SUPPLEMENT_SUBMISSION_A74R10_20260830.md"

# ---------- 1. Repair supplement bookkeeping ----------
sup = sup9_path.read_bytes().decode("utf-8")
assert sup.count("Post-scoring bookkeeping revisions are also retained") == 1, "disclosure count unexpected"
assert "Regenerated in revision directly from the frozen A74 payload" not in sup, "note unexpectedly present"

data = json.loads(
    (ROOT / "research/early_cycle_shift/q1_v2_outputs/a74_attribution_ablation_a1/"
     "attribution_ablation.json").read_text(encoding="utf-8")
)
rows = sorted(
    (r for r in data["margin_sensitivity_records"] if r["dataset"] == "RWTH_holdout"),
    key=lambda r: r["margin"],
)
provenance_note = (
    "**Provenance note.** This table was regenerated in revision directly from the frozen A74 payload "
    "(run `A74_ATTRIBUTION_ABLATION_A1_20260828`); an earlier print of the log-loss and Brier columns carried "
    "pre-A74 values and has been corrected here. Accuracy and AUC cells were already consistent with the "
    "payload. Values are rounded to four decimals. The probability-metric comparison is scale-conditioned in "
    "both directions, as stated in the main text (Section 3.3)."
)
anchor = "| 0.40 | 272 | 0.3632 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0293 | 0.0194 | 0.0016 | 0.0008 |"
assert sup.count(anchor) == 1, "S2a last row anchor not found"
sup = sup.replace(anchor, anchor + "\n\n" + provenance_note)
sup9_path.write_bytes(sup.encode("utf-8"))
sup10_path.write_bytes(sup.encode("utf-8"))
print("supplements: provenance note restored once (R9 + R10 synced)")

# ---------- 2. Repositioning edits ----------
EDITS = [
    # Title verb softened (YAML + H1, exactly two occurrences)
    ("exposes source-dependent reversals across heterogeneous ageing tests",
     "reveals source-dependent reversals across heterogeneous ageing tests", 2),
    # Highlight 1: design-induced hedge
    ("- The same early-life score reverses direction across battery source families.",
     "- The frozen score's advantage reverses across sources, partly by endpoint design."),
    # Highlight 2: state the finding, not the hygiene
    ("- Same-pair scoring separates task feasibility from incremental model value.",
     "- A trivial fifth-check baseline ties or beats the learned score on the scored holdout."),
    # Highlight 4: application, no novelty claim
    ("- A confidence gate converts uncertain rankings into explicit refusals.",
     "- Margin-based refusal is applied as an audited engineering control, not claimed as new."),
    # Abstract: split the long methods sentence
    ("We evaluated a frozen, family-equal pairwise logistic score built from nine features of the first five normalized capacity checks, under source-family isolation, interval-order identifiability, confidence-margin issuance, and prediction-before-truth commitments.",
     "We evaluated a frozen, family-equal pairwise logistic score built from nine features of the first five normalized capacity checks. The evaluation combines source-family isolation, interval-order identifiability, confidence-margin issuance, and prediction-before-truth commitments."),
    # Abstract: post hoc term + design-induced hedge
    ("At the result-informed 0.10 margin, the pooled score favored MATR, direct position-5 favored Farasis, ISU was near-tied, and Michigan triggered refusal;",
     "At the post hoc 0.10 margin, the pooled score favored MATR, direct position-5 favored Farasis, ISU was near-tied, and Michigan triggered refusal;"),
    ("An earlier committed Tongji sequence failed its gate and remained consumed.",
     "An earlier committed Tongji sequence failed its gate and remained consumed; part of the development-source reversal is plausibly design-induced by the families' differing threshold conventions."),
    # m13 punctuation fix
    ("Supplementary Table S1 maps each to its date and role, ; terminology is defined at first use and summarized in the S11.1 glossary.",
     "Supplementary Table S1 maps each to its date and role; terminology is defined at first use and summarized in the S11.1 glossary."),
    # m3 nine-features deflation in main text
    ("The nine frozen features were normalized capacity at positions 1--5, the position-1-to-position-5 difference, the corresponding slope, the interquartile range, and the valid-observation count.",
     "The nine frozen features were normalized capacity at positions 1--5, the position-1-to-position-5 difference, the corresponding slope, the interquartile range, and the valid-observation count; one feature is constant (fitted weight exactly zero) and two are exactly collinear, so the fitted direction spans five distinct inputs."),
    # m14 latent T note
    ("where $y_{ij}=1$ means the first cell crosses later than the second.",
     "where $y_{ij}=1$ means the first cell crosses later than the second, and $T_i$ denotes a latent crossing time that is never observed directly; only interval bounds or censoring are observed."),
    # 2.6 first-use post hoc
    ("The retained development margin was $m=0.10$. A66 selected this value after development OOF results were observed, so it is result-informed rather than prospective;",
     "The retained development margin was $m=0.10$. A66 selected this value after development OOF results were observed, so it is post hoc (we say result-informed where quoting the frozen records) rather than prospective;"),
    # Contributions softened to case-study claim
    ("three contributions. First, it provides a source-family-isolated, same-pair comparison that exposes direction and performance reversals hidden by macro aggregation. Second, it combines interval-order identifiability with confidence-margin issuance while reporting source-support diagnostics separately, giving every issued or refused pair an auditable basis. Third, it tests prediction-before-truth discipline through two process-sealed internal holdout sequences whose outcomes remain binding after truth access. Together, these elements form a reproducible engineering release test for early-life rankings across heterogeneous battery ageing experiments.",
     "three contributions, stated as a single-frozen-model case study rather than a multi-method benchmark. First, it provides a source-family-isolated, same-pair comparison that reveals direction and performance reversals hidden by macro aggregation, partly induced by the families' differing endpoint conventions. Second, it combines interval-order identifiability with confidence-margin issuance, reporting every issued or refused pair's auditable basis, and separately reports an abandoned conservative source-support diagnostic whose demonstrated behavior was to refuse every held-out family. Third, it exercises prediction-before-truth commitments as internal practice on two process-sealed holdout sequences, one failed and one passed, both left binding; the chronology is self-attested, and Section 4.5 states what external verifiability would require. Together, these elements form an internally reproducible release-check case study for early-life rankings across heterogeneous battery ageing experiments."),
    # m10 repeatability clause without uncited magnitude
    ("a literature-typical C/3--C/5 reference-performance repeatability of order 0.5--1% of capacity (an assumption, not a measured quantity here) is comparable to",
     "reference-performance repeatability plausibly comparable to (an assumption; neither quantity is measured in this paper)"),
    # m7 LFP-rise hypothesis without uncited literature anchor
    ("and LFP cells commonly show an early formation-related capacity rise that a normalized early-ratio feature would reward.",
     "and an early formation-related capacity rise, often reported for LFP cells, would be rewarded by a normalized early-ratio feature; we offer this as hypothesis without a citation anchor."),
    # M4a 4.4 scoping
    ("direct position-5 tests incremental trajectory value;",
     "direct position-5 tests this frozen score family's incremental value over a single-check rule, not trajectory modelling in general;"),
    # m15 reporting standard softened
    ("We accordingly propose observation-defined, interval-honest pair ordering as a reporting standard for battery ageing benchmarks: state the threshold, the entry rule, the inspection schedule, and which pairs remained order-identifiable.",
     "We accordingly recommend observation-defined, interval-honest reporting for battery ageing benchmarks - state the threshold, the entry rule, the inspection schedule, and which pairs remained order-identifiable. This is a call for standard survival-reporting hygiene in a field that does not yet practice it, not new knowledge."),
    # m11 machine label: keep in 3.3 but plain in conclusions
    ("The machine-readable conclusion remains `no_clear_general_holdout_value_add_over_direct_pos5`.",
     "The machine-readable conclusion recorded in Section 3.3 remains: no demonstrated general value-add over the direct fifth-check comparator on this holdout."),
    # Q2/m13 answer: one-sentence practitioner takeaway in conclusions
    ("The protocol is specified to be model-agnostic and was exercised here with one family-equal pairwise logistic, a random forest, and the direct fifth-check comparator; it makes source behavior, outcome identifiability, and chronology explicit before an early-life ranking is signed.",
     "The protocol is specified to be model-agnostic and was exercised here with one family-equal pairwise logistic, a random forest, and the direct fifth-check comparator; it makes source behavior, outcome identifiability, and chronology explicit before an early-life ranking is signed. What a practitioner takes from this study beyond Severson-era knowledge is quantitative: which comparisons a given inspection design leaves order-determinable, and a documented case in which a learned early score needed a gate and still demonstrated no advantage over the last capacity check."),
    # m9 tie-count sentence in 2.8
    ("Accuracy assigned label 1 when $p\ge0.5$, so an exact probability tie was resolved toward “first cell later.”",
     "Accuracy assigned label 1 when $p\ge0.5$, so an exact probability tie would have been resolved toward “first cell later”; no exact 0.5 probabilities occurred among the scored RWTH pairs, so the convention never engaged there."),
]

text = sub_path.read_bytes().decode("utf-8")
for idx, edit in enumerate(EDITS):
    old_s, new_s = edit[0], edit[1]
    expected = edit[2] if len(edit) > 2 else 1
    n = text.count(old_s)
    if n != expected:
        raise SystemExit(f"FAIL SUB edit#{idx}: count={n} expected={expected} anchor={old_s[:70]!r}")
    text = text.replace(old_s, new_s)
sub_path.write_bytes(text.encode("utf-8"))
print(f"submission: {len(EDITS)} repositioning edits applied")
