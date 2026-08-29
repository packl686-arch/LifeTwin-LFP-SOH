# A74R8 evidence notes

## Scope

These notes record what can be added to A74R8 without changing a frozen result or inferring missing source metadata. The five task-facing skill routes are: ARS `academic-paper` revision, `nature-polishing`, `citation-verification`, `scientific-writing`, and `research-writing-skill`. `planning-with-files` is used only for execution control and is not counted among the five requested academic skill collections.

The non-negotiable boundary is unchanged: Tongji remains a consumed failed process-sealed internal holdout, RWTH remains a process-sealed internal holdout, frozen values are not recomputed, and no external, blinded, independent-validation, model-superiority, SOTA, physical-cycle-100, or absolute-L80 claim is introduced. The conclusion label `no_clear_general_holdout_value_add_over_direct_pos5` remains verbatim.

## Evidence-supported additions

### A1. Source-specific endpoint rules

- Michigan: observation coordinate 100; reference is the median of valid positions 1--10; cells crossing before or at position 100 are excluded from the risk set; exact entry remaining time is zero. Source: `michigan_p100_recertification_a35r1_candidate.py` and `m35r1a1/aggregate_recertification.json`.
- MATR: observation coordinate 100; endpoint reference is the frozen nominal 1.1 Ah; crossing before or at 100 is excluded; exact entry remaining time is zero. Source: `matr35r1a2/aggregate_recertification.json` and A35R1.
- ISU: raw sparse RPT C/5 capacity mapped to documented raw cycling position; endpoint reference is rated 0.25 Ah; 8 exact entries and 181 row-specific delayed entries were recorded. Event and censor likelihoods are conditioned on entry, using `(S(L)-S(R))/S(E)` and `S(C)/S(E)`. Source: `isu35r1a2r1/aggregate_recertification.json` and A35R1.
- Farasis: grouped C/3 RPT ordinal; reference is the median of the first five canonical grouped-RPT capacities; landmark is the fifth unique RPT; primary threshold 0.80, with 0.79/0.81 and persistence/reducer sensitivities. It is not p100, physical-cycle 100, or EFC. Source: A56R6.
- RWTH: valid CU/CUv2 2-A capacity-check ordinal; reference is the median of the five committed prefix AhStep capacities; threshold 0.80 of reference; entry after valid position 5; first later valid crossing gives `(previous valid position, first low position]`; otherwise right-censor at the last valid position. Source: A71R3/A72R2.
- Tongji: exact raw-cycle coordinate; published stratum nominal capacity; inclusive 0.80 threshold; exact cycle 100 risk set; first exact later crossing, otherwise right-censor at last valid post-landmark cycle. Source: A64.

### A2. Holdout gates and chronology

- Tongji A63 protocol frozen at `2026-08-27T20:24:58+08:00`; prediction commitment finalized at `2026-08-27T12:31:50.809691Z`; A64 truth-scoring run started at `2026-08-27T12:50:37.456509Z`. Gate required prefix issue, at least 25 accepted identifiable pairs, coverage >=0.20, accuracy >=0.80, AUC >=0.90, selective-risk improvement >=0.05, and contract pass. It failed.
- RWTH A67 was complete before RWTH listing/numeric access. A71R3 prediction commitment finalized at `2026-08-28T02:39:36.645385Z`; A72R2 permitted truth access started at `2026-08-28T02:53:17.750981Z`. Qualification required 48 total, >=25 at risk, >=25 events, >=25 accepted primary pairs, and >=25 accepted identifiable pairs. The descriptive task gate required accuracy and AUC each >=0.70. It passed, but remains internal process-sealed rather than external/blinded validation.

### A3. A65 support distance versus A66 issuance

- A65 cell distance under expert scaler: `d_e(x)=sqrt(mean(z_e(x)^2))` over nine frozen features.
- A65 pair distance: `max(d_e(x_i), d_e(x_j))`.
- Expert support: pair distance no greater than the frozen linear quantile of that expert's training-cell distances. A65 additionally required enough supported experts, unanimous supported-expert sign, and minimum supported-expert probability margin.
- A66 did **not** retain the A65 support-distance gate. Its fixed selector accepted an immutable OOF row iff `abs(p_pooled-0.5)>=0.10`, then required at least 25 accepted pairs and at least 0.10 family coverage. A74R7 incorrectly blended these two generations; A74R8 must separate them.

