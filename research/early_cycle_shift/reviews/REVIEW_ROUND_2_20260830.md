# Peer Review — Round 2 (Battery-domain technical correctness and domain value)

**Manuscript:** "Identifiability-gated early-life battery ranking exposes source-dependent reversals across heterogeneous ageing tests" (main manuscript A74R10 and supplement A74R9, dated 2026-08-29)
**Reviewer role:** Senior battery-testing and electrochemistry expert (ageing-test design, reference performance tests, capacity-fade measurement), reviewing for the Journal of Energy Storage. Review conducted cold, with no prior knowledge of the project.

## Summary

The manuscript proposes an identifiability-gated, pairwise early-life ranking procedure evaluated across heterogeneous battery ageing sources (Farasis, MATR/FastCharge, Michigan, ISU as development families; Tongji as a consumed failed holdout; RWTH as a scored process-sealed holdout). Cells are represented by their first five valid normalized capacity checks; pair labels are created only when interval-censored 80%-threshold crossings are order-separable; a family-equal-weighted pairwise logistic score is issued only above a confidence margin; and predictions were committed before holdout truth access. The headline results are (i) source-dependent reversal of the pooled score's incremental value relative to a direct fifth-check comparator (MATR strongly favors the pooled score; Farasis favors direct; ISU is a near-tie; Michigan is refused), (ii) on RWTH the ordering task is highly predictable (0.9536 accuracy) while the learned score adds no general holdout value over the direct fifth check, and (iii) one failed and one passed committed holdout are both reported and left binding.

From a battery-testing standpoint, the paper is unusually careful about the distinction between observation ordinals and physical cycles, about interval and right censoring, and about separating task feasibility from model value. I verified the interval-censoring separability logic (Supplementary Table S4): the event–event rule (R_i ≤ L_j), the event–censor rule (R_i ≤ C_j), and the refusal to impute overlapping or censor–censor pairs are all correct. The left-truncation treatment of delayed ISU entry (conditioning on confirmed entry time, S2.3) is standard survival practice, and right-censoring at the last valid observation is domain-appropriate. The pair-conservation arithmetic (1,128 = 749 + 379 = 818 + 310; 818 = 603 + 215), the coverage figures, and the difficulty-strata partitions all cross-check against the tables.

The principal domain weaknesses are: (1) the headline reversal is never connected to measurement physics even though candidate mechanisms are visible in the paper's own design — most notably the split between absolute-nominal thresholds (MATR, ISU) and relative median-of-first-five thresholds (Farasis, Michigan, RWTH), and the known uninformative nature of early capacity fade in the FastCharge cohort; (2) the "inspection cadence prices identifiability" lesson conflates cadence with censoring and with score confidence, and is contradicted in its strict form by the paper's own identifiable-pair fractions; (3) capacity-measurement repeatability — the same order of magnitude as the signal that decides adjacent-session pair orderings — is never discussed; (4) several measurement constructs (grouped/unique RPTs, BEEP summaries, CU/CUv2 sessions, the 0.5–3.0 Ah validity bound) are under-specified or rely on unexpanded jargon. All of these are fixable in text; none requires a new experiment or a new number.

## Major Comments

