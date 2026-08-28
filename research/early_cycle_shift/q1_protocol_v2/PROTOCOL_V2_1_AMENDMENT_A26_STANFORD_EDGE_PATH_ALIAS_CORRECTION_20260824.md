# Protocol V2.1/A26 — Stanford edge-path alias correction

Frozen at **2026-08-24 11:33:30 CST**, while A25/A1 had naturally completed
100 of 181 members but before its final aggregate or completion marker existed.
No Stanford numeric value, endpoint count, model result, or holdout result had
been opened.

## Why A26 is necessary

A25 correctly added direct `charge_protocol` and `discharge_protocol` entry
roles, but it routed a child as a protocol list whenever that child container ID
had appeared under either protocol key. A synthetic, outcome-free counterexample
showed that the same valid protocol list could also be referenced by
`description` and still pass. This proves that container identity alone is not
a path proof. A25 also injected its hierarchy callback by temporarily replacing
a module-global A24 callback; its local lock does not constrain unrelated A24
callers.

## Frozen correction

The semantic role is assigned to an **edge**: parent container, current mapping
key, and child container. Only the exact root `cycle_data` edge creates a cycle
list role, and only the exact root `charge_protocol` or `discharge_protocol`
edge creates a protocol-list role. Charge and discharge may intentionally share
one list. If that list or any entry is also reachable through
`description`, `reference`, another auxiliary edge, or a cycle edge, the audit
must traverse and fail that second role rather than let the protocol role wash
it clean. The aggregate must report cross-role aliases explicitly.

A26 uses an explicit hierarchy callback or a wholly local interpreter. It may
not mutate A24 module globals. Concurrent A24/A26 fixtures must keep their own
results, and the A24 callback object identity must be unchanged before and after
every A26 call.

## Evidence boundary

A25 continues to natural close and remains immutable. Even if its internal gate
passes, it cannot prove that no cross-role alias exists. A26 remains a static,
nonexecuting structure and dependency audit: no reconstruction, numeric
semantics, L80 support, measurement comparability, model fitting, or source
increment is authorized. A separate later protocol is required for numeric and
endpoint access.
