# Known information before the NASA ageing rule freeze

Generated contemporaneously on 2026-08-23; this is not a retrospective claim of
blinding for the NASA family.

- NASA was already development-only because four CSV-converted cells had been
  used in earlier LifeTwin experiments and post-outcome diagnostics.
- The ordinary ageing directory had 38 MAT files, 34 unique `Bxxxx` IDs, and
  four byte-identical duplicate representations (`B0025`--`B0028`).
- README files disclosed temperatures, current profiles, terminal voltages,
  nominal 2 Ah capacity, some 20%/30% experiment stops, software crashes, and
  anomalously low runs.
- The official catalog disclosed public access, intended prognostic use, and
  the general data schema. Its license field was not a named license.
- File hashes, sizes, MATLAB 5 headers, and top-level struct names were known.
- No numeric array from the 34 ordinary-ageing MAT identities had been loaded.
- Random-Walk files had already been opened under access record
  `ACCESS-20260823-Q1V2-001` for schema/comment counting. That access does not
  make NASA outcome-naive and is not used to choose the ordinary-ageing 2.7 V
  endpoint.
- No Tongji truth or score was opened for this rule.
