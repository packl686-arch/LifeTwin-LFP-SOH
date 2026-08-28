# A74 same-pair attribution and ablation

**Role:** post-A72R2, result-seen attribution; no refit, no new holdout, no Tongji reopening.

**Machine conclusion:** `no_clear_general_holdout_value_add_over_direct_pos5`.

The A67 primary score is the pooled-logistic score. Therefore primary versus pooled logistic has exactly zero scoring difference on every same-pair comparison; only the acceptance/rejection rule distinguishes the deployed primary procedure from an unselective pooled score.

## Fixed margin 0.10: source-stratified same-pair results

Margin 0.10 was selected after development results were seen. It is retained for lineage and is not described as prospective.

| Dataset / source | Accepted / identifiable | Primary acc | Direct acc | Δ acc | Primary AUC | Direct AUC | Δ AUC | RF acc | RF AUC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| development_OOF / FARASIS_COMMERCIAL_NMC | 2418 / 3329 | 0.783292 | 0.840364 | -0.057072 | 0.742053 | 0.909233 | -0.167179 | 0.636890 | 0.716876 |
| development_OOF / MATR_A123_FASTCHARGE | 5387 / 7024 | 0.984407 | 0.197327 | 0.787080 | 0.995985 | 0.123684 | 0.872301 | 0.978652 | 0.975479 |
| development_OOF / MICHIGAN_BATTERY_LAB_NMC | 0 / 777 | NA | NA | NA | NA | NA | NA | NA | NA |
| development_OOF / UCONN_ISU_ILCC_AGING | 6397 / 14813 | 0.849304 | 0.847272 | 0.002032 | 0.896445 | 0.889096 | 0.007349 | 0.849930 | 0.904279 |
| RWTH_holdout / RWTH_NMC | 603 / 749 | 0.953566 | 0.953566 | 0.000000 | 0.987162 | 0.984870 | 0.002292 | 0.951907 | 0.979768 |

## RWTH multi-margin sensitivity

All models below use exactly the same truth-identifiable pairs accepted by the primary margin at that row.

| Margin | Accepted / identifiable | Coverage | Primary acc | Direct acc | Δ acc | Primary AUC | Direct AUC | Δ AUC |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.00 | 749 / 749 | 1.0000 | 0.899866 | 0.903872 | -0.004005 | 0.972484 | 0.971478 | 0.001006 |
| 0.05 | 677 / 749 | 0.9039 | 0.935007 | 0.935007 | 0.000000 | 0.979812 | 0.978232 | 0.001580 |
| 0.10 | 603 / 749 | 0.8051 | 0.953566 | 0.953566 | 0.000000 | 0.987162 | 0.984870 | 0.002292 |
| 0.15 | 523 / 749 | 0.6983 | 0.967495 | 0.967495 | 0.000000 | 0.994183 | 0.992347 | 0.001836 |
| 0.20 | 464 / 749 | 0.6195 | 0.987069 | 0.987069 | 0.000000 | 0.997398 | 0.997099 | 0.000299 |
| 0.25 | 406 / 749 | 0.5421 | 0.997537 | 0.997537 | 0.000000 | 0.999976 | 0.999976 | 0.000000 |
| 0.30 | 373 / 749 | 0.4980 | 1.000000 | 1.000000 | 0.000000 | 1.000000 | 1.000000 | 0.000000 |
| 0.40 | 272 / 749 | 0.3632 | 1.000000 | 1.000000 | 0.000000 | 1.000000 | 1.000000 | 0.000000 |

## Pair-difficulty finding

Predeclared RWTH strata with at least 25 pairs and simultaneous primary accuracy and AUC gains over direct_pos5: 0.
- None under the frozen rule.

## Tongji failure attribution without reopening Tongji

- **chemistry_mixture — unresolved.** The target mixed NCA, NCM and blend cells, but the sealed aggregate has no chemistry-stratified pair score. Aggregate composition cannot identify chemistry as the cause.
- **endpoint_and_observation_coordinate_mismatch — supported_as_plausible_mechanism_not_causally_identified.** A49 documents incompatible measurement classes, coordinate systems and inspection widths across development sources. A64 used a different dense cycle-based target process, so transport of the ranking score is not identified.
- **prefix_information_or_probability_extrapolation_failure — supported_as_plausible_mechanism_not_causally_identified.** A62 already rejected Michigan under the early-10 selector, while A64 was directionally worse than chance and selection increased risk. This supports an unsupported-transfer or extrapolation mechanism, but aggregate-only evidence cannot separate weak prefix information from scale or sign transport failure.

## Evidence boundary

This analysis adds no new training, no new holdout, no new truth access and no scientific-evidence increment. It is a result-seen attribution of frozen rows. Every margin and stratum defined by the A74 protocol is retained, including null or unfavorable results.

