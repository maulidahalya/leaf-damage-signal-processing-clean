# Current manuscript consistency audit

## Status

The revised manuscript adopts the current image-derived pipeline outputs. An earlier local consistency check passed 132/132 checks; the latest post-display-copy strict check passed 126/126 checks on the unchanged original analysis inputs. The automated GitHub Actions workflow reruns the analysis and performs the same checks.

## Current run at k = 4

- 10 leaves processed.
- 812 lesion objects: 240 perforated and 572 non-perforated necrotic objects.
- Mean total estimated damage: 14.88% (SD 3.20; bootstrap 95% CI 12.89–16.71%).
- Mean component areas: perforation 2.35%, necrotic tissue 7.03%, reconstructed margin deficit 5.50%.

## Current Table II associations

| Association | rho | Permutation p |
|---|---:|---:|
| Transect peaks vs. object lesion density | 0.564 | 0.097 |
| Spectral scale vs. median lesion diameter | 0.770 | 0.014 |
| Contour RHF vs. margin deficit | -0.588 | 0.078 |
| Contour RHF vs. leaf solidity | -0.370 | 0.303 |
| Haar detail energy vs. total damage | -0.042 | 0.919 |

## Audit rules

- Current paper_reference_table1.csv and paper_reference_table2.csv are generated from current per-leaf and correlation outputs.
- Earlier manuscript values are preserved in paper_reference_table1_original.csv and paper_reference_table2_original.csv.
- comparison_to_original_manuscript.csv records differences between the earlier draft and current computed results.
- No image-derived measurement is manually replaced with a more favourable value.
- Margin deficit is derived from morphological outline reconstruction and is not independent ground truth.
- Lesion-level comparisons are descriptive because lesions are nested within ten leaves.

A passing consistency check means the revised manuscript tables and reported supporting statistics match the current pipeline. It does not prove segmentation or damage estimates are biologically accurate. The sample remains small (n = 10 leaves), and independent expert-validated annotations are not available.

## L05 presentation orientation

- The analysis input dataset/L05.webp remains unchanged in its original landscape orientation because a rotated source image changes the image-derived metrics.
- A separate lossless 90° clockwise portrait display copy is provided at figures/L05_upright.webp and is not used by the pipeline.
- The pipeline and strict manuscript consistency check passed on the unchanged original dataset (126/126 checks).
- This confirms consistency with current manuscript reference values; it does not establish biological ground-truth accuracy.
