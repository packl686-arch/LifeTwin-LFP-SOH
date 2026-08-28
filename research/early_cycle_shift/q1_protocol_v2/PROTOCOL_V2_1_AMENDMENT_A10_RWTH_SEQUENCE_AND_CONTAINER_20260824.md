# LifeTwin V2.1/A10 — RWTH sequence erratum and container-integrity lock

Frozen: 2026-08-24 03:42:30 CST.

This is a forward amendment written after the first-party RWTH archive bytes were acquired but before ZIP-container validation, member listing, header/row access, endpoint aggregation, model locking, prediction, or scoring. A9 remains historical and is not rewritten. Its statement that qualification should precede prediction commitment is prospectively corrected because even an aggregate pass/fail bit can reveal holdout outcome support and influence model or source choices.

At freeze, the archive in custody had byte size `5,444,154,862`, SHA-256 `fec386d79321f4d38f521ec65964f526fc16e1fd230f390389db0a722769d85f`, and leading magic `504b0304`. Windows download provenance identified the first-party RWTH record and `Rawdata.zip` host URL. The browser did not expose HTTP status, Content-Length, Content-Type, ETag, or Last-Modified for the successful transfer; these fields must remain explicitly unknown. No ZIP member name, CSV header/row, numeric value, individual outcome, or aggregate qualification count had been opened.

## Immediate authorized action

A10/A1 may recheck byte size, stream the full archive for SHA-256, read the four magic bytes, read download provenance, and validate ZIP/ZIP64 EOCD and central-directory boundaries. Variable-length central-directory fields must be skipped by byte length without decoding or returning member names. Member payloads remain inaccessible. The output must separately report download success, byte identity, and ZIP structure integrity.

## Correct prospective order

1. Complete byte/container integrity validation without member names.
2. Before any member access, freeze a separate outcome-free schema/identity-feasibility rule.
3. Obtain a fourth independent, measurement-comparable development family from the frozen development registry; RWTH and the SDU A8 routine endpoint cannot fill this role.
4. Using development sources only, hash-lock features, missingness, candidate and strong-baseline models, source-level nested selection, seeds, interval/survival scoring, source-equal aggregation, common-inspection sensitivities, calibration, multiplicity, and rejection rules.
5. When technically feasible, commit sealed predictions for all 48 first-party-declared RWTH IDs before the custodian reveals endpoint eligibility.
6. The custodian applies the frozen eligibility rule and returns only the minimum source eligibility bit to the modeling path, then scores only after the prediction commitment.

If qualification counts must be exposed before commitment for a genuine technical reason, RWTH must be downgraded to a process-sealed internal holdout with aggregate qualification exposure and another unexposed holdout retained. RWTH can never switch to development because of structure, qualification, or scoring results. It is not external, blinded, or independent external validation.

Training, RWTH qualification, prediction commitment, and scoring remain **No-Go** under A10.
