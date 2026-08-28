# A53R3 forward correction (candidate only)

A53R2 remains an immutable completed metadata-only screen, bound to its
original runner and test hashes. A53R3 is a non-current, non-executed
engineering candidate created after review of that run. It tightens the
header protocol so a MATLAB exit code of zero with no `A53VAR|` records is a
failed header protocol, not a successful empty inventory. It also records
candidate and MATLAB executable identity gates, timeout/nonzero behavior, and
the command whitelist in regression tests.

No MATLAB candidate was re-read under A53R3, no values or identities were
opened, and all scientific increments remain zero. A future execution would
require a new RUN_STARTED/terminal chain and a new output directory; the
current scientific pointer remains A44R2.
