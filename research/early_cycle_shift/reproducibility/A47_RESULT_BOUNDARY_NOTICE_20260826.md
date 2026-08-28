# A47 result boundary notice

`a47_interval_aft_baseline_comparison_a1r1` is a completed, post-result,
source-within-family diagnostic.  It is retained exactly as executed and is
not a current-state model result.

The run used the A44R2 development-only endpoint releases for MATR, ISU and
Michigan.  It did not access Tongji or any individual holdout truth, and it
does not add a source family, a comparable family, a model-ready family, or a
holdout.  The reported NLLs are valid only for paired comparisons within one
source and one endpoint construction; they must not be ranked across sources.

Known execution-boundary defects are preserved rather than repaired in place:

- the run identifier and output directory lineage are not fully aligned with
  the forward protocol naming;
- penalty selection did not implement the declared `1e-12` tie tolerance;
- folds are cell-wise and do not establish campaign/protocol/batch
  generalisation;
- NLL is reported as an unweighted mean of fold means rather than a frozen
  row-level OOF estimand;
- only the first ten prefix positions are used and the fit has one initial
  point per fold.

These defects make A47 an exploratory/intermediate diagnostic, not a
confirmatory analysis.  A47R2 is a new, non-current forward protocol and must
not overwrite this directory or retroactively upgrade its evidence.
