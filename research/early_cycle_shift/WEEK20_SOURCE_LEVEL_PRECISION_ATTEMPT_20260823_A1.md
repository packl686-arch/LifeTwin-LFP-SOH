# Week 20 Source-Level Precision Simulation Attempt A1

**Date:** 2026-08-23  
**Status:** failed during figure export; retained  
**Output directory:** `week20_outputs/source_level_precision_v1_a1/`

The numerical scenario table was written, but Matplotlib selected the Tk GUI backend and failed because the bundled headless runtime could not locate a usable `init.tcl`. No successful simulation package or manifest was declared from A1.

The repair was mechanical: the script now selects the non-interactive `Agg` backend before importing `matplotlib.pyplot`. The corrected run used a new directory, `source_level_precision_v1_a2/`; A1 was not overwritten or deleted.

No battery rows, new source family, Tongji input, Tongji truth, or Tongji score were read in either attempt.
