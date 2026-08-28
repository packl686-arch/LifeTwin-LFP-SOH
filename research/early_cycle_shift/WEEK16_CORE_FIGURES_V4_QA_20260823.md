# Week 16 Core Figures V4 Quality Assurance

**Date:** 2026-08-23  
**Canonical figure directory:** `week16_outputs/core_figures_v4_a1/`  
**Evidence role:** presentation and traceability QA only; no scientific evidence upgrade

## Why V4 was needed

The V3 science and numerical values were retained. V4 made two layout repairs identified during full-size review:

1. Figure 1 reduced and repositioned text so the frozen-snapshot and development labels remain inside their boxes.
2. Figure 6 separated each row into title, observed evidence, and italic interpretation lines so the second-row interpretation no longer overlaps the MALE line.

V4 also states the development chemistries explicitly as MATR LFP/graphite and ISU NMC/graphite. No data, cohort, model, seed, threshold, or result was changed.

## Six-figure visual review

All six PNG files were opened at original resolution in the Codex image viewer on 2026-08-23.

| Figure | Review focus | Result |
|---|---|---|
| 1 | box boundaries, arrows, chemistry and evidence-role labels | pass; no text clipping or box overflow observed |
| 2 | seven-model labels, log axis, selected-model and worst-case marks | pass; extreme extrapolation values remain visible rather than hidden |
| 3 | p50 non-identifiability and omission of pseudo-risk curve | pass; p50 is visibly marked `NON-IDENTIFIABLE` and p100 remains separate |
| 4 | family/seed markers, nominal line, width/coverage axes | pass; all marks and labels readable at full size |
| 5 | three delta panels, `x 10^-3` units and decision-identity panel | pass; annotations do not overlap and pseudo-stability caveat is visible |
| 6 | six evidence rows, dotted non-causal connectors and bottom caveat | pass; former row-2 overlap removed |

The review was visual, not a claim that every publisher's final typesetting system will render identically. Vector PDF/SVG files are retained for journal layout, and final page proofs still require publisher-size review.

## Determinism check

The generator was run a second time into:

`C:/Users/76827/AppData/Local/Temp/lifetwin_week16_v4_determinism_20260823_a1/`

The canonical and repeat builds each contained 27 files (18 figure files, eight machine-readable data files, and one figure manifest). Relative-path plus SHA-256 comparison returned:

- canonical file count: 27
- repeat file count: 27
- differing path/hash records: 0
- result: pass

The repeat directory was not deleted. The canonical `figure_manifest.json` SHA-256 is `9409788AFC96EBE21E7C3A0EF50E9A21FDF338A1B6FC15EE10435F999C541238`.

## Manuscript integration check

Manuscript V3 calls Figures 1--6 exactly once and in numeric order, with captions that state the cohort, family/chemistry, aggregation/seed unit, complete-case boundary, and post-result status where relevant. The manuscript validator passed 16/16 checks. Its in-memory negative control removes the Figure 1 caption and verifies that figure integration then fails.

## Boundary

This QA confirms readable, deterministic artifacts and a text--figure--caption link. It does not validate model accuracy, interval calibration, source-population inference, or external confirmation. Tongji input, truth, and scores remained unopened.
