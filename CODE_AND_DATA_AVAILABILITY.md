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

## Current public-access and archiving status

The repository is public at https://github.com/maulidahalya/leaf-damage-signal-processing-clean. The first versioned GitHub release (`v0.2.0`) has not yet been published, and no Zenodo record or DOI has yet been verified. Enable this repository in Zenodo before publishing the release so that the new release can be ingested and archived.

The repository contains materials under two different licenses. The software code is licensed under MIT; the original photographs and dataset-specific materials are licensed under CC BY 4.0. The `.zenodo.json` file declares MIT as the primary software license for the GitHub integration. After Zenodo ingests the release, inspect the record and add CC BY 4.0 as an additional license for the photographs and dataset materials using Zenodo's multiple-license interface. Verify that both approved license scopes are visible before citing the record. If the record cannot accurately represent both scopes, create separate software and dataset records and cite each DOI separately.

## Manuscript statement to use after public release

After the repository is public and the relevant archival record(s) are live, replace the bracketed placeholders with the verified version and DOI(s):

> The Python source code and analysis workflow are available at https://github.com/maulidahalya/leaf-damage-signal-processing-clean and are licensed under the MIT License. The ten original leaf photographs (L01–L10) and associated dataset materials are licensed under CC BY 4.0. The version used in this study is archived on Zenodo at [VERIFIED SOFTWARE DOI] and the dataset is archived at [VERIFIED DATASET DOI, if deposited separately].

Do not insert placeholders into the submitted manuscript. Replace them only with verified persistent identifiers, or omit the archival sentence until the DOI has been issued.
