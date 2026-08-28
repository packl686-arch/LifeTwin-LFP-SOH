# LifeTwin V2.1/A11 — RWTH ZIP64 forward correction

Frozen: 2026-08-24 03:45:20 CST.

The A10/A1 container run failed with `multi-disk ZIP is unsupported`. That failed output is immutable and is not retried or overwritten. A post-close diagnostic then read only the terminal EOCD and ZIP64-locator fixed fields. It found traditional EOCD disk values `65535/65535`, 32-bit central-directory size and offset sentinels `4294967295/4294967295`, and a ZIP64 locator declaring disk `0` of exactly `1` disk. No member name, payload, CSV header/row, numeric value, individual outcome, or aggregate qualification count was read.

The failure therefore identifies a parser-order defect, not evidence that the archive is corrupt or genuinely multi-disk: A10 rejected the traditional disk fields before it detected the ZIP64 sentinels and consulted the authoritative ZIP64 EOCD record.

A11 freezes the mechanical correction before its implementation. ZIP64 detection must happen first. A ZIP64 traditional EOCD may use either `0/0` or paired `65535/65535` disk placeholders, but the ZIP64 locator must identify disk `0` and exactly one disk, and the authoritative ZIP64 EOCD must report disk `0`, matching entry counts, and valid central-directory bounds. ZIP32 continues to require `0/0`.

The corrected implementation must use new versioned paths, pass synthetic ZIP32/ZIP64/sentinel/multidisk/truncation tests, be hash-locked before execution, and run under a new ID and output directory. It may read only fixed container records and skip variable fields by length without decoding names. A10/A1 remains a visible failed computation.

RWTH remains a process-sealed internal holdout candidate with byte custody only. Member listing, numeric access, endpoint qualification, training, prediction commitment, and scoring remain **No-Go**.
