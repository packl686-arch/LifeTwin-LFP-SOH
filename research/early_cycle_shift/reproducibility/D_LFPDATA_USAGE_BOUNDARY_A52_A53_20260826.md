# D:\\LFPData usage boundary — A52R1/A53

This append-only note supplements the earlier D-drive inventory; it does not
replace or reset prior source-family evidence.

* **A52R1** screened five MATLAB candidates with SciPy header metadata. Two
  were unsupported by that reader and three returned header errors. No array
  values or identities were read.
* **A53** used MATLAB `whos -file` on the two unsupported files. It observed a
  `batch` struct of shape `[1 47]` and one of shape `[1 2]`, plus date metadata.
  These are 49 batch-structure entries, not a verified physical-cell count.

Both runs are metadata-only candidate screens. They add zero source,
comparable, model-ready, or holdout evidence and cannot be used for endpoint or
model claims. A future value-access route must separately freeze a physical
cell identity/measurement crosswalk and a validated MATLAB struct reader.

The current scientific pointer remains A44R2 with comparable=0,
model-ready=0, and interval holdout=0. D:\\LFPData was actively used within
this explicit boundary; no D-drive object entered current V2 training, LODO, or
holdout scoring.
