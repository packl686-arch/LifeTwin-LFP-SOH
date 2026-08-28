# Week 20 Reproducibility Candidate V2 Validation

**Date:** 2026-08-23  
**Role:** local candidate inventory validation; no copy, publish, git stage, DOI, or evidence upgrade

## Contract improvements over historical V1

- Canonical manuscript V3, supplement, competitor matrix, audit and Q1 report are exact members.
- Locked globs carry both an expected match count and a path-set SHA-256.
- Canonical versus historical/prospective roles are explicit.
- Path checks and content assertions are reported separately.
- Aggregate CSV/JSON schemas, sensitive individual keys, competitor uniqueness/chemistry, manuscript
  version and six figure callouts are actually inspected.
- Git state is truthfully labelled `uncommitted_workspace_hash_bound_only`.

## Canonical A6 build result

- candidate members: 171;
- content-scanned members: 48;
- content violations: 0;
- all locked memberships passed: true;
- forbidden path markers found: 0;
- files copied/published/staged: false/false/false;
- clean committed publishable revision: false.

The candidate inventory and manifest were rebuilt into a second independent temporary directory. Both
output files were byte-identical. Adding unrelated Markdown files does not change membership because the
canonical manuscript is individually named rather than selected through `manuscript/*.md`.

## Scientific boundary

This validates a release contract and file tree. It does not prove source-level replication, model
accuracy, interval calibration, strong-baseline fairness, or external confirmation. Tongji input, truth
and scoring remain absent from the candidate.
