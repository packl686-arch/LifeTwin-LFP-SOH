# LifeTwin V2.1/A23 — path-aware hierarchical schema correction

Frozen at 2026-08-24 09:54:20 CST while A22 was still running (last seen 40/181), after A21 had closed but before the A22 final aggregate and before A23 implementation or archive access.

A22 proves that a string is consumed in a mapping-key position, but it discards container identity and parent-child path. Consequently, a malformed object can place the four cycle-record fields inside `description`, leave `cycle_data` empty, and still satisfy A22's pathless seven-key union. A22 therefore continues unchanged but is permanently limited to a pathless mapping-key and reconstruction-dependency inventory.

A23 separates the root cell mapping from direct records in the nonempty root `cycle_data` list. The root requires `cell_id`, `cycle_data`, and `nominal_capacity_in_Ah`; every direct cycle record requires `cycle_number`, `current_in_A`, `discharge_capacity_in_Ah`, and `time_in_s`. A known task field at the wrong layer cannot satisfy another layer and fails the hierarchical contract. Forbidden outcome or third-party split keys fail recursively at any depth. Optional coverage is reported by layer rather than required everywhere.

A23 remains a nonexecuting static structure audit. It does not deserialize, reconstruct, interpret numeric values, derive p100 or L80, assess support or measurement comparability, increment a source count, authorize training, or establish JCR Q1 readiness.
