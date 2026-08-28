# SDU A5 outcome-free identity crosswalk rule

SDU A1 remains an immutable execution failure and has no endpoint/support
result. This new run does not retry A1. It reads exactly one CSV record per
official primary-use member and selects only `Battery_ID` and `Protocol_ID`,
together with the ZIP member name.

CSV parsing necessarily tokenizes the other values in that one record as
strings; they are not converted, reported, compared, or used. No additional
record, second-life file, capacity trajectory, cycle endpoint, or L80 is read.

The audit reports whether the 86 member-to-Battery_ID pairs are one-to-one,
their duplicates, filename mismatches, and Protocol_ID set. A filename mismatch
is not itself a scientific failure. Even a complete crosswalk does not pass the
25/25 gate or authorize a new numeric qualification; that would require a new
dated protocol without lowering the gate. Training remains closed.