**M1. The central reversal is left unexplained where domain grounding is available from the paper's own design.**
Section 3.2 states "The central empirical result is a source-family reversal," and S12 concludes "The source-dependent reversal therefore reflects distribution shift of one linear direction across families, not per-family refitting, and no mechanistic attribution is implied by the signs alone." Declining causal claims is defensible, but a JES reader will demand at least candidate mechanisms, and the paper's own frozen rules supply three:

  (a) *Threshold-reference heterogeneity is design-induced and partly mechanical.* Per S2.3, MATR and ISU use frozen nominal absolute references (1.1 Ah → 0.88 Ah; 0.25 Ah → 0.20 Ah), whereas Farasis, Michigan, and RWTH use 0.80 × (median of the first five checks). The normalized feature x5 = q5/q_ref(early) is blind to the absolute capacity headroom that decides an absolute-threshold crossing: two cells with identical x5 can sit at very different distances from 0.88 Ah depending on their absolute starting capacity. A single pooled direction over such features cannot be physically coherent across both threshold types, so a portion of the reversal is plausibly an artifact of the outcome-definition mismatch the authors themselves froze. This must be stated explicitly; otherwise readers will over-interpret "source shift" as cell physics.

  (b) *The MATR inversion of direct position-5 (AUC 0.1237, Table 2) is consistent with a documented property of the FastCharge cohort.* Severson et al. introduced ΔQ(V) features precisely because early capacity fade is a poor predictor of cycle life in that cohort [1]; moreover, LFP cells commonly exhibit an early capacity rise (formation/wetting-related regeneration) over the first cycles, which directly inflates x5 = q5/median(q1..q5) when the prefix sits at cycles 1–5. The manuscript's most striking number — a "fair" baseline performing at AUC 0.12 — should be connected to this literature, with the connection clearly labelled as hypothesis, not attribution.

  (c) The negative standardized coefficient on position-1 capacity (−0.585, S12) is physically suggestive in the same direction (cells whose normalized capacity rises early live longer) and deserves one sentence of discussion alongside the disclaimer.

  Required change: add a clearly-labelled, exploratory hypothesis subsection (§3.2 or §4.1) mapping each family's measurement construct to candidate mechanisms (a)–(c), and state explicitly that part of the reversal is design-induced by threshold-reference heterogeneity.

**M2. The lesson "inspection cadence prices identifiability" is mis-attributed by the paper's own numbers.**
Section 4.2 argues: "First, inspection cadence prices identifiability: the sparse-RPT source left 43.2% of its truth-identifiable pairs issued at the retained margin, against 72.6--76.7% for the denser sources, and its median outcome interval of 118 observation positions (versus 1) shows how sparse reference performance tests widen outcome intervals." Two problems:

  (i) The 43.2% figure is issued-and-identifiable coverage at the result-informed margin m = 0.10, so it mixes score confidence (the margin, itself acknowledged as compressed on some sources) into what is presented as a cadence effect.

  (ii) The identifiable-pair fraction among all cell pairs (reviewer-computed from Table S2.1 counts) is Farasis 3,329/6,786 ≈ 49.1% — the lowest of all sources — versus ISU 14,813/17,766 ≈ 83.4%, even though ISU has by far the widest outcome intervals (median 118 raw positions, S2.2). Farasis identifiability is limited chiefly by its 59/117 right-censored cells (censor–censor and event–censor unidentifiability), i.e., by test-termination policy, not by RPT spacing. Meanwhile, the cleanest cadence demonstration in the paper's own data is Michigan (777/780 ≈ 99.6% identifiable) versus RWTH (749/1,128 ≈ 66.4%): both have zero censoring, all events, and all width-1 intervals, so the difference is purely how many pairs share a crossing position — i.e., check-session cadence relative to fade dynamics.

  Required change: report the per-source decomposition of unidentifiable pairs into event–event overlap, event–censor, and censor–censor components; restate the lesson as "inspection cadence and stopping policy jointly price identifiability"; and support it with the Michigan-versus-RWTH contrast rather than the margin-confounded ISU coverage number. As written, a laboratory practitioner would draw the wrong design conclusion (add RPTs) when their own data show stopping policy can dominate.

**M3. Capacity-measurement repeatability is never discussed, although pair orderings hinge on differences of order σ5.**
The frozen scale σ5 = 0.00989 (§2.5, S3) means the typical between-cell spread of position-5 normalized capacity is about 1% of reference. C/3 and C/5 RPT capacity repeatability in well-run laboratories is typically 0.5–1%. Consequently: (a) the 385 "zero-gap" RWTH pairs — crossings in adjacent check sessions (§3.4) — are decided by fade differences accumulated over a single inspection interval and are plausibly within measurement noise; re-testing could flip their order; (b) ordering near-simultaneous crossings has limited operational value for test-channel triage (they are effectively ties); (c) the abstract's implication that early rankings are decision-grade should be qualified by a repeatability caveat. The paper is meticulous about interval-honesty in the outcome; it should be equally explicit that the *input* measurements carry noise comparable to the decision margins. Required change: add a measurement-uncertainty caveat (no new data needed) and flag the zero-gap stratum as order-within-noise.

