# Outcome-safe data acquisition plan V2.0

## Gate target

Execution requires at least four event-bearing development families and two
untouched event-bearing holdout families. Publication-strength breadth is targeted
at seven to eight evaluable families, with at least three held-out families where
practical. Every primary family needs at least 25 cells at risk at p100 and at
least 25 observed post-p100 L80 events under the V2 endpoint.

## Fixed order

1. **NASA Ames local family -- development.** Freeze hashes, deduplicate the four
   repeated B0025--B0028 paths, pin chemistry/model metadata, build outcome-free
   p100 prefixes, and only then derive V2 labels. All ageing and random-walk
   campaigns remain one conservative family.
2. **Stanford formation -- development candidate.** Pin one official version and
   license, audit 186/181/41 identity mappings, and keep raw CC-BY-NC restrictions.
   Do not read numeric outcomes until the snapshot and role receipt are frozen.
3. **CALCE CS2/CX2 -- development reserve.** Acquire only official lifetime data;
   do not substitute the two-cell local A123 characterization asset. Count CALCE
   as one family unless physical and experimental independence is proven before
   outcomes.
4. **RWTH one-shot -- untouched holdout 2.** Freeze the exact official 5.07 GB
   archive, member identities, and 2 A RPT endpoint contract. Numeric prefixes and
   truth remain process-sealed until all development selection is frozen.
5. **XJTU -- holdout reserve.** Use only if a single authoritative version and
   cell mapping are pinned before numeric access.
6. **Tongji -- untouched holdout 1.** Keep the existing qualification package
   closed. It is scored only after the complete V2 model, scorer, threshold,
   environment, and prediction commitment are immutable.

Oxford, HUST, and SNL may test compatibility, small-sample behavior, and heavy
censoring, but they do not count toward the primary event-bearing family gate.

## Acquisition safeguards

- Official first-party source and license metadata only.
- Exact byte size and SHA-256 before parsing.
- Archive safety and member-identity audit before deserialization.
- Original campaign-to-wrapper crosswalk; no aggregator counts as a source.
- Prefix, outcome, and scoring artifacts physically separated.
- No source is reassigned from development to confirmation after numeric outcomes
  are viewed.
- A failed event, license, or identity gate remains failed; thresholds are not
  lowered and another snapshot is not silently swapped in.

