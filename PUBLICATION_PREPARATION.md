# Publication preparation and revised analysis

Repository: https://github.com/maulidahalya/leaf-damage-signal-processing-clean

## Revised manuscript basis

The current manuscript uses the latest image-derived run from the ten supplied photographs, with k = 4 and production morphology parameters retained at opening 0.02ℓ and closing 0.06ℓ. Earlier Table I and Table II values are preserved in paper_reference_table1_original.csv and paper_reference_table2_original.csv; they are not used as targets for the revised manuscript.

## Updated Table I results

| Metric | Current result |
|---|---:|
| Leaves | 10 |
| Total lesion objects | 812 |
| Perforated objects | 240 |
| Non-perforated necrotic objects | 572 |
| Mean perforation area | 2.35% |
| Mean necrotic area | 7.03% |
| Mean reconstructed margin deficit | 5.50% |
| Mean total estimated damage | 14.88% |
| SD of total estimated damage | 3.20 |
| Bootstrap 95% CI for total estimated damage | 12.89–16.71% |

The margin-deficit component is computed from the difference between the reconstructed outline and observed outline. It is an algorithm-derived estimate, not an independently observed or manually annotated area. Its contribution is sensitive to morphological reconstruction settings and is treated as a limitation in the revised paper.

## Updated Table II results

| Association | Spearman rho | Permutation p |
|---|---:|---:|
| Transect peaks vs. object lesion density | 0.564 | 0.097 |
| Spectral scale vs. median lesion diameter | 0.770 | 0.014 |
| Contour RHF vs. margin deficit | -0.588 | 0.078 |
| Contour RHF vs. leaf solidity | -0.370 | 0.303 |
| Haar detail energy vs. total damage | -0.042 | 0.919 |

Only the spectral-scale association is statistically supported in this ten-leaf sample. Transect peak density is positive but not significant; the remaining descriptor associations are also not statistically significant.

## Other updated findings

- Perforated and necrotic area fractions are negatively associated across leaves (rho = -0.82, permutation p = 0.0055); this exploratory compositional association is interpreted cautiously.
- Perforated lesions have similar median equivalent diameter to non-perforated necrotic lesions (1.69% vs. 1.70% of leaf length; descriptive Mann–Whitney p = 0.211), but lower circularity (0.75 vs. 0.90; descriptive p = 0.002).
- Mean perforation-rim contrast is 5.55σ (bootstrap 95% CI 4.55–6.59σ); the mean profile approaches baseline at about 10–12 px.
- Median RHF rotation/scale CV is 4.11%; maximum is 6.95% for L09.
- Mean total estimated damage ranges from 16.99% at k = 3 to 12.76% at k = 5; leaf ranking stability remains high (minimum pairwise Spearman rho = 0.915).

Lesion-level tests are descriptive because lesions are nested within ten leaves. The paper does not claim independent accuracy because no expert-validated ground truth is available.

## Remaining before public release

1. Confirm the L01–L10 sample mapping against the original field log, if available.
2. Obtain co-author approval for the revised numerical results, interpretation, title, and intended license scopes, where applicable.
3. Complete a full review of reachable Git history, repository files, and GitHub Actions logs for credentials, personal/private information, and material not cleared for release.
4. Request GitHub Support review of cached historical commits and old Pull Request #2/#3 references. Active branch history checks do not prove that GitHub's cached commit pages or PR refs have been purged.
5. After the privacy and research-review gates are satisfied, change repository visibility to public and verify access while signed out.
6. Enable the GitHub–Zenodo integration, review metadata and the separate software/dataset license scopes, then create a versioned GitHub release.
7. Verify the exact Zenodo record(s) and DOI(s) before adding persistent identifiers to the manuscript and citation metadata.