**M4. The RWTH session-validity rule (0.5–3.0 Ah) is under-documented in a way that could matter physically.**
Section 3.1 reports 128 invalid session-level observations "all because the frozen 2-A AhStep capacity lay outside 0.5--3.0 Ah," but never states the direction of the violations. This matters: a sub-0.5-Ah capacity check could be genuine severe degradation (or a wrong-rate session); classifying it "invalid" would silently truncate the degradation range exactly where early ranking matters most, whereas above-3.0-Ah violations (e.g., diagnostic sessions at other rates) are benign. Also justify the use of the session *maximum* AhStep as the capacity rather than the completed discharge step (maximum guards against truncated steps but can privilege anomalous ones), and confirm that every cell still retained five valid prefix sessions after the omissions. If all violations were above 3.0 Ah, say so explicitly and this reduces to a documentation fix.

**M5. The "80%-of-reference" estimand differs in kind across families and departs from standard SOH conventions; state the consequences explicitly.**
S2.3 mixes absolute-nominal thresholds (MATR 0.88 Ah; ISU 0.20 Ah; Tongji vs nominal by stratum) with relative thresholds on a median-of-first-five reference (Farasis, Michigan, RWTH). The median-of-first-five reference (a) embeds any pre-reference fade into the denominator, (b) is not the industry-standard SOH convention (nominal, or BOL-measured capacity at a specified rate and temperature after formation), and (c) makes the "crossing" event physically non-comparable across families. The paper says the clocks are not harmonized (§2.3: "they were not harmonized into a post-result absolute-L80 coordinate") but never states what this does to the pooled pair label: a single direction is being learned against outcomes that are not the same physical event. Fold this into the M1 discussion and add one sentence in §2.3.

**M6. Table 2 juxtaposes out-of-fold development rows with the RWTH holdout row in one table.**
Even with the caption's provenance note ("Every metric in this table comes from the A66/A67 pooled logistic score evaluated on A65 out-of-fold rows..."), a reader scanning Table 2 will treat the RWTH row as a fifth same-protocol result. Given the paper's own insistence on evidence roles (§2.1), separate the holdout row — or mark it visually — and restate that the development rows are OOF diagnostics under a result-informed margin, not holdout results.

**M7. The claim that "probability metrics favored direct position-5" is scale-dependent and needs a sensitivity statement or softening.**
Section 2.5 correctly concedes that the direct comparator's "accuracy and AUC are invariant to σ5; only its log loss and Brier score depend on that scale." Yet §3.3 and the abstract report "primary log loss was 0.2173 versus 0.2052, and primary Brier score was 0.0588 versus 0.0565" as evidence favoring direct — differences of 0.012 and 0.002 that depend entirely on the arbitrary frozen scale σ5 = 0.00989 (a pooled development standard deviation, i.e., a researcher degree of freedom). Either show the sensitivity of both models' log loss/Brier to σ5 (the direct model's metrics change with σ5; the primary model's do not) or soften the claim to "no evidence of better probability quality for the primary score." The machine-readable conclusion `no_clear_general_holdout_value_add_over_direct_pos5` is probably still warranted on the accuracy/AUC evidence, but the probability-metric leg should not rest on an unsensitivity-analyzed scale choice.

**M8. "Early life" is never physically anchored.**
The abstract and §1 motivate ranking decisions made "much earlier" than campaigns that "occupy test channels for months or years," but the paper never reports the physical position — cycle number, test time, or throughput — of the fifth check for any family. On MATR the prefix is cycles 1–5; on Farasis it spans five grouped RPT events of unreported spacing; on ISU the fifth C/5 RPT may be months into the test (181 of 189 cells enter after the landmark, §2.3). Without per-source physical positions, the operational triage claim cannot be evaluated, and the cross-source feature heterogeneity that drives the reversal is harder to interpret. The data exist in the frozen constructs; provide the per-source physical position of the five checks and temper the operational claims accordingly.

