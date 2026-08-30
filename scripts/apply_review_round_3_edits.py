"""Round-3 revision: apply statistical-methodology reviewer edits.

Strict exact-match replacements; aborts if any anchor count != 1.
"""

from pathlib import Path

DIR = Path(__file__).resolve().parents[1] / "research/early_cycle_shift/manuscript"
sub_path = DIR / "LIFETWIN_JES_SUBMISSION_A74R10_20260829.md"
sup_path = DIR / "LIFETWIN_JES_SUPPLEMENT_SUBMISSION_A74R9_20260829.md"

EDITS_SUB = [
    # M1a estimand conditioning before the A67 model sentence
    ("The A67 model used nine features, zero intercept, $C=0.001$, and family-equal pair weights.",
     "Strictly, the fitted quantity is the order probability within the order-determinable (comparable) subpopulation; equality with the unconditional pairwise probability would additionally require the observation process to act exchangeably across the two cells of a pair given features, an assumption the inspection records do not establish. The internal same-pair comparisons are unaffected, because training and evaluation apply the same comparability and issuance selections.\n\nThe A67 model used nine features, zero intercept, $C=0.001$, and family-equal pair weights."),
    # M1b unidentifiable terminology at first use
    ("Overlapping intervals and censor-versus-censor pairs were unidentifiable. They were retained in flow accounting but not assigned midpoint or imputed labels.",
     "Overlapping intervals and censor-versus-censor pairs were unidentifiable. We use unidentifiable throughout for pairs whose observed bounds do not determine an order (order-non-comparable); this is observation-level non-determination, not model non-identification. Such pairs were retained in flow accounting but not assigned midpoint or imputed labels."),
    # M1c ISU likelihood scope
    ("their likelihood was conditioned on the confirmed entry time.",
     "their likelihood was conditioned on the confirmed entry time; that likelihood documents the source-level interval-recertification construct, whereas the reported pairwise pipeline uses only the deterministic separability rules of Supplementary Table S4, and no survival likelihood enters the A67 score or any reported result."),
    # M2a reversal uncertainty in 3.2 (append to the paragraph before Table 2)
    ("The gate therefore declined to sign an uninformative score on that source; it does not establish a source-specific failure mode.",
     "The gate therefore declined to sign an uninformative score on that source; it does not establish a source-specific failure mode. All development-family quantities in Table 2 are point estimates on 117, 134, 40, and 189 at-risk cells respectively; their cell-level stability was not resampled, so the reversal claim rests on effect size rather than interval inference."),
    # M2b Table 2 caption: cell counts + LODO refit + double data-dependence
    ("Development-family rows carry no uncertainty intervals, so the issuance-interpretation column is descriptive.",
     "Development-family rows carry no uncertainty intervals, so the issuance-interpretation column is descriptive; the at-risk cell counts (117, 134, 40, 189 development; 48 holdout) bound the independent information behind each row. Each development family's rows were scored out-of-fold by the same frozen specification refit without that family (A65); the sealed coefficients in Supplementary Section S12 are the all-family A67 fit, not the fold models. Development-row metrics at the selected margin are in-sample with respect to margin selection; Supplementary Section S5 reports all eight margins, and RWTH is the only margin-selection-clean evaluation in the paper."),
    # M3a margin retention + C provenance
    ("A66 selected this value after development OOF results were observed, so it is result-informed rather than prospective.",
     "A66 selected this value after development OOF results were observed, so it is result-informed rather than prospective; no separate retention criterion is documented in the frozen records beyond that disclosure, and the complete grid in Supplementary Section S5 is the mitigation. The regularization C=0.001 is part of the sealed A67 specification: the (C, m) pair jointly determines issuance, its selection basis is not separately documented in the frozen records, and neither C nor m was retuned after holdout results were observed."),
    # M4 bootstrap additions
    ("They are not algorithm-level confidence intervals or evidence of external generalization.",
     "They are not algorithm-level confidence intervals or evidence of external generalization. All 5,000 requested replicates were non-degenerate; the frozen record does not document the retention criterion beyond that count. Pair weights were the product of the two cells' resampled multiplicities, targeting the cell-cluster bootstrap for a pair-level statistic. Paired resampling intervals were attached only to the AUC difference: the accuracy difference is identically zero on the fixed pair set, and the proper-score differences are scale-dependent, so no intervals were attached to them, an asymmetry we flag. A confidence interval that contains zero is not evidence of equality, and no equivalence margin was pre-specified; the informative reading is the bound that the data are consistent with a primary AUC advantage of at most about 0.0105 over direct."),
    # M4b A73 scoping sentence
    ("A73's conditional cell bootstrap placed the paired primary-minus-direct AUC difference between -0.0012 and 0.0105 at the 2.5th and 97.5th percentiles;",
     "A73 was scoped to RWTH because it is the paper's only scored holdout; no development-source resampling was performed. Its conditional cell bootstrap placed the paired primary-minus-direct AUC difference between -0.0012 and 0.0105 at the 2.5th and 97.5th percentiles;"),
    # M5a scope + epistemics of the no-value-add wording, cross-margin consistency, symmetric caveat, agreement gap
    ("In plain terms, the frozen score demonstrated no general holdout value-add over the direct fifth-check comparator; the machine-readable label `no_clear_general_holdout_value_add_over_direct_pos5` records that conclusion without erasing the first.",
     "In plain terms, on this holdout the frozen score failed to demonstrate a value-add over the direct fifth-check comparator; the machine-readable label `no_clear_general_holdout_value_add_over_direct_pos5` records that conclusion without erasing the first. The scoping matters: the claim rests on one 48-cell holdout, and the frozen grid shows direct accuracy at least equal to and direct log loss no higher than the primary score at every one of the eight margins, with the Brier score likewise lower at each margin, so the null reading is consistent across the grid rather than an artifact of one operating point. Each model's probability scale is itself a frozen researcher choice (C=0.001 plus standardization for the primary; the population sigma for direct), so probability-metric comparisons are scale-conditioned in both directions. Whether the two models err on the same or complementary pairs was not characterized; complementary error patterns could matter for deployment uses such as routing or ensembling."),
    # M6a label prevalence
    ("The 603 scored pairs corresponded to 73.7% of issued pairs and 80.5% of all truth-identifiable pairs.",
     "The 603 scored pairs corresponded to 73.7% of issued pairs and 80.5% of all truth-identifiable pairs; 289 of the 603 had the first cell crossing later (prevalence 0.479), so chance accuracy under a balanced-reference reading is near one half and the 0.9536 result is not a prevalence artifact."),
    # m3 selective-risk improvement definition
    ("Selective accuracy was 0.1182, AUC 0.1106, and log loss 8.4069;",
     "The frozen gate metric called selective-risk improvement is selective minus unselective accuracy; here 0.1182 minus 0.2987, or -0.1805. Selective accuracy was 0.1182, AUC 0.1106, and log loss 8.4069;"),
    # m8 soften exact + AUC carries claim
    ("Values far below chance indicate that the margin retained exactly the pairs where the committed model was most wrong, a signature of systematic anti-correlation rather than mere lack of skill.",
     "Accuracy far below chance and AUC 0.1106 indicate systematic anti-correlation: the margin retained the pairs on which the committed model was most wrong."),
    # m5 noise provenance qualification
    ("typical C/3--C/5 reference-performance repeatability, of order 0.5--1% of capacity, is comparable to the between-cell spread of position-5 capacity ($\\sigma_5\\approx0.0099$), so zero-gap pairs",
     "a literature-typical C/3--C/5 reference-performance repeatability of order 0.5--1% of capacity (an assumption, not a measured quantity here) is comparable to the development-pooled between-cell spread of position-5 capacity ($\\sigma_5\\approx0.0099$; a cross-family scale rather than a source-specific spread), so zero-gap pairs"),
    # m6 half-open convention
    ("an interval $(L_i,R_i]$, meaning that the cell was above threshold at $L_i$",
     "a half-open interval $(L_i,R_i]$ (lower bound exclusive, upper inclusive), meaning that the cell was above threshold at $L_i$"),
    # m9 glossary cross-reference
    ("Supplementary Table S1 maps each to its date and role.",
     "Supplementary Table S1 maps each to its date and role, and the glossary in Supplementary Section S11.1 defines issued, accepted, and identifiable."),
    # conclusion symmetric scale caveat
    ("Direct position-5 matched that accuracy and achieved better log loss and Brier score, separating task feasibility from incremental trajectory value.",
     "Direct position-5 matched that accuracy and achieved better log loss and Brier score on the frozen comparator scale, separating task feasibility from incremental trajectory value."),
]

