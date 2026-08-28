# A53 D:\\LFPData MATLAB header inventory

A53 is a metadata-only candidate screen. The runner invoked MATLAB's
`whos('-file', ...)` and recorded only variable names, shapes, MATLAB classes,
and byte metadata. It did not evaluate a variable or read/export array values,
cell identities, capacity, lifetime, L80, censoring, labels, or features.

## Header observations

| candidate | verified size | header metadata | bounded interpretation |
|---|---:|---|---|
| `2018-02-20_batchdata_updated_struct_errorcorrect.mat` | 2,022,599,329 bytes | `batch` `[1 47]` `struct`; `batch_date` `[1 10]` `char` | 47 batch-structure entries, not a cell count |
| `2018-04-03_varcharge_batchdata_updated_struct_errorcorrect.mat` | 89,125,795 bytes | `batch` `[1 2]` `struct`; `batch_date` `[1 20]` `char` | 2 batch-structure entries, not a cell count |

The two headers therefore expose 49 batch-structure entries in aggregate, but
no evidence yet identifies physical cells, follow-up, endpoint observations,
or an analysis coordinate. The result is a candidate feasibility signal only:
it does not satisfy the current support gate or measurement-comparability gate.

## Boundary and next action

All scientific increments are zero (`source_family=0`, `comparable=0`,
`model_ready=0`, `holdout=0`). The files remain D-drive candidates. Any future
numeric access needs a new dated protocol that freezes an outcome-free MATLAB
struct identity/measurement crosswalk, uses a reader contract tested against
these files, and separates batch records from physical-cell records. No
current V2 training, LODO, or holdout path consumes these files.

This screen is independent of and does not overwrite A52R1. A52R1's three
SciPy header failures and two unsupported-reader records remain immutable;
A53 only adds a MATLAB header route for the two unsupported files.
