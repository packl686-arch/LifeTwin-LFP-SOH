# A74R8 skill-assisted evidence revision changelog

## Scope and boundary

This revision follows `LIFETWIN_JES_A74R7_CODEX_HANDOFF_20260829.md`. It changes manuscript exposition, evidence linkage, one explanatory figure, and PDF rendering only. It does not refit a model, reopen a holdout, recompute a frozen metric, change a source role, or add scientific evidence. A74R7 and all experimental payloads remain unchanged.

## Five installed skill collections used

1. **Academic Research Suite — `academic-paper` revision route.** Used to organize the revision as claim-by-claim work rather than free-form rewriting, keep Results separate from interpretation, and retain an explicit limitation and reproducibility boundary.
2. **Nature collection — `nature-polishing`.** Used for sentence-level clarity, terminology consistency, topic-sentence discipline, and removal of vague transitions. The selected axes were research paper, whole-manuscript scope, English, and a generic journal profile adapted to the Journal of Energy Storage.
3. **Claude Scholar collection — `citation-verification`.** Used to separate verified bibliographic metadata from missing source-specific citations. DOI metadata was added for Turnbull and Harrell, and the Kalbfleisch--Prentice edition was completed with its ISBN; no Farasis, ISU, RWTH, or Tongji source citation was invented.
4. **Scientific Agent Skills — `scientific-writing`.** Used to enforce evidence-status wording, reproduce endpoint/entry definitions explicitly, and keep internal process sealing distinct from external or blinded validation.
5. **Research Writing Skill collection — `research-writing-skill`.** Used for journal-facing section coherence, method reproducibility, table/caption alignment, and the final terminology sweep across manuscript and supplement.

`planning-with-files`, `scientific-visualization`, and `pdf` were used only as execution, figure-QA, and rendering support. They are not counted among the five requested research-skill collections.

## Evidence-supported additions

- Added the source-specific endpoint, reference, landmark, censoring, and delayed-entry rules for Farasis, MATR, Michigan, ISU, RWTH, and Tongji.
- Separated the conservative A65 expert-support diagnostic from the final A66/A67 confidence-margin issuance rule. The manuscript no longer implies that A65 support distance was part of RWTH issuance.
- Added the exact family-equal pair weight, `w_(s,k)=N/(S n_s)`, and explained what equal contribution does and does not establish.
- Added the exact direct-position-5 probability formula, direction, population scaling convention, and frozen scale `0.009889333335771735`.
- Added predicted-class tie handling, tied-score AUC handling, log-loss clipping, and the Brier-score convention.
- Added the A65 per-source support diagnostic, the complete Michigan acceptance-count explanation over the frozen margin grid, and the source-family fold boundary.
- Added the RWTH invalid-session accounting: 128 later observations across 41 of 48 cells, with cells retained in the cohort.
- Disclosed that the ninth feature is a constant schema/QC field and that the endpoint difference and slope are algebraically redundant under five equally spaced positions.
- Added exact Tongji and RWTH commitment/truth-access chronology and their distinct frozen gates.
- Added a supplement terminology glossary so that *at risk*, *truth-identifiable*, *issued*, *process-sealed*, and *evidence run* are not used interchangeably.

## Wording and figure corrections

- Rewrote the abstract to exactly 200 words while retaining all unfavorable results and evidence boundaries.
- Kept all five highlights within the Journal of Energy Storage 85-character limit: 71, 68, 62, 70, and 67 characters.
- Retained six keywords.
- Rebuilt Figure 1 so its footer states that final performance uses the confidence-margin and interval-order gates, while A65 source support is a separate development diagnostic.
- Synchronized the public bodies of FULL/SUBMISSION and SUPPLEMENT/SUPPLEMENT_SUBMISSION; only packaging comments and internal provenance/checklist sections differ.

## Validation

- Receipt: `LIFETWIN_JES_A74R8_VALIDATION_RECEIPT_20260829.json` (`status=passed`).
- Claim markers: 23/23, exactly once; 46 claim-evidence hashes independently rechecked.
- Frozen-number check: every A74R7 numeric token remains present except the expected version/date tokens; all protected efficacy strings were found unchanged.
- References: 16/16 numbered references cited; all eight supplement citation keys resolve in `references.bib`.
- Red-line wording scan: zero affirmative SOTA, superiority, external-validation, blinded-validation, or physical-cycle-100 hits.
- Main and supplement submission-body synchronization: passed.
- PDF: 15 pages; extracted-text checks passed; all 15 pages of the final render were visually inspected in contact sheets, with pages 1 and 4 also checked at full resolution.
- Legacy S2 test suite: 8 tests passed using `.venv/Scripts/python.exe`; the original A74R2 S2 no-write validator also passed.

## Intentionally unresolved author decisions

- Corresponding-author email and ORCID.
- First-party source citations/DOIs for Farasis, ISU, RWTH, and Tongji.
- The manuscript treatment of 135 available / 134 analyzable MATR cells relative to the widely cited 124-cell Severson cohort.
- Whether BEEP, CU, and CUv2 should remain archive-native terms or be expanded after source-author confirmation.
- Public repository/archive/DOI publication. No release or registration action was taken.

These unresolved items are not silently filled because doing so would exceed the available evidence or the author's authority.
