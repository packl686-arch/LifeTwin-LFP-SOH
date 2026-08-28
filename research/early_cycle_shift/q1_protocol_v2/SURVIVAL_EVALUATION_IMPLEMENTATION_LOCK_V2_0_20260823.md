# Survival-evaluation implementation lock V2.0

## What this lock does

This document fixes the mechanical interpretation of the V2 censoring-aware
scores before any V2 model prediction is produced. It prevents later code from
quietly treating a censored cell as a known survivor, changing the event bin,
estimating a censoring curve from a sealed holdout, or repairing an undefined
calibration slope with an undisclosed penalty.

It is an implementation lock, not a full preregistration. The V1 H1/H2 failures
and the Michigan/NASA qualification counts were already known. At lock time no
V2 model prediction had been produced, XJTU and SDU numeric outcomes had not
been read, and Tongji model input and individual truth remained unopened.

## Primary log loss in plain language

For a cell that reaches L80, the likelihood says: it survived every completed
time bin before the event and failed in the first bin containing the event. For
a right-censored cell, it says only that the cell survived every bin that was
fully observed before follow-up ended. It does **not** pretend that the cell
would survive later bins.

The cell losses are averaged inside each source family. Family effects are then
averaged with one vote per independent source family, so a large dataset cannot
masquerade as many independent laboratories.

## IPCW secondary scores

IPCW means inverse probability of censoring weighting. It reweights the rows
whose event status is still knowable at a time point to represent rows that
were censored earlier. The censoring curve is fitted only from development
train/validation rows. A holdout identity in that reference is a hard failure.

The frozen support rules are `G(t)>=0.10`, maximum weight 10, effective sample
size at least 30 and at least 50% of test rows, at least five events and five
known survivors at each reported time, and no more than 1% clipped weights.
Unclipped integrated Brier score is the reported estimate; the clipped score
and every failed support gate remain visible as sensitivity evidence.

## Calibration

At each development-selected horizon, a cell censored before that horizon gets
zero weight rather than being labelled event-free. The output includes:

- weighted predicted and observed event probabilities;
- calibration-in-the-large, fitted as an intercept with the prediction logit
  held as a unit-slope offset;
- an unpenalized weighted calibration intercept and slope; and
- equal-count calibration bins and their absolute gaps.

Probabilities are clipped to `1e-6` only for taking calibration logits. Complete
or quasi-complete separation, a singular Hessian, or insufficient event/alive
support is reported as unavailable. No hidden regularization or zero filling is
allowed.

## Boundary

This lock does not open the source-count gate, authorize model training, or
authorize any holdout score. A changed implementation must receive a new,
dated amendment and must disclose whether any V2 predictions were already
seen. The machine-readable JSON is authoritative for constants and source-file
hashes.
