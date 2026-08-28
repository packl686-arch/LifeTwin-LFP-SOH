# SDU first-party raw structure audit before numeric access

The Primary-use archive exactly matches the official 2,694,002,794-byte file
and MD5 `15d94a62d47dd9036899889b3f36992d`; its SHA-256 is
`1424a2e3ce551ad79a44679e827f99ef13fa5fdb5f6eec4c4b65d5d0caa56c20`.

The ZIP central directory contains 86 flat CSV members named 1–88 with the
published missing IDs 61 and 62. Total uncompressed size is 10,043,152,260
bytes. The central-directory identity hash over name, size, compressed size,
and CRC is
`0e678620b3166691cf917833b9eb0c9be458a8d2d1bf7df69df81f39a0a8cfcd`.

One bounded first line from `1.csv` was confirmed to be a 15-field nonnumeric
header. Relevant raw fields exist for test time, raw cycle index, current,
voltage, source-provided charge/discharge capacity, battery ID, and protocol
ID. No data row, numeric cycle value, capacity, individual L80, or follow-up was
read.

The representation is therefore structurally eligible for a source-specific
A4 rule. This is not a scientific qualification pass. The BatteryLife SDU
processed wrapper and its capacity-dependent deletions, diagnostic-cycle
replacement, sorting, and renumbering remain forbidden for the primary path.
