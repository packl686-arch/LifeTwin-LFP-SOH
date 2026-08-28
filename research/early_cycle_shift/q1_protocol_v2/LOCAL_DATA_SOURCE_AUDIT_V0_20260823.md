# Read-only audit of `D:\LFPData`

**Audit date:** 2026-08-23  
**Access level:** directory names, file metadata, README/documentation, and prior
frozen aggregate qualification reports only. Tongji model input and individual
truth were not opened.

## Direct answer

The large battery data live outside the Git workspace at `D:\LFPData`. The
workspace contains adapters, manifests, aggregate qualification evidence, and
small derived releases; it does not contain a second full copy of that data.

At audit time drive D had about 65.99 GB free. A local folder is not automatically
an independent usable source: wrappers, repeated copies, short characterization
tests, and under-followed cohorts must be excluded or grouped conservatively.

## Local inventory and scientific role

| Local item | Metadata-only inventory | Conservative interpretation | V2 use |
|---|---:|---|---|
| MATR root MAT files + `FastCharge` | frozen earlier; 135 raw candidates in the qualified campaign | one MATR/Severson family, not multiple batches | seen development |
| `ISU_ILCC_Figshare_v2_*` | 251 official IDs in frozen archives | one UConn/ISU/ILCC family | seen development |
| `HUST_Mendeley_v2_original` | 77 cells | one family; prior event gate failed with zero events | censoring stress only |
| `SNL LFP` | 30 local LFP pairs | one SNL family; prior event gate failed with seven events | censoring stress only |
| Tongji metadata/raw/custody | 130 raw identities; prior aggregate qualification passed | one three-stratum family | input/truth unopened holdout |
| `11. Randomized Battery Usage Data Set` | 28 MAT cell files, 28 mirrored R objects, seven README groups; about 1.20 GB | all seven NASA Ames random-walk cohorts grouped as one family | prospective development candidate |
| `5. Battery Data Set` | 38 MAT paths but 34 unique battery IDs; B0025--B0028 are duplicated in two folders; about 0.21 GB | NASA Ames ageing campaigns grouped with the NASA random-walk activity at the conservative family level | same NASA candidate; never count duplicates |
| `Oxford` | eight Kokam pouch cells; about 0.27 GB; ODbL documentation present | independent but too small for the 25-event primary gate | diagnostic only |
| `CALCE_A123` | 36 spreadsheets from two A123 cells across OCV/dynamic temperature tests; about 0.27 GB | SOC/characterization asset, not lifetime ageing | excluded from lifetime task |

## Consequences

1. Existing local bytes do not yet provide four eligible development families
   plus two eligible holdouts.
2. NASA must be qualified under one conservative family ID before it can count.
3. Oxford and local CALCE A123 cannot be used to inflate the source count.
4. At least one sizeable independent development source and one second untouched
   event-bearing holdout must still be acquired and audited.
5. Tongji remains useful only if its input and truth stay closed until every
   protocol, source, model, and identifiability gate has passed.

## Official provenance checked

- NASA Open Data identifies the ageing data as NASA Ames PCoE run-to-failure
  experiments and the random-walk data as a coordinated series of 18650 studies.
- Oxford's official archive identifies eight Kokam pouch cells, DOI
  `10.5287/bodleian:KO2kdmYGg`, under ODC-ODbL.
- CALCE's official data page identifies its A123 asset as LFP OCV/SOC and dynamic
  profile characterization, not a lifetime cohort.

Exact official URLs and retrieval dates belong in the future data-provenance
manifest; this audit does not redistribute raw data.

