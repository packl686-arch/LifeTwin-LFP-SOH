# Farasis method and endpoint compatibility snapshot

Created: 2026-08-24 04:42:30 CST. This is a first-party metadata and published-method snapshot, not a LifeTwin numeric result.

The official dataset describes 123 cells in 37 groups and eight cell types; all remain one Farasis source family. Capacity calibration uses periodic C/3 constant-current-discharge reference performance tests (RPTs). The published life target is L90, with a reported aggregate range of 250–1,700 cycles. RPT schedules differ by cell type—for example, 70 cycles for PA and 50 for PD—and the paper generally interpolates between adjacent RPTs to obtain EFC50 features. Seven mission-profile cells have their proprietary cycling portions removed and retain only RPT-related raw data.

These facts matter because the current LifeTwin primary task is a non-interpolated p100 analysis of an observation-defined L80 crossing interval. Farasis therefore has a relevant standardized capacity measurement, but neither an exact common coordinate nor L80 follow-up support has yet been established. The existing 1.7 MB RPT package cannot satisfy the current primary contract by itself.

The 8.99 GB raw archive may answer structure and coordinate questions, but neither successful byte acquisition nor a future 25/25 count is sufficient for analysis eligibility. Future audits must separately establish:

- support: at least 25 p100 at-risk cells and 25 L80 interval events;
- measurement comparability: capacity from the intended C/3 RPT segment under a source-specific reference rule;
- coordinate comparability: a non-interpolated cycle/EFC mapping and valid p100 risk confirmation;
- observation-process sensitivity: cell-type-specific RPT spacing and common-sparsity evaluation;
- representation completeness: explicit handling of the seven RPT-only mission-profile cells.

`number_relationship.xlsx` remains unopened and prohibited because it contains imported cycle-life labels. Published L90 labels or interpolated EFC50 features cannot silently replace the current L80/no-interpolation primary task; that would require a new forward protocol and corresponding re-evaluation of every source.