## Minor Comments

**m1.** Define at first use: BEEP (the data-processing pipeline behind the MATR summary records), CU/CUv2, AhStep, and the source names MATR, ISU/ILCC, and Farasis cell format (§2.2, Table 1). Benchmark jargon should not be assumed of a JES readership.

**m2.** "Farasis uses grouped C/3 RPT order after the fifth unique RPT" (§2.2) versus "the fifth grouped C/3 RPT" (§2.3): define "grouped" and "unique" precisely (multiple C/3 discharges per inspection collapsed into one grouped observation?). The prefix features depend on this definition.

**m3.** σ5 = 0.009889333335771735 (S3): report two or three significant figures in prose; keep full precision in the machine-readable artifacts only.

**m4.** Table 1 would gain nominal capacity, check C-rate, and test temperature per family. Section 4.2 correctly states that a source family "combines cell chemistry, test protocol, temperature and rate regime, capacity-measurement class, reference definition, inspection cadence, censoring, and data processing" — the table should carry those fields.

**m5.** Terminology drift between "issued" and "accepted" (S1.1 says "accepted primary pairs"; §3.1 says "818 pairs were issued"). Use one term for the margin decision and one for identifiability throughout.

**m6.** S2.3 lists an ISU delayed-entry likelihood ("event contribution {S(L)−S(R)}/S(E); right-censor contribution S(C)/S(E)") but the reported pipeline uses deterministic pair separability (S4), which requires no likelihood. State where this contribution actually enters the frozen A67 pipeline, or mark it as construct documentation inherited from the earlier generation.

**m7.** Michigan's endpoint reference uses the median of processed positions 1–10 (§2.3) while the feature window is positions 1–5; explain the asymmetry. Also confirm that zero censoring reflects follow-up extending beyond every crossing rather than a truncation artifact of the processed coordinate.

**m8.** MATR inventory is 135 physical cells (83 events + 51 censored = 134 at risk), whereas the canonical cycled FastCharge cohort comprises 124 cells. Reconcile the counts (batch structure; cells excluded in the original study) in §2.2 or S2.

**m9.** The first BEEP summary record (cycle 1, formation-dominated) appears to be included in the MATR prefix. State whether any cycle-1 screening was applied, since early LFP capacity is formation-sensitive and this bears directly on the x1 coefficient and the MATR inversion.

**m10.** The Figure 2 caption mixes sign conventions ("Positive accuracy/AUC differences favor primary; positive log-loss/Brier differences favor direct"). Ensure per-panel axis labels make the convention impossible to misread.

**m11.** §3.4 "zero-gap" terminology: readers may assume both cells crossed within the same session — which would be unidentifiable under S4. Clarify that zero gap means crossings in adjacent sessions (this is my inference from the counts 385 + 188 + 30 = 603; confirm).

**m12.** Tongji selective accuracy 0.1182 and AUC 0.1106 (S9) are signatures of systematic anti-correlation, not merely low skill; one sentence noting that the margin retained the pairs where the committed model was most wrong would help readers interpret the failure mode alongside the hypothesis list in §3.5.

**m13.** References: verify [9] "Nature 650 (8100)" formatting and the 2026-dated entries [6,7,8,10] for final volume/page data at proof stage. In §4.3, make explicit that Harrell's C-index [14] is the censored-pair discrimination concept the pair task instantiates, with Gönen–Heller [15] as the model-based analogue.

**m14.** Abstract: the sentence "Primary and pooled probabilities are identical; the primary procedure adds issuance" is essential and should precede the margin-0.10 results so the dual label in Table 2 is understood before it is read.

