"""Round-1 revision: apply reviewer-triaged edits to A74R10 submission and R9 supplement.

Strict exact-match replacements; aborts if any anchor count != 1.
"""

from pathlib import Path

DIR = Path(__file__).resolve().parents[1] / "research/early_cycle_shift/manuscript"
sub_path = DIR / "LIFETWIN_JES_SUBMISSION_A74R10_20260829.md"
sup_path = DIR / "LIFETWIN_JES_SUPPLEMENT_SUBMISSION_A74R9_20260829.md"

EDITS_SUB = [
    # E1 abstract dangling participle
    ("Battery ageing studies measure capacity on incompatible schedules, allowing a ranking to appear stable when its direction changes by source.",
     "Battery ageing studies measure capacity on incompatible schedules; a ranking that appears stable in a pooled evaluation can nevertheless change direction from one source family to another."),
    # E2 abstract inputs
    ("We evaluated a frozen, family-equal pairwise logistic score using source-family isolation, interval-order identifiability, confidence-margin issuance, and prediction-before-truth commitments.",
     "We evaluated a frozen, family-equal pairwise logistic score built from nine features of the first five normalized capacity checks, under source-family isolation, interval-order identifiability, confidence-margin issuance, and prediction-before-truth commitments."),
    # E2b Michigan context in abstract
    ("At the result-informed 0.10 margin, the pooled score favored MATR, direct position-5 favored Farasis, ISU was near-tied, and Michigan triggered refusal.",
     "At the result-informed 0.10 margin, the pooled score favored MATR, direct position-5 favored Farasis, ISU was near-tied, and Michigan triggered refusal; at margin 0.00 every identifiable Michigan pair was issued, so the refusal reflects the margin acting on compressed probabilities rather than an intrinsic property of that source. The complete eight-margin grid is reported."),
    # E3 L80 gloss
    ("The results concern observation-defined order rather than physical-cycle or absolute-L80 prediction and do not establish model superiority.",
     "The results concern observation-defined order rather than physical-cycle or absolute-L80 (80%-of-reference crossing) prediction and do not establish model superiority."),
    # E14 abstract issuance/identifiability timing
    ("These source reversals show why a battery ranking should be released only when source behavior, later-order identifiability, and chronology support issuance.",
     "These source reversals show why a battery ranking should be released only when source behavior and prediction chronology support issuance, and why a result should be scored only when later-order identifiability makes the comparison well posed."),
    # E4 highlights
    ("""- Source-family tests expose reversals hidden by pooled battery rankings.
- Same-pair evaluation separates trajectory value from direct capacity.
- Identifiability rules prevent labels for overlapping outcome bounds.
- Confidence gates turn uncertain rankings into auditable refusals.
- Pre-truth commitments bind favorable and unfavorable holdout outcomes.""",
     """- The same early-life score reverses direction across battery source families.
- Same-pair scoring separates task feasibility from incremental model value.
- Overlapping outcome bounds are refused, never forced into artificial labels.
- A confidence gate converts uncertain rankings into explicit refusals.
- Predictions committed before truth keep both holdout outcomes binding."""),
    # E5 sigma5 digits
    ("$\\sigma_5=0.009889333335771735$", "$\\sigma_5=0.00989$"),
    # E5b sigma5 invariance paragraph
    ("The **random-forest comparator**",
     "Because the direct comparator's sigmoid is a strictly increasing transform of the capacity difference, its accuracy and AUC are invariant to $\\sigma_5$; only its log loss and Brier score depend on that scale.\n\nThe **random-forest comparator**"),
    # E20 run-ID plain descriptions
    ("### 2.6 Issuance and rejection\n\n",
     "### 2.6 Issuance and rejection\n\nThroughout, run identifiers are provenance anchors, not scientific claims: A65 is the source-support diagnostic, A66 the development margin selector, A67 the final frozen model, A71R3 the RWTH prediction commitment, and A72R2 the RWTH scoring; Supplementary Table S1 maps each to its date and role.\n\n"),
    # E6 M1 predictor identity at A65 sentence
    ("A65 had earlier tested a different, deliberately conservative source-support selector.",
     "A65 had earlier tested a different predictor: a deliberately conservative source-support selector built on per-expert standardized distances. It is not the pooled logistic score used everywhere else in this paper, and no A65 quantity enters Table 2 or Table 3; Supplementary Section S3.1 states this predictor identity explicitly next to the diagnostic numbers."),
    # E7 M4 timing paragraph
    ("descriptive post-result attribution and was not used to redefine the primary metric or select a more favorable source.",
     "descriptive post-result attribution and was not used to redefine the primary metric or select a more favorable source.\n\nTiming is part of the protocol. At prediction commitment, the only available instruments are the confidence margin and, where applied, a source-support diagnostic; interval-order identifiability and the family coverage gate become computable only once follow-up accrues, and the task gate is evaluated at truth scoring. Issuing a scientific result is therefore an evaluation-time judgment over pre-committed predictions, not a claim that identifiability was knowable at commitment time. The Tongji gate was frozen with the earlier model generation before that commitment, and the RWTH gate was frozen with the final model before its commitment; stringency was set per sequence rather than by one global rule, a researcher degree of freedom we return to under limitations."),
    # E8 M5/m11 Michigan garble + grid context
    ("the A66 selector issued Farasis, MATR, and ISU and rejected Michigan on those rows, and under the strongly regularized model (C=0.001), whose probabilities are compressed toward 0.5, it retained none of Michigan's pairs.",
     "the A66 selector issued Farasis, MATR, and ISU and rejected Michigan on those rows. The Michigan refusal reflects the margin acting on a strongly regularized score (C=0.001) whose probabilities are compressed toward 0.5: the frozen grid shows 777 of 777 identifiable Michigan pairs accepted at margin 0.00 and only 2 at margin 0.05 (Supplementary Section S5). The gate therefore declined to sign an uninformative score on that source; it does not establish a source-specific failure mode."),
    # E9 Table 2 header cell
    ("| Issued and identifiable / identifiable |", "| Issued, order-identifiable / all identifiable |"),
    # E9b Table 2 caption
    ("Differences are computed from unrounded values.",
     "Differences are computed from unrounded values. Development-family rows carry no uncertainty intervals, so the issuance-interpretation column is descriptive. Every metric in this table comes from the A66/A67 pooled logistic score evaluated on A65 out-of-fold rows; the separate A65 diagnostic predictor is reported in Supplementary Section S3.1."),
    # E10 machine conclusion plain lead
    ("The machine-readable conclusion `no_clear_general_holdout_value_add_over_direct_pos5` records the second fact without erasing the first.",
     "In plain terms, the frozen score demonstrated no general holdout value-add over the direct fifth-check comparator; the machine-readable label `no_clear_general_holdout_value_add_over_direct_pos5` records that conclusion without erasing the first."),
    # E11 S1-ref fix
    ("remains separate from the final confidence-margin rule (Supplementary Section S1).",
     "remains separate from the final confidence-margin rule (Supplementary Section S3.1)."),
    # E12 M8 battery-testing recommendations after 4.2
    ("the present study reports the empirical trade-off without inventing a field cost matrix.",
     "the present study reports the empirical trade-off without inventing a field cost matrix.\n\nFor ageing-test design, three operational lessons follow from data already reported. First, inspection cadence prices identifiability: the sparse-RPT source left 43.2% of its truth-identifiable pairs issued at the retained margin, against 72.6--76.7% for the denser sources, and its median outcome interval of 118 observation positions (versus 1) shows how sparse reference performance tests widen outcome intervals. Identifiable-pair coverage is therefore a design quantity for ageing campaigns, not an afterthought. Second, processed or cleaned coordinates are study-internal clocks: they support within-study ordering but block cross-study pooling, which argues for publishing raw-cycle coordinates alongside any processed derivative in public benchmarks. Third, session-level validity rules gatekeep holdout eligibility: 128 invalid RWTH capacity-check sessions excluded by the frozen 0.5--3.0 Ah rule shaped the holdout before any model ran. We accordingly propose observation-defined, interval-honest pair ordering as a reporting standard for battery ageing benchmarks: state the threshold, the entry rule, the inspection schedule, and which pairs remained order-identifiable."),
    # E13 M3 overclaim fix
    ("it detects a harmful source reversal before a ranking is signed, preserves the successful RWTH task result",
     "it binds a harmful source reversal once truth reveals it rather than detecting it before signing, prevents post-hoc rescue of a failed commitment, preserves the successful RWTH task result"),
    # E15 M6 limitations extension
    ("Because Tongji and RWTH used different frozen model generations, their paired value is procedural: both favorable and unfavorable committed outcomes remained binding.",
     "Because Tongji and RWTH used different frozen model generations and different pre-frozen gate stringencies, their paired value is procedural: both favorable and unfavorable committed outcomes remained binding. Two consequences follow. The only failing holdout tested the earlier generation, so the current generation's failure mode has never been observed; and gate stringency set per sequence is itself a researcher degree of freedom, which we mitigated by freezing each gate before its commitment but did not eliminate."),
    # E16 aggregation future work
    ("These experiments would test whether the release rule generalizes across groups and field-compatible predictors, with every outcome retained under the same reporting rule.",
     "These experiments would test whether the release rule generalizes across groups and field-compatible predictors, with every outcome retained under the same reporting rule. Converting issued pairwise probabilities into an actionable cell-level ranking, for example by a Bradley--Terry-type aggregation with pair-to-cell error propagation, remains an open step: this paper signs and scores pairs, not aggregated rankings. Applying the confidence margin to a comparator's own probabilities was likewise not executed; the issued set in every reported analysis is defined by the primary score."),
    # E17 model-agnostic qualification
    ("The protocol is model-agnostic: it makes source behavior, outcome identifiability, and chronology explicit before an early-life ranking is signed.",
     "The protocol is specified to be model-agnostic and was exercised here with one family-equal pairwise logistic, a random forest, and the direct fifth-check comparator; it makes source behavior, outcome identifiability, and chronology explicit before an early-life ranking is signed."),
    # E18 data availability rewrite
    ("FastCharge/MATR and ISU were also used in historical V1 development, but historical complete-case outputs are not current evidence.",
     "The MATR A123 representation follows the public FastCharge cohort, and the Michigan representation follows the BatteryLife benchmark distribution; neither history affects the current results."),
    # E19 code availability deposit commitment
    ("no public repository or DOI exists for this version, and the archived payloads are available to the editors on reasonable request.",
     "no public repository or DOI exists for this version; a public archival release with a citable DOI, containing the frozen payloads, semantic validators, machine-readable tables, and commitment records to the extent that data-custody terms allow, will accompany submission, and interim access is available to the editors on reasonable request."),
    # M2 coefficient pointer in 2.4
    ("The model digest and coefficients were sealed before any RWTH member listing, numeric payload, endpoint, or truth access.",
     "The model digest and coefficients were sealed before any RWTH member listing, numeric payload, endpoint, or truth access; the sealed coefficient values are reproduced in Supplementary Section S12."),
]

