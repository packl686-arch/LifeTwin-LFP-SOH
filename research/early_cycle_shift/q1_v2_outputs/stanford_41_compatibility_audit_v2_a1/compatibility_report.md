# Stanford 41-cell processed representation compatibility audit

Status: completed without numeric outcome access; excluded from the primary
source gate.

The exact BatteryLife Processed v11 `Stanford.zip` was verified at
1,353,123,197 bytes, MD5
`6d6892eb5bd1b836635e5786c2b90c6a`, and SHA-256
`6e367548ea413cdc837d93b92b9d264e060ce39ba994f4aa8a0b422f810c24b5`.
Its central directory contains exactly 41 Pickle members with 4,244,714,362
uncompressed bytes. The member-identity digest is
`cf292cf51c8a6b3fd5fa87b2bb3edaa7fd8c967de236ba91eb39373b427fe7f1`.

One deterministic smallest-name member was inspected with `pickletools` only.
It used protocol 4, exposed the 27 documented BatteryLife keys, referenced no
reconstruction globals, emitted no numeric values, and was not deserialized.
No cycle number, capacity, individual L80, lifetime, or follow-up was opened.

The representation fails before numerical qualification. The cited experiment
has 186 physical cells, the later processed wrapper advertises 181, and this
archive contains 41 IDs (Nova Regular 191--230 plus three reference IDs, with
gaps). No authoritative 186/181/41 identity-and-exclusion crosswalk is
available. The public analysis code also discusses cells that successfully
reached end of life and testing failures, so an outcome-dependent subset risk
cannot be dismissed. In addition, the downstream README calls the cells 18650
cylinders while the first-party paper and preprocessor identify 0.24 Ah pouch
cells.

Therefore `41 > 25` is not treated as a qualification pass. This wrapper does
not count toward the development-family gate, is not deserialized, and cannot
be counted separately from any 181- or 186-cell representation. The final Q1
analysis requires the 181-cell processed wrapper or the current first-party
release, an explicit exclusion crosswalk, and a new pre-numeric rule. Training
remains No-Go.

