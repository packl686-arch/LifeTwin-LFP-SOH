# SDU A5 outcome-free identity crosswalk

- Members: 86
- Unique Battery_ID values: 86
- One-to-one member/Battery_ID mapping: `True`
- Filename/Battery_ID mismatches: 81
- Unique Protocol_ID values: 16

Only the first record's identity fields were selected. Other tokens in
that record were transiently parsed as CSV strings but were not converted,
reported, or used. This is not an endpoint qualification and does not
retry or overwrite SDU A1.
