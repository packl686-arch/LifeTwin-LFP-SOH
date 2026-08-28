# A52R1 D:\\LFPData MATLAB structure inventory

This is an outcome-free candidate screen, not a scientific qualification run.
The frozen scope allowed only candidate byte identity and MATLAB header metadata
(variable name, shape, and MATLAB class). It did not read array values, cell
identities, capacity, lifetime, L80, censoring, labels, or model features.

## Per-file result

| candidate | byte identity | header result | interpretation |
|---|---|---|---|
| `2018-02-20_batchdata_updated_struct_errorcorrect.mat` | verified; 2,022,599,329 bytes | unsupported by `scipy.io.whosmat` (`NotImplementedError`) | no payload or scientific access |
| `2018-04-03_varcharge_batchdata_updated_struct_errorcorrect.mat` | verified; 89,125,795 bytes | unsupported by `scipy.io.whosmat` (`NotImplementedError`) | no payload or scientific access |
| `initialdata_all.mat` | verified; 12,611,247 bytes | header read failed (`TypeError`) | no payload or scientific access |
| `finaldata_4.mat` | verified; 74,727 bytes | header read failed (`TypeError`) | no payload or scientific access |
| `finaldata_6and8.mat` | verified; 150,568 bytes | header read failed (`TypeError`) | no payload or scientific access |

The runner continued per-file after the frozen header-reader errors and wrote
one aggregate record. No candidate reached a numeric endpoint or qualification
stage. The MAT files remain unclassified candidates; any future value access
requires a new dated protocol and a reader that is separately validated for the
observed container format.

## Evidence boundary

`payload_values_read=false`, `individual_rows_exported=false`,
`qualification_attempted=false`, and all source/comparable/model-ready/holdout
increments are zero. This run does not establish that any candidate is a new
source family, has an adequate event count, or is measurement-comparable with
the current LifeTwin estimand. The A52 A1 `TypeError` attempt is retained in
`research/early_cycle_shift/reproducibility/A52_A1_FAILURE_20260826.json` and
is superseded by this per-file-continuing A52R1 screen; neither is a scientific
failure or a zero-event conclusion.

The unique current scientific state remains A44R2: current comparable=0,
model-ready=0, and interval holdout=0. D:\\LFPData has been actively used for
bounded metadata/structure screening, but no D-drive object has entered the
current V2 training, LODO, or holdout path.
