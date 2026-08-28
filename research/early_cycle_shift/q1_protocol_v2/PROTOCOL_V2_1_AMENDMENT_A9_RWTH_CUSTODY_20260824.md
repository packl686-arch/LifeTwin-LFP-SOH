# LifeTwin V2.1/A9 — RWTH raw-byte custody amendment

Frozen: 2026-08-24 03:14:30 CST.

This amendment follows the SDU A8 R2 schedule-gate failure and precedes acquisition of any RWTH raw bytes. It does not repair SDU, define an RWTH endpoint, or authorize training.

RWTH remains the next eligible process-sealed internal-holdout candidate in the A4 source order. The first-party record identifies 48 Sanyo/Panasonic UR18650E NMC/graphite cells with regular RPTs; the stated performance measure is the 2 A discharge capacity.

The only permitted A9/A1 action is to download the first-party `Rawdata.zip` into the explicit custody directory, record byte size and SHA-256, and check the leading ZIP magic bytes. ZIP member listing, extraction, header/row reading, endpoint aggregation, modeling-path copying, prediction, and scoring remain forbidden until a separate hash-bound qualification rule is frozen. Browser challenge HTML is not accepted as data.

If acquired, the source may only be called a **process-sealed internal holdout candidate with byte custody only**. It is not external, blinded, qualified, or scored.
