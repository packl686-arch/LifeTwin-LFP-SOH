# LifeTwin V2.1/A24 — reconstruction-callsite provenance correction

Frozen at 2026-08-24 10:28:06 CST while A23 was running (last seen 20/181), before its final aggregate and before A24 implementation or archive access.

A23 correctly separates the root cell mapping, the direct nonempty `cycle_data` list, and each direct cycle record. Its reconstruction classifier, however, only inventories global names and opcodes. A `REDUCE` whose stack callable is an ordinary list can therefore be mislabeled as known reconstruction when no unknown `GLOBAL` exists. A23 continues unchanged; its hierarchical result retains its frozen scope, while its reconstruction-dependency label is inventory-only.

A24 carries explicit abstract provenance through memo references. Each `REDUCE` callable must resolve at that exact callsite to `_reconstruct` or `numpy.dtype`; its result records the producer. Each `BUILD` receiver must resolve to an object produced by one of those allowlisted callables. `NEWOBJ` and `NEWOBJ_EX` have an empty class allowlist and therefore fail if encountered; `OBJ` and `INST` fail directly. No phrase such as “not malicious” is permitted. A passing dependency label means only `allowlisted_callsites_resolved_without_execution`, never safe deserialization.

A24 remains nonexecuting and nonnumeric. It cannot establish endpoint support, measurement comparability, source count, model performance, holdout validity, or JCR Q1 readiness.
