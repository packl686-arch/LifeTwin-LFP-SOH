# Stanford pinned-processor semantic evidence after A30 and before A33 close

Recorded at **2026-08-24 15:00:44 CST**. This is a post-A30-result,
outcome-free code audit performed while A33/A1 was still running. It is not a
protocol amendment, does not alter A30 or A33, and contributes zero source
families.

## Frozen code identity

The inspected third-party processed-data repository is
`Ruifeng-Tan/BatteryLife` at commit
`3b17bb53202e10711deae0448c91f84144bb3dd9`. The exact file identities are in
the adjacent JSON record. This repository is a pinned third-party processing
implementation, not a first-party Stanford exclusion or measurement authority.

## What the code establishes

1. `preprocess_Stanford.py` copies the raw `temperature` column into
   `temperature_in_C` without an imputation rule.
2. The BatteryLife model loader's five required curve keys exclude
   `temperature_in_C`. Therefore a missing or nonfinite optional temperature
   covariate is not, by itself, evidence that the capacity endpoint is
   physically invalid.
3. Stanford preprocessing deliberately writes discharge capacity as zero on
   nonnegative-current rows and charge capacity as zero on negative-current
   rows. Zero values *within* a discharge-capacity array are therefore expected
   on charge/rest portions; they cannot alone invalidate a cycle.
4. The third-party life-label script uses the maximum discharge capacity within
   each stored cycle. LifeTwin may use this as code-provenance evidence for the
   observation definition, but may not import its lifetime labels.
5. The BatteryLife loader replaces negative-capacity rows by missing values and
   backward-fills them. LifeTwin does **not** silently inherit that imputation;
   any comparable handling requires a separate, prospectively locked
   sensitivity protocol.

## What this does not establish

- It does not make A30 pass. A30 remains a completed diagnostic scientific-gate
  failure with 181/181 whole-sequence semantic-QC failures and a permanently
  non-model-eligible prefix.
- It does not change or relax A33 while A33 runs.
- It does not prove that a cycle whose *maximum* discharge capacity is
  nonpositive is valid. That case needs a frozen, position-specific action and
  a complete flow accounting.
- It does not establish measurement comparability with Michigan, MATR, or ISU,
  and it provides no model, endpoint, support, or holdout result.

After A33 closes, only a new dated amendment may use this evidence. That
amendment must separate optional-temperature missingness from endpoint
validity, predefine the treatment of nonpositive cycle maxima, retain the
181-cell ITT ledger, and pass prefix/suffix invariance and position-domain
counterexample tests before another numeric run.
