# SDU primary-use diagnostic schedule audit rule — frozen 2026-08-24 03:05:30 CST

This rule was frozen after A8 and its post-close construct audit were visible. It is a post-result descriptive structure audit, not a preregistration and not an endpoint recalculation.

The first-party Zenodo record establishes a diagnostic cycle after every four operational cycles, but it does not publish the exact primary-use modulo offset or capacity step. The official code's `% 5 == 1` and `Step_Index == 15` mapping is explicitly second-life-only. Therefore, the primary-use archive is audited without assuming that mapping is valid.

The one allowed run produces 16 protocol × 5 residue rows and aggregate summaries only. A structural pass requires all 16 protocols to have at least 90% of A8 current-band diagnostic cycles in one common modulo-5 residue and at least 90% of those cycles to have a terminal Step 15 discharge-capacity value. Passing only permits a separately frozen, explicitly post-result A9 diagnostic-capacity design; it does not create A9, change A8, add a source family, authorize training, or authorize holdout scoring.
