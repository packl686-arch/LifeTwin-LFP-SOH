# LifeTwin V2.1/A16 — Stanford member-audit permission erratum

Frozen at 2026-08-24 08:11:24 CST after A15 became effective but before any A15 implementation lock, output directory, or Stanford-181 member access.

A15 is preserved and is now superseded for execution. Its validator required a forbidden subset but did not bind the exact allowed-read and allowed-output sets, so a contradictory or expanded permission list could have passed validation. No A15 run occurred and its run ID will not be reused.

A16 uses a new run ID and binds the exact allowed reads, exact allowed aggregate outputs, and exact forbidden operations. The sets must be disjoint and every unlisted read or output is forbidden. The A14 receipt, manifest, and completion marker are bound by exact path and SHA-256. Any change to classification, timing, evidence, permission sets, or scientific boundaries fails closed.

The scientific scope does not change: aggregate anonymous member identity only; no payload decompression, Pickle opcode inspection, deserialization, schema, coordinate, capacity, lifetime, or L80 support. Source-count increment remains zero.