### A4. Exact family-equal weighting

For source `s` with `n_s` identifiable training pairs, every pair first receives `1/n_s`; all weights are then divided by their global mean. With `N=sum_s n_s` and `S=4`, the implemented weight is `w_{s,k}=N/(S n_s)`. Thus each source contributes the same total fitted weight and the mean pair weight is one. Sources: `_family_equal_weights` in A61 and the A67 commitment.

### A5. Accuracy/AUC tie handling

- Predicted class is 1 when probability is `>=0.5`; an exact probability tie is therefore assigned to label 1.
- AUC uses rank sums with average ranks for exactly equal probabilities. One-class or empty strata return `NA` with a reason.
- Log loss clips probabilities to `[1e-15,1-1e-15]`; Brier uses the un-clipped committed probabilities.

### A6. Direct position-5 comparator

`p_direct(i,j)=sigmoid((x_{i5}-x_{j5})/sigma_5)`, where a larger fifth normalized capacity predicts that the first cell crosses later. `sigma_5` is the population standard deviation (`ddof=0`) of position 5 over all four A67 development-cell rows. Frozen value: `0.009889333335771735` (the logistic scaler records the numerically equivalent `0.009889333335771744`).

### A7. A65 per-source diagnostic

All four held-out families were rejected by the conservative A65 support/agreement selector. At-risk cells/pairs were Farasis 117/3,329, MATR 134/7,024, Michigan 40/777, and ISU 189/14,813. Accepted counts and coverage were zero for every family. Unselective expert accuracy/AUC were respectively 0.3608/0.3251, 0.1287/0.0369, 0.5122/0.5205, and 0.3192/0.2405. These are A65 development diagnostics, not A66 fixed-margin results.

### A8. Michigan confidence distribution available in frozen A74 output

The frozen margin grid gives 777/777 accepted at margin 0, 2/777 at 0.05, and 0/777 at every margin from 0.10 through 0.40. This is sufficient to explain rejection without a new histogram or recomputation.

### A9. Development folds and grouping

A65 outer folds hold out one complete source family; inner selection leaves out one of the remaining full source families. The result is source-family isolated, but no consistently available campaign/protocol/batch grouping was used. Pair rows share cells and are therefore not independent observations.

### A10. RWTH invalid later sessions

The 128 invalid items are session-level later CU/CUv2 observations, across 41 of 48 cells (maximum five per cell). Every invalid reason is `RWTH 2-A AhStep capacity is outside the frozen physical range`; the frozen range is 0.5--3.0 Ah after selecting rows with `1.8<=abs(current)<=2.2 A` and taking the session maximum AhStep. The invalid observation is omitted; the cell remains in the ITT/risk flow. The result still has 48 valid endpoint rows and 48 interval events.

### A22. Ninth feature and collinearity

The ninth field is `capacity_valid_count_first5`. It is fixed at 5 in every A67 row, its scaler scale is 1, and its fitted logistic coefficient is exactly 0. It is retained as a frozen schema/QC field and contributes no score variation. The delta and slope are algebraically linked for five equally spaced positions; both remain because A67 was sealed with the nine-field contract. This redundancy is a limitation, not evidence of extra information.

## Citation verification

- Publisher pages verified the metadata for Severson (Nature Energy), BatLiNet (Nature Machine Intelligence), Discovery Learning (Nature), the 2026 meta-learning paper (Energy Storage Materials), Liu et al. (Energy Engineering 123(8), 15), Turnbull (JRSS B 38(3), 290--295; DOI `10.1111/j.2517-6161.1976.tb01597.x`), Harrell et al. (Statistics in Medicine 15(4), 361--387; DOI `10.1002/(SICI)1097-0258(19960229)15:4<361::AID-SIM168>3.0.CO;2-4`), Gönen and Heller (Biometrika 92(4), 965--970), and Kalbfleisch--Prentice (2nd ed., Wiley, 2002; ISBN 978-0-471-36357-6).
- No source-specific Farasis/ISU/RWTH/Tongji citation or DOI is added because the handoff marks those as author-confirmation items.

## Items intentionally left unresolved

- Corresponding-author email and ORCID.
- Primary source citations/DOIs for Farasis, ISU, RWTH, and Tongji.
- Author decision on MATR `135 available / 134 analyzable` versus the widely cited 124-cell Severson cohort.
- Public archive/DOI issuance.
