# Protocol V2.1/A30 — Stanford archive path/identity erratum

Frozen at `2026-08-24T12:50:45+08:00`, before any Stanford scalar numeric
access or endpoint result.

A27 paired a 6,534,047,028-byte size and SHA-256
`0b79cbec...e2548` with `D:/LFPData/BatteryLife_v11_Stanford_processed/Stanford.zip`.
A read-only filesystem check after A29 became effective showed that this path
currently contains a 1,353,123,197-byte file. Its SHA-256 was not computed and
no member was opened.

The byte identity in A27 actually matches the A14 custody artifact:

`D:/LFPData/_lifetwin_custody/STANFORD_181_PROCESSED_ACQUISITION_V2_1_A14_A1/Stanford_2.zip`

A14's completed-status, protocol-receipt, and effective-manifest hashes are
bound here. A26 already used this same custody path and independently verified
the expected size and SHA-256 before its static audit.

A30 supersedes only A27's archive path field. Size, SHA-256, all A29 flow and
coordinate rules, A28 numeric QC, the 10/10 reference, support/comparability
separation, and all holdout restrictions remain unchanged. The executor must
recompute the exact size and SHA-256 before accessing any member; it may not
search for or substitute another archive. A29's run ID is retired without
execution and A30 receives a new run ID.

This path correction is custody engineering, not source support, endpoint,
model, or validation evidence. Training and holdout scoring remain No-Go.
