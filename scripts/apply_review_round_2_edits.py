"""Round-2 revision: apply battery-domain reviewer edits to A74R10 submission.

Strict exact-match replacements; aborts if any anchor count != 1.
"""

from pathlib import Path

DIR = Path(__file__).resolve().parents[1] / "research/early_cycle_shift/manuscript"
sub_path = DIR / "LIFETWIN_JES_SUBMISSION_A74R10_20260829.md"

EDITS = [
    # R2-14 abstract: move identity sentence before the margin-0.10 results
    ("At the result-informed 0.10 margin, the pooled score favored MATR, direct position-5 favored Farasis, ISU was near-tied, and Michigan triggered refusal;",
     "Primary and pooled probabilities are identical; the primary procedure adds issuance. At the result-informed 0.10 margin, the pooled score favored MATR, direct position-5 favored Farasis, ISU was near-tied, and Michigan triggered refusal;"),
    ("These source reversals show why a battery ranking should be released only when source behavior and prediction chronology support issuance, and why a result should be scored only when later-order identifiability makes the comparison well posed. Primary and pooled probabilities are identical; the primary procedure adds issuance. Both holdouts",
     "These source reversals show why a battery ranking should be released only when source behavior and prediction chronology support issuance, and why a result should be scored only when later-order identifiability makes the comparison well posed. Both holdouts"),
    # R2-7 abstract scale caveat
    ("log loss (0.2173 versus 0.2052) and Brier score (0.0588 versus 0.0565) favored direct.",
     "log loss (0.2173 versus 0.2052) and Brier score (0.0588 versus 0.0565) favored direct on the frozen direct-comparator scale."),
    # R2-12a m1 BEEP gloss in Table 1
    ("| MATR A123 | LFP | 135 | 134 | 83 / 51 | BEEP summary discharge capacity per recorded cycle |",
     "| MATR A123 | LFP | 135 | 134 | 83 / 51 | BEEP (MATR summary-export pipeline) discharge capacity per recorded cycle |"),
    # R2-12b m16 Table 1 wording alignment
    ("Session ordinal; 128 later records invalid under frozen rules",
     "Session ordinal; 128 later session observations invalid under frozen rules"),
    # R2-5 M4 violation-direction gap + prefix derivation
    ("all because the frozen 2-A AhStep capacity lay outside 0.5--3.0 Ah. Those observations were omitted, but their cells remained in the cohort;",
     "all because the frozen per-step discharged capacity of the 2-A check (AhStep) lay outside 0.5--3.0 Ah. The frozen records do not decompose these exclusions by direction; sub-0.5-Ah violations would in principle be more consequential (possible genuine severe degradation) than above-3.0-Ah ones (plausible off-protocol diagnostic sessions), and any future requalification should record that split. The observations were omitted, their cells remained in the cohort, and the committed 1,128 pairs require five valid prefix checks for each of the 48 cells, so no cell lost its prefix to these omissions;"),
    # R2-13 m5 terminology note
    ("At margin 0.10, 818 pairs were issued and 310 rejected.",
     "At margin 0.10, 818 pairs were issued and 310 rejected (issued and accepted are used interchangeably for the margin decision; identifiable always refers to the later outcome property)."),
    # R2-2 M5 threshold-kind sentence in 2.3
    ("Threshold reference and entry rules were frozen source by source; they were not harmonized into a post-result absolute-L80 coordinate.",
     "Threshold reference and entry rules were frozen source by source; they were not harmonized into a post-result absolute-L80 coordinate. The references also differ in kind: MATR and ISU use absolute nominal thresholds, whereas Farasis, Michigan, and RWTH use 0.80 of a relative early-median reference (Supplementary Section S2.3), so a threshold crossing is not the same physical event across families."),
    # R2-fix m7 Michigan reference window inconsistency in 2.4
    ("The within-cell reference was the median of those first five valid checks, with the Farasis variant explicitly using the first five grouped RPT observations.",
     "The within-cell reference was the median of those first five valid checks, with the Farasis variant using the first five grouped RPT observations and the Michigan variant following its published convention of a median over processed positions 1--10, wider than its five-position feature window (Supplementary Section S2.3)."),
    # R2-8 M8 physical-position honesty at end of 2.4
    ("The feature vector contained no event time, censoring indicator, follow-up length, recovery status, final lifetime, or target truth.",
     "The feature vector contained no event time, censoring indicator, follow-up length, recovery status, final lifetime, or target truth. The physical position of the fifth check also differs in kind across sources: on the dense concatenated source the five checks are the first five one-based summary positions, whereas on sparse-RPT sources the fifth check can occur substantially later in test time. The frozen records do not carry per-source physical spacing (cycle number or test time) for the prefix windows, so the operational framing of early decisions should be read per source rather than as one uniform test-time horizon."),
    # R2-6 M6 Table 2 RWTH row annotation
    ("| RWTH | 603 / 749 |", "| RWTH (holdout) | 603 / 749 |"),
    # R2-6b caption addition
    ("the separate A65 diagnostic predictor is reported in Supplementary Section S3.1.",
     "the separate A65 diagnostic predictor is reported in Supplementary Section S3.1. The RWTH row is a process-sealed holdout result, listed together with the out-of-fold development rows only for compactness; it is not a fifth same-protocol development diagnostic."),
    # R2-7b M7 sigma5-scale caveat in 3.3
    ("Probability metrics favored direct position-5: primary log loss was 0.2173 versus 0.2052, and primary Brier score was 0.0588 versus 0.0565.",
     "Probability metrics favored direct position-5 on the frozen scale: primary log loss was 0.2173 versus 0.2052, and primary Brier score was 0.0588 versus 0.0565. These probability comparisons carry a scale caveat: the direct comparator's calibration scale is itself the frozen researcher choice of $\\sigma_5$, to which its accuracy and AUC are invariant but its log loss and Brier are not, so the comparison establishes at most the absence of a demonstrated probability-quality advantage for the primary score on that scale."),
    # R2-3 M3 repeatability caveat in 3.4
    ("all 188 one-gap and 30 two-to-three-gap pairs were perfect ties.",
     "all 188 one-gap and 30 two-to-three-gap pairs were perfect ties. These adjacent-session orderings should be read with input noise in mind: typical C/3--C/5 reference-performance repeatability, of order 0.5--1% of capacity, is comparable to the between-cell spread of position-5 capacity ($\\sigma_5\\approx0.0099$), so zero-gap pairs may be sensitive to re-test noise and are operationally near-ties."),
    # R2-9 m12 Tongji anti-correlation sentence
    ("Selective accuracy was 0.1182, AUC 0.1106, and log loss 8.4069; without the margin gate, the same committed predictions reached accuracy 0.2987 and AUC 0.1873 (Supplementary Section S9).",
     "Selective accuracy was 0.1182, AUC 0.1106, and log loss 8.4069; without the margin gate, the same committed predictions reached accuracy 0.2987 and AUC 0.1873 (Supplementary Section S9). Values far below chance indicate that the margin retained exactly the pairs where the committed model was most wrong, a signature of systematic anti-correlation rather than mere lack of skill."),
    # R2-1 M1/M5 hypothesis paragraph at end of 4.1 (insert before 4.2 heading)
    ("### 4.2 Implications for energy-storage testing and evaluation",
     "A fully mechanistic account of the reversal is beyond the frozen evidence, but two design facts and one literature anchor bound the plausible explanations, and we state them as clearly labelled hypotheses rather than attributions. First, the outcome definitions themselves differ in kind across families (Supplementary Section S2.3): MATR and ISU use absolute nominal thresholds (0.88 Ah against a 1.1 Ah reference; 0.20 Ah against 0.25 Ah), whereas Farasis, Michigan, and RWTH use 0.80 of a relative early-median reference. The normalized five-check features are blind to the absolute capacity headroom that decides an absolute-threshold crossing, so a single pooled direction cannot be physically coherent across both threshold kinds, and part of the reversal is plausibly design-induced by this outcome-definition mismatch. Second, the MATR inversion of the direct comparator (AUC 0.1237, far below chance) is consistent with two phenomena that we flag as hypotheses: early capacity fade is a weak predictor of cycle life in that cohort, which is precisely why delta-Q(V) descriptors were introduced for it [1], and LFP cells commonly show an early formation-related capacity rise that a normalized early-ratio feature would reward. The sealed coefficients point in the same direction (position-1 capacity carries a negative weight while position-5 capacity, the early slope, and the early difference carry the largest positive weights; Supplementary Section S12), but the signs alone do not identify a mechanism.\n\n### 4.2 Implications for energy-storage testing and evaluation"),
    # R2-3b M2 cadence lesson restatement in 4.2
    ("First, inspection cadence prices identifiability: the sparse-RPT source left 43.2% of its truth-identifiable pairs issued at the retained margin, against 72.6--76.7% for the denser sources, and its median outcome interval of 118 observation positions (versus 1) shows how sparse reference performance tests widen outcome intervals. Identifiable-pair coverage is therefore a design quantity for ageing campaigns, not an afterthought.",
     "First, inspection cadence and stopping policy jointly price identifiability. Wide outcome intervals are not the only constraint, and not always the dominant one: the sparse-RPT source retained 83.4% of all its cell pairs as order-identifiable despite a median outcome interval of 118 observation positions, while the Farasis cohort kept only 49.1%, mainly because 59 of its 117 at-risk cells were right-censored and censor-censor pairs cannot be ordered. The cleanest cadence contrast in our own data is between two zero-censoring, all-event, width-1 sources: one kept 99.6% of its cell pairs identifiable and the other 66.4%, because pairs whose crossings fall in the same check session share an interval and cannot be ordered. The issued-coverage numbers at the retained margin (43.2% versus 72.6--76.7%) additionally mix in score confidence. Identifiable-pair coverage is therefore a design quantity for ageing campaigns, jointly set by reference-test spacing, test-termination policy, and how concentrated crossings are relative to the inspection grid; the frozen pipeline recorded margin, width, and ordinal-separation strata but not an endpoint-relation decomposition of unidentifiable pairs, which we state as a gap."),
    # R2-12c m13 C-index clarification in 4.3
    ("interval-derived pair labels also belong to an older statistical lineage",
     "interval-derived pair labels also belong to an older statistical lineage: Harrell's concordance index is the censored-pair discrimination concept this pair task instantiates, and the G\u00f6nen\u2013Heller coefficient its model-based analogue"),
]

apply_path = sub_path
text = apply_path.read_bytes().decode("utf-8")
for idx, (old, new) in enumerate(EDITS):
    n = text.count(old)
    if n != 1:
        raise SystemExit(f"FAIL edit#{idx}: count={n} anchor={old[:70]!r}")
    text = text.replace(old, new)
apply_path.write_bytes(text.encode("utf-8"))
print(f"round-2: {len(EDITS)} edits applied")
