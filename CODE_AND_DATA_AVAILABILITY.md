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

The repository is public at https://github.com/maulidahalya/leaf-damage-signal-processing-clean. GitHub release [v0.2.0](https://github.com/maulidahalya/leaf-damage-signal-processing-clean/releases/tag/v0.2.0) was published on 2026-12-15 from commit `b914713a60cf75a0dfcd45eeb53856a751a815cd`.

The repository owner supplied [10.5281/zenodo.25227704](https://doi.org/10.5281/zenodo.25227704) as the Zenodo DOI associated with the v0.2.0 release. This file records that DOI as the version-specific identifier for the release. Before using it in a submitted manuscript, verify that its Zenodo landing page identifies this project, version 0.2.0, the expected creator list, and the files archived from the GitHub release. The concept DOI for all versions has not yet been recorded here; it can be added when confirmed from the Zenodo record.

The repository contains materials under two distinct licenses: Python source code, notebook code, and reproduction scripts under MIT; original photographs L01–L10 and dataset-specific descriptive materials under CC BY 4.0. The GitHub integration metadata declares MIT as the primary software license. Check the Zenodo record's Rights/Licenses section and confirm that CC BY 4.0 is also represented for the photographs and dataset materials. Do not assume that the repository's file-level license notices automatically change the Zenodo record-level license metadata. If both approved scopes cannot be represented accurately in one Zenodo record, deposit the dataset separately and cite its DOI separately.

## Manuscript statement

After confirming the Zenodo record metadata and both license scopes, the following statement may be used:

> The Python source code and analysis workflow are available at https://github.com/maulidahalya/leaf-damage-signal-processing-clean. Software code is licensed under the MIT License, while the ten original leaf photographs (L01–L10) and associated dataset materials are licensed under CC BY 4.0. The v0.2.0 release is archived on Zenodo at https://doi.org/10.5281/zenodo.25227704.

If the Zenodo record does not contain the expected release files or does not represent the two license scopes accurately, revise the archive metadata or create a separate dataset record before using this statement in the submitted manuscript.
