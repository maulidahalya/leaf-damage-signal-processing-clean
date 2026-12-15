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

## Verification completed on the clean repository

- The latest full reproducibility audit passed on commit 501f3676677f43521db613073b22d257de5f6a18 (GitHub Actions run 49485944211). The image-analysis pipeline, diagnostics, manuscript consistency check (126/126), and notebook execution all succeeded.
- The pipeline processed L01–L10; morphology and perforation diagnostics completed; manuscript tables were regenerated; the validation report passed 126/126 checks with zero mismatches; and the Jupyter notebook executed successfully.
- The run uploaded the `leaf-damage-computed-results` artifact (11,559,004 bytes), containing computed tables, diagnostic reports, intermediate masks, and figures.
- A preliminary automated screen covered all 52 tracked text files and the full Actions job log for common credential patterns, personal email/phone patterns, and local user-directory paths. No credential patterns were found. The only personal-path match in the Actions log was the standard temporary `/home/runner` path.
- All 11 WebP files were checked for an EXIF chunk; none was present. The images contain an ICC color-profile chunk.
- All ten original photographs and all 17 generated figure images (overview, processing preview, analytical plots, and per-leaf processing figures) were visually reviewed. They show leaf specimens and surrounding vegetation; no faces, documents, labels, or obvious personal identifiers were visible.
- The crowded x-axis labels in `fig_signal_estimators.png` were corrected using scientific notation. The updated figure was regenerated and visually checked in the successful reproducibility run.
- These automated checks do not replace a human review of image content, rights, author/co-author approval, sample provenance, or every public-facing research claim.

## Remaining before Zenodo archival and manuscript DOI claim

1. The manifest maps L01–L10 by chronological upload order, as accepted for the current repository. L06 and L07 were cross-checked against an earlier figure. This convention is documented; it is not an independent field-log verification of every sample identity. If the original field log is available, use it for a final sample-identity check.
2. The repository owner confirms that all relevant rights holders and co-authors have approved the author list, ORCID, revised numerical results, interpretation, title, public release, and the proposed license scopes (MIT for code and CC BY 4.0 for photographs/dataset materials).
3. The current repository intentionally excludes `annotations/manual/` and `annotations/derived/` through `.gitignore`; confirm that no separate annotation files are intended for publication.
4. The repository is now public. Public visibility exposes the repository contents and commit history; retain the separate original repository as a private archive if desired.
5. Confirm that the GitHub account is connected to Zenodo and that this exact repository is enabled in Zenodo before publishing the first release. Zenodo automatically ingests new releases only after repository integration is enabled.
6. After Zenodo ingests the release, inspect the record and add CC BY 4.0 as an additional license for the photographs and dataset materials. The `.zenodo.json` file declares MIT as the primary software license. Verify that both approved license scopes are visible. If the record cannot accurately represent both scopes, create separate software and dataset records.
7. Create the first versioned GitHub release using tag `v0.2.0`. Wait for Zenodo to process that release, then verify the archived version, both license entries, creator metadata, and DOI.
8. Add only the verified version DOI (and concept DOI, if supplied) to the manuscript and citation metadata.

The clean repository does not contain the old repository's branches, tags, commits, or pull requests. A GitHub Support request about cached historical material would apply only to the separate original repository, not to this clean repository.
