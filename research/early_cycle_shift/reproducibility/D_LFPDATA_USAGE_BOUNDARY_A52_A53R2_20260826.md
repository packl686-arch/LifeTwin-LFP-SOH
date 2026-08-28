# D:\\LFPData usage boundary — A52R1/A53/A53R2/A53R3 candidate

This append-only note is the current interpretation of the bounded D-drive
header screens; earlier notes and failed attempts remain immutable history.

* **A52R1** used SciPy `whosmat` on five candidate MAT files and recorded only
  file identity and header metadata. It found two unsupported headers and
  three header-reader errors.
* **A53** used MATLAB `whos -file` on the two unsupported files and observed
  `batch` shapes `[1 47]` and `[1 2]`. Its result is retained as a two-file
  header screen.
* **A53R2** used the corrected MATLAB parser on all five candidates. It
  observed 47 and 2 batch-structure entries plus 11 top-level `table`
  variables named for charge/final conditions. These are metadata tokens, not
  physical-cell, row, capacity or endpoint counts.
* **A53R3** is a non-current forward engineering candidate only. It adds a
  fail-closed rule for zero `A53VAR|` output and regression tests for candidate
  and MATLAB executable hash drift, timeout, nonzero exit and command scope;
  it has not re-read any D-drive file.

All three runs are outcome-free screens. They add zero source, comparable,
model-ready or holdout evidence. No D-drive object enters current V2 training,
LODO or holdout scoring. Any numeric follow-up requires a new protocol freezing
the MATLAB table/struct schema, physical-cell identity crosswalk, measurement
construct and observation coordinate before values are read.