EDITS_SUP = [
    # m4 companion header version
    ("**Companion manuscript:** `LIFETWIN_JES_SUBMISSION_A74R9_20260829.md`",
     "**Companion manuscript:** `LIFETWIN_JES_SUBMISSION_A74R10_20260829.md`"),
    # m4 OOD vs LODO terminology
    ("| Four-source OOD diagnostic | `A65_FOUR_SOURCE_PAIRWISE_OOD_LODO_A1_20260828` |",
     "| Four-source leave-one-development-out (LODO) diagnostic | `A65_FOUR_SOURCE_PAIRWISE_OOD_LODO_A1_20260828` |"),
    # M1 S3.1 likelihood scope marker (add after predictor identity block)
    ("no A65 quantity enters any main-text results table.",
     "no A65 quantity enters any main-text results table. The likelihood forms quoted in S2.3 for delayed entry document source-level recertification constructs and do not enter the reported pairwise label construction or the A67 score."),
    # m7 S12 collinearity annotation
    ("position-1 capacity carries a negative weight (-0.585), and the valid-observation count has exactly zero weight (a constant feature).",
     "position-1 capacity carries a negative weight (-0.585), and the valid-observation count has exactly zero weight (a constant feature). The raw slope and difference features are exactly collinear (the frozen slope is the difference divided by four), so their two standardized coefficients express one redundant direction on two scales."),
]


def apply(path: Path, edits: list[tuple[str, str]]) -> None:
    text = path.read_bytes().decode("utf-8")
    for idx, (old, new) in enumerate(edits):
        n = text.count(old)
        if n != 1:
            raise SystemExit(f"FAIL {path.name} edit#{idx}: count={n} anchor={old[:70]!r}")
        text = text.replace(old, new)
    path.write_bytes(text.encode("utf-8"))
    print(f"{path.name}: {len(edits)} edits applied")


apply(sub_path, EDITS_SUB)
apply(sup_path, EDITS_SUP)
print("round-3 revision complete")