**m15.** Table S2a: at m = 0.25 both AUCs are exactly 1.0000 on 406 pairs. State that this reflects the selected near-separable subset, not perfection on all identifiable pairs.

**m16.** §3.1 says "128 invalid session-level observations" while Table 1 says "128 later records invalid under frozen rules"; align the wording (observation-level omissions, S2.1) so the unit of exclusion is unambiguous.

## Questions to the Authors

**Q1.** MATR: which cells do the 135 inventory cells comprise relative to the canonical 124-cell cycled FastCharge cohort, and does any original-study exclusion criteria differ?

**Q2.** Farasis: what exactly is a "grouped" C/3 RPT, what does "fifth unique RPT" add, how many C/3 discharges underlie one grouped observation, and what physical spacing separated the first five grouped RPTs?

**Q3.** RWTH: of the 128 invalid AhStep observations, how many were below 0.5 Ah and how many above 3.0 Ah? Were any cells' valid capacities near the bounds? Why the session maximum AhStep rather than the completed discharge step? Did every cell retain five valid prefix sessions after the omissions?

**Q4.** Do you agree that part of the reversal is design-induced by the absolute (MATR, ISU) versus relative (Farasis, Michigan, RWTH) threshold references? A per-source check of the direct comparator's sign against threshold type would take one sentence of your frozen output to confirm or refute.

**Q5.** Is the direct comparator's inversion on MATR (AUC 0.1237) consistent with your reading of the known weak predictiveness of early capacity fade in the FastCharge cohort [1] and of LFP early capacity rise? How do you interpret the negative position-1 coefficient (−0.585, S12) in that light?

**Q6.** Per source, what is the decomposition of unidentifiable pairs into event–event overlap, event–censor, and censor–censor components? (Reviewer-computed identifiable fractions of all cell pairs: Farasis ≈ 49.1%, MATR ≈ 78.8%, Michigan ≈ 99.6%, ISU ≈ 83.4%, RWTH ≈ 66.4%.)

**Q7.** What is the sensitivity of the direct comparator's RWTH log loss and Brier score to σ5, and does the "probability metrics favored direct" claim survive, for example, a ±50% change of that scale?

**Q8.** What is the physical position (cycle number, test time, or Ah throughput) of the fifth check for each family?

**Q9.** What are the nominal capacities, capacity-check C-rates, and test temperatures of each family?

**Q10.** Where exactly does the ISU delayed-entry likelihood enter the frozen A67 pipeline, given that the reported pair labels use only interval separability?

**Q11.** Did any Farasis or MATR cell cross the threshold and subsequently recover above it before the next observation, and how did first-passage handling interact with the sparse schedule? (S2.3 documents this only for RWTH as "descriptive".)

**Q12.** Confirm the Table 1 chemistry classifications derive from source metadata — particularly ISU as "NMC" — given the disclaimer that this is "not a new chemistry assay."

## Recommendation

**Minor revision.**

Justification: the capacity-measurement and coordinate bookkeeping is substantially coherent — grouped RPT ordinals, BEEP summary positions, processed Michigan coordinates, ISU timestamp-to-position mapping, and RWTH capacity-check session ordinals are each used consistently within their source, the interval-censoring and right-censoring logic is correct, and the refusal to impute overlapping outcomes is methodologically sound. The quantitative claims I could cross-check against the frozen tables (pair conservation, coverage, strata partitions, margin grid) are internally consistent. The required changes — grounding the headline reversal in measurement physics including the design-induced threshold-reference heterogeneity (M1, M5), correcting the cadence-versus-censoring attribution of the ageing-test design lesson (M2), adding a capacity-repeatability caveat (M3), documenting the direction and consequences of the RWTH validity exclusions (M4), separating the holdout row (M6), and sensitivity-softening the scale-dependent probability-metric claim (M7) — are all achievable in text without new experiments or numbers, consistent with the frozen-results constraint. Acceptance should be contingent on M1–M5; if any requested decomposition (Q3, Q6) cannot be produced from frozen records, the authors must state that gap explicitly rather than leave it silent.