EDITS_SUP = [
    # S1 M1 predictor identity in S3.1
    ("## S3.1 A65 conservative support diagnostic and fold boundary\n\nFor each source expert $e$, A65 standardized",
     "## S3.1 A65 conservative support diagnostic and fold boundary\n\n**Predictor identity.** The A65 diagnostic used its own deliberately conservative predictor: a support-gated per-source-expert ensemble computed from standardized expert distances. It is not the A66/A67 family-equal pooled logistic score whose results appear in Tables 2 and 3 of the main text. Its per-source unselective accuracy/AUC values below therefore cannot be compared arithmetically with the main-text issued-subset metrics, and no A65 quantity enters any main-text results table.\n\nFor each source expert $e$, A65 standardized"),
    # S2 inventory before S4
    ("## S4. Pair-truth decision table",
     "**Metric-to-predictor inventory.** Main-text Table 2 (development-family rows): the A66/A67 pooled first-five-check logistic score on A65 out-of-fold rows, margin-0.10 issued subset, issuance defined by the primary score. Main-text Table 3 (RWTH): the A67 pooled logistic, the direct position-5 comparator, and the random forest on identical issued, truth-identifiable pairs, with the issued set defined by the primary score's margin. This section (S3.1): the separate A65 conservative support-gated expert ensemble on the same out-of-fold rows over full unselective sets, with no margin applied. S5: the pooled score and comparators across all eight margins. S7: same-pair probability metrics by source for the pooled score.\n\n## S4. Pair-truth decision table"),
    # S3 coefficients section appended at end
    ("- **Evidence run:** a versioned protocol/execution unit used to preserve role, chronology, payload identity, and interpretation boundary. A run identifier is provenance, not a scientific result by itself.",
     "- **Evidence run:** a versioned protocol/execution unit used to preserve role, chronology, payload identity, and interpretation boundary. A run identifier is provenance, not a scientific result by itself.\n\n## S12. Sealed A67 model parameters\n\nThe frozen A67 family-equal pooled logistic model was sealed before any RWTH access; its committed parameters are reproduced here from the frozen payload without modification. The pairwise probability is sigmoid((x_first - x_second) dot beta) with zero intercept, applied to z-score-standardized features (population mean and scale over the four development families' training rows).\n\n| Feature (standardized) | Coefficient beta |\n|---|---:|\n| capacity_norm_first5_pos_01 | -0.585465 |\n| capacity_norm_first5_pos_02 | -0.006626 |\n| capacity_norm_first5_pos_03 | +0.212552 |\n| capacity_norm_first5_pos_04 | -0.079757 |\n| capacity_norm_first5_pos_05 | +0.811194 |\n| capacity_norm_first5_delta_01_to_05 | +0.621427 |\n| capacity_norm_first5_slope_01_to_05 | +0.625193 |\n| capacity_norm_first5_iqr_01_to_05 | -0.122617 |\n| capacity_valid_count_first5 | 0.0 |\n\nThe largest standardized coefficients are position-5 capacity (+0.811), the position-1-to-5 slope (+0.625), and the position-1-to-5 difference (+0.621); position-1 capacity carries a negative weight (-0.585), and the valid-observation count has exactly zero weight (a constant feature). These are global coefficients shared across all source families: family-equal weights change each family's loss contribution, not the coefficient structure. The source-dependent reversal therefore reflects distribution shift of one linear direction across families, not per-family refitting, and no mechanistic attribution is implied by the signs alone. Model digest: `c996e42f11c15f1e69d98c0ed5f297ed4680e31c6c2bcbc56353704dc5f6ddeb`."),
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
print("round-1 revision complete")
