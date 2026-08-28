# Week 20 Source-Level Precision Simulation Attempt A2

**Date:** 2026-08-23  
**Status:** numerically complete; superseded because full-package byte determinism failed  
**Output directory:** `week20_outputs/source_level_precision_v1_a2/`

After the A1 Tk-backend failure, A2 used the non-interactive `Agg` backend and successfully generated 60 scenarios, JSON summaries, and PNG/SVG/PDF figures. A second build showed that the CSV, summary JSON and PNG were byte-identical, but the SVG and PDF hashes differed because Matplotlib embedded dynamic creation metadata. The package manifest consequently differed as well.

The repair was mechanical: fixed SVG/PDF date and creator metadata were declared before rerunning into A3. No simulation parameter, random seed, scenario row, numerical result, or interpretation changed. A2 was not deleted or overwritten.

No battery rows, new source family, Tongji input, Tongji truth, or Tongji score were read.
