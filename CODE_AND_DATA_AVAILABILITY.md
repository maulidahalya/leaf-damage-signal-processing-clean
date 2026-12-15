# Code and data availability

## Materials and licenses

The research package contains the Python analysis pipeline, Jupyter Notebook, reproduction and validation scripts, pinned dependency specifications, the ten author-taken leaf photographs (L01–L10), the sample manifest, computed tables, generated intermediate masks, and figures. The ten analysis input photographs remain unchanged. For portrait presentation, figures/L05_upright.webp provides a separate lossless 90° clockwise display copy of L05; it is not used as pipeline input.

The repository owner confirms that the ten photographs L01–L10 were taken by the owner and confirms that all relevant rights holders and co-authors have approved public release and the following license scopes:

- **Code:** Python source code, notebook code, and software/reproduction scripts are licensed under the MIT License (see the repository-root `LICENSE` file).
- **Photographs and dataset:** the ten original leaf photographs L01–L10 and dataset-specific descriptive materials are licensed under the Creative Commons Attribution 4.0 International License (CC BY 4.0; see `dataset/LICENSE-CC-BY-4.0.txt`).

The two license notices apply to different material types. Third-party materials, if any, are excluded unless separately identified. The CC BY 4.0 license requires appropriate attribution, a link to the license, and an indication of changes. License text: https://creativecommons.org/licenses/by/4.0/legalcode.

## Reproducing the analysis

Using Python 3.13 from the repository root:

```bash
python -m pip install -r requirements-lock.txt
python leaf_damage_pipeline.py --input-dir dataset --output-dir results --k 4
python update_manuscript_tables.py --computed-dir results
python validate_paper_results.py --computed-dir results --strict
python reproduce_reported_tables.py --computed-dir results --output results/manuscript_table_reference.md
```

For an interactive run, install `requirements-notebook.txt`, start JupyterLab, open `notebook_leaf_damage.ipynb`, and run all cells.

## Research package contents

- Original photographs: `dataset/L01.webp`–`dataset/L10.webp`.
- Sample mapping: `manifest.csv`.
- Main implementation: `leaf_damage_pipeline.py`.
- Interactive workflow: `notebook_leaf_damage.ipynb`.
- Pinned dependencies: `requirements-lock.txt` and `environment.txt`.
- Computed tables and generated outputs: `results/`.
- Table generation and validation: `update_manuscript_tables.py`, `validate_paper_results.py`, and `reproduce_reported_tables.py`.
- Software license: `LICENSE` (MIT).
- Photograph and dataset license notice: `dataset/LICENSE-CC-BY-4.0.txt` (CC BY 4.0).

## Public release and Zenodo archive

The source code and analysis workflow are publicly available in the GitHub repository at https://github.com/maulidahalya/leaf-damage-signal-processing-clean. The first public release is [v0.2.0](https://github.com/maulidahalya/leaf-damage-signal-processing-clean/releases/tag/v0.2.0), published on 2026-12-15 from commit `b914713a60cf75a0dfcd45eeb53856a751a815cd`.

The v0.2.0 research package is deposited in Zenodo at [record 25227705](https://zenodo.org/records/25227705). The repository owner supplied [10.5281/zenodo.25227704](https://doi.org/10.5281/zenodo.25227704) as the Zenodo concept DOI, which identifies the record family across versions. The record page screenshot confirms the project title, version 0.2.0, listed creators, archived ZIP package, and related GitHub repository/release.

The Python source code, notebook code, and reproduction scripts are licensed under the MIT License (see the repository-root `LICENSE`). The ten original photographs (L01–L10) and dataset-specific descriptive materials are licensed under CC BY 4.0 (see `dataset/LICENSE-CC-BY-4.0.txt`). These are separate license scopes. The Zenodo record is categorized as software and its description refers to MIT as the primary software license; the screenshots reviewed do not show the record-level Rights field, so they do not independently establish that CC BY 4.0 is also selected in Zenodo metadata. The dataset license remains explicitly documented in the archived package's license file.

## Manuscript-ready statement

The Python source code, analysis scripts, and Jupyter Notebook are publicly available in the GitHub repository at https://github.com/maulidahalya/leaf-damage-signal-processing-clean (release v0.2.0). The corresponding research package, including the ten original leaf photographs (L01–L10), sample manifest, and supporting analysis materials, is archived in Zenodo at https://zenodo.org/records/25227705 and is identified by the concept DOI https://doi.org/10.5281/zenodo.25227704. Software code is distributed under the MIT License, whereas the original photographs and dataset-specific descriptive materials are licensed under the Creative Commons Attribution 4.0 International License (CC BY 4.0). The L05 portrait-oriented image is a separate display derivative; the original L05 analysis input remains unchanged.

