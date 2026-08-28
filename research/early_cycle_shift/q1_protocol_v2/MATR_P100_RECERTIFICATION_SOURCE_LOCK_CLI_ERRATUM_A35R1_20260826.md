# MATR A35R1 source-lock CLI forward erratum

This dated erratum was written before any MATR source byte was opened. The
immutable lock and receipt remain unchanged. It binds the final execution CLI
(`scripts/recertify_matr_p100_a35r1_candidate.py`) by SHA-256 because that
wrapper was added after the lock dry-run/apply. This is engineering lineage,
not scientific evidence; training and holdout scoring remain disabled.
