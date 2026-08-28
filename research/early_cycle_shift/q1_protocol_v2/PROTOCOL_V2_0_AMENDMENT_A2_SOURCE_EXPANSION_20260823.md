# V2.0 amendment A2: outcome-unopened source expansion

**Amendment ID:** `LIFETWIN_Q1_V2_0_A2_20260823`  
**Issued:** 2026-08-23 22:42:20 +08:00  
**Timing class:** post-qualification-result amendment, before local numeric
Michigan/Stanford capacity outcomes were opened

## Trigger and information already seen

The frozen NASA ordinary-ageing qualification completed after A1. It produced
7 p100 at-risk cells and 3 observed post-p100 L80 events, so NASA failed the
unchanged 25/25 family gate. The aggregate result and its failed gate were known
when this amendment was written. This amendment is therefore not part of the
original V2.0 preregistration.

No threshold, endpoint, estimand, metric, selective-prediction gate, or Tongji
boundary changes. NASA remains failed for the primary gate. The amendment only
adds outcome-unopened, independently generated source candidates needed to test
the already frozen multi-source design.

## New conservative source family

`MICHIGAN_BATTERY_LAB_NMC` combines both University of Michigan Battery Lab
studies available through Battery Archive/BatteryLife:

- the 31-cell stress-factor/expansion study (`MICH`); and
- the 40-cell formation-protocol study (`MICH_EXP`).

They are two campaigns but **one source family**. They must travel together in
every outer fold and can never count as two independent domains. Public study
metadata, chemistry, sample counts, and experimental stop descriptions were
known; local cycle/capacity outcomes and imported life-label files were not
opened at this amendment boundary.

Only cycle-level capacity records may be used to rederive the V2 endpoint.
BatteryLife's imported `Life labels.zip` is forbidden. The processed archive is
an auditable representation, not a new source and not an excuse to merge aliases.
Raw redistribution remains disabled unless the original data terms explicitly
allow it.

## Prospective reserves added before outcomes

Two external-lab reserves are registered now, before any local numeric access:
`SDU_MULTI_STAGE_NMC` and `FARASIS_COMMERCIAL_NMC`. They count only after their
own snapshot, rights, identity, cycle-coordinate, p100 at-risk, and 25-event
gates pass. Adding them now does not claim that they are qualified.

Stanford formation remains the candidate already present in the base role lock.
The official 2024-07-31 CC BY-NC 4.0 archive is the pinned first choice. A
download was started but paused after 18,079,744 bytes because the transfer rate
was not operationally usable; no archive member was listed or opened. A
BatteryLife processed representation may be used only after byte/version and
transformation provenance are frozen, and never as an independent family.

## Revised acquisition order

1. Michigan family (MICH + MICH_EXP held jointly), development candidate.
2. Stanford formation, development candidate.
3. SDU, development reserve.
4. Farasis, development reserve.
5. RWTH, XJTU, and Tongji retain their untouched-holdout roles and custody
   requirements.

The development gate remains at four event-bearing source families. Training,
model selection, and holdout scoring remain No-Go until the gate actually
passes.
