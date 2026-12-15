# Source and data provenance

- The dataset contains the ten user-supplied leaf photographs, copied without image editing; the analysis input images remain unchanged. A separate display-only copy of L05 is provided at figures/L05_upright.webp, rotated 90° clockwise losslessly for portrait presentation and excluded from the analysis manifest.
- manifest.csv records the current L01–L10 mapping to original upload filenames. The mapping follows chronological upload order, a convention the user accepted for the manifest; this is not an independent field-log verification of every sample identity.
- The L07 and L06 examples in the earlier Figure 2 were visually cross-checked against their corresponding dataset samples. The remaining sample identities should be checked against the original field log if available.
- paper_reference_table1.csv and paper_reference_table2.csv are generated from current pipeline outputs by update_manuscript_tables.py.
- paper_reference_table1_original.csv and paper_reference_table2_original.csv preserve the numerical tables from the earlier manuscript draft.
- results/comparison_to_paper.csv checks current computed values against revised manuscript tables; results/comparison_to_original_manuscript.csv preserves comparison against the earlier draft.
- results/ contains outputs computed by leaf_damage_pipeline.py, plus bootstrap summaries and supporting statistics generated from those outputs.
- The original scripts named in the earlier manuscript and original saved segmentation masks or feature vectors were not available when this reconstruction was prepared.
- The repository owner confirmed that all relevant rights holders and co-authors approved public release and the proposed license scopes: CC BY 4.0 for the photographs, L05 display derivative, and dataset-specific descriptive materials, and MIT for Python source code. The current notices are provided in dataset/LICENSE-CC-BY-4.0.txt and LICENSE.
- The dataset has no independent expert-validated ground truth. Computed damage percentages are algorithm-derived estimates, not manually verified biological measurements.