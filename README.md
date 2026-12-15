# Few-Sample Signal Processing for Mangrove Foliar Damage

Reproducible Python implementation and ten-image dataset accompanying:

*Few-Sample Signal Processing for Quantifying Foliar Damage in Mangrove Leaves Using Fourier, Spectral and Transect Analysis.*

## Repository contents

- `leaf_damage_pipeline.py` — image-processing and signal-analysis pipeline.
- `notebook_leaf_damage.ipynb` — end-to-end Jupyter walkthrough.
- `dataset/L01.webp`–`dataset/L10.webp` — ten original leaf photographs.
- `manifest.csv` — mapping from L01–L10 to original uploaded filenames.
- `results/` — computed tables and supporting outputs.
- `LICENSE` — MIT License for software code.
- `dataset/LICENSE-CC-BY-4.0.txt` — CC BY 4.0 notice for the photographs and dataset materials.

## Licensing

Licensing is intentionally separated by material type:

- **Software:** Python source files, notebook code, and reproduction scripts are licensed under the MIT License (see `LICENSE`).
- **Photographs and dataset:** the ten original leaf photographs L01–L10 and their dataset-specific descriptive materials are licensed under CC BY 4.0 (see `dataset/LICENSE-CC-BY-4.0.txt`).
- **Research outputs:** computed CSV tables, masks, and figures should be interpreted as research outputs derived from the photographs and code. Their reuse follows the CC BY 4.0 dataset license where they contain or reproduce the licensed dataset material; software code remains under MIT. Any third-party material is excluded unless separately identified.

For CC BY 4.0 reuse, provide appropriate attribution, link to the license, and indicate whether changes were made. See https://creativecommons.org/licenses/by/4.0/.

## Reproducing the analysis

The pinned environment used for the reproducibility workflow is Python 3.13.

```bash
python -m venv .venv
```

Windows PowerShell:
```powershell
.venv\Scripts\Activate.ps1
```

macOS/Linux:
```bash
source .venv/bin/activate
```

Install the pinned packages and reproduce the current analysis:
```bash
python -m pip install -r requirements-lock.txt
python leaf_damage_pipeline.py --input-dir dataset --output-dir results --k 4
python update_manuscript_tables.py --computed-dir results
python validate_paper_results.py --computed-dir results --strict
python reproduce_reported_tables.py --computed-dir results --output results/manuscript_table_reference.md
```

Or use:
- Windows: `RUN_REPRODUCTION.bat 4 --strict`
- macOS/Linux: `bash run_reproduction.sh 4 --strict`

## Jupyter Notebook

Install notebook tools with `python -m pip install -r requirements-notebook.txt`, start JupyterLab using `jupyter lab`, then open `notebook_leaf_damage.ipynb` and run all cells.

## Outputs

The pipeline writes per-leaf and per-lesion CSV measurements, segmentation quality-control tables, correlation results, sensitivity and rotation/scale diagnostics, intermediate masks under `results/intermediate/`, and figures under `results/figures/`. These are generated outputs, not independent expert-annotated ground truth.

## Interpretation limits

The current analysis processes ten photographs. Damage percentages are image-derived estimates and have not been validated against independent expert annotations. Margin deficit is estimated through morphological outline reconstruction. Lesion-level tests are descriptive because lesions are nested within ten leaves. The dataset does not establish the biological cause of visible damage.

## Publication and archival status

This repository is being prepared for public release. The repository remains private until the owner completes the public-visibility step. No public GitHub release or Zenodo DOI should be cited until the public release and archival record have been verified. See `CODE_AND_DATA_AVAILABILITY.md` and `RELEASE_CHECKLIST.md`.
