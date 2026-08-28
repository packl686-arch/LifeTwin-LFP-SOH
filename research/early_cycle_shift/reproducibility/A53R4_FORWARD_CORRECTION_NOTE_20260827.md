# A53R4 forward correction (candidate only)

A53R2 remains an immutable completed metadata-only screen and A53R3 remains an
immutable non-executed candidate. A53R4 is an append-only successor that closes a
run-level status gap: `completed_outcome_free_matlab_header_inventory` is emitted
only when every candidate has `completed_header_only`; one or more file failures
produce `partial_failed` or `failed_closed` and a non-zero CLI exit.

The correction is engineering-only. No MATLAB candidate was read under A53R4, no
values or identities were opened, and all scientific increments remain zero. A
future execution still requires a pre-read RUN_STARTED/terminal chain and a new
output directory. The current scientific pointer remains A44R2.
