# Post-A44R2 diagnostic addendum — A47R6 forward correction

This addendum supersedes the A47R4 candidate wording in the earlier post-A44R2
diagnostic addendum.  The latest non-current candidate is A47R6; A47R5 remains
immutable and was never executed.

## Boundary

A47R6 is execution-disabled.  It has not opened the three source JSONL inputs,
fit a model, generated a prediction, or accessed Tongji/holdout truth.  Its
strict loader makes malformed identity/reference/endpoint rows fail closed and
counts only predeclared non-primary/not-at-risk exclusions.  The three targeted
tests and hashes are engineering traceability, not scientific evidence.

The current scientific state remains A44R2: current comparable=0,
model-ready=0, interval holdout=0.  A47R2 remains a post-result,
source-within-family exploratory diagnostic; it is not LODO or external
validation.
