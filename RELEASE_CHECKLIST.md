# Public release checklist

## Completed in the clean repository

- [x] Created leaf-damage-signal-processing-clean as a new repository with an empty Git history.
- [x] Imported the complete project snapshot from the original repository without importing its Git history, branches, tags, or pull requests.
- [x] Verified all 63 tracked files match the source snapshot by path, blob SHA, and file mode; no files are missing, extra, or altered.
- [x] Confirmed that commits created in the clean repository use the GitHub noreply address (368304751+maulidahalya@users.noreply.github.com), not the earlier academic-domain address.
- [x] Ten original photographs L01–L10 and manifest.csv are present.
- [x] Analysis scripts, Jupyter Notebook, pinned dependencies, and reproduction documentation are present.
- [x] Current and earlier manuscript reference tables are preserved.
- [x] MIT License is present at the repository root for software code.
- [x] CC BY 4.0 license notice is present under dataset/ for the author-taken photographs and dataset-specific descriptive materials.
- [x] README, Code and Data Availability, dataset documentation, and provenance notes distinguish the two license scopes.
- [x] The original analysis input dataset/L05.webp is preserved unchanged; figures/L05_upright.webp is a separate lossless portrait display copy.
- [x] The annotation app and pipeline assets are included in the imported project snapshot.
- [x] Local manual annotation JSON and generated annotation exports remain excluded by .gitignore.
- [x] Citation and publication-preparation metadata point to the clean repository.
- [x] The repository visibility has been changed to public and the public status has been verified through GitHub.

## Still required before Zenodo archival and DOI claim

- [x] Preliminary automated screen of all 52 tracked text files and the full Actions job log found no common credential patterns or personal email/phone patterns. The only personal-path match was the standard GitHub runner path (/home/runner).
- [x] Checked all 11 WebP images for EXIF chunks; none was present.
- [x] Visually reviewed all ten original photographs and all 17 generated figure images; no faces, documents, labels, or obvious personal identifiers were visible.
- [x] Repository owner confirmed that all relevant rights holders and co-authors approved public release and the proposed MIT (software) and CC BY 4.0 (photographs/dataset materials) license scopes.
- [x] GitHub Actions reproducibility audit passed on code commit 38d34fea860c597aa5e867a4541c708f04ccfd6b (run 49485076378): pipeline, morphology/perforation diagnostics, manuscript consistency validation (126/126 checks), and notebook execution all succeeded.
- [x] Improved the crowded scientific-notation axis labels in `fig_signal_estimators.png` and verified the regenerated figure.
- [ ] Confirm the L01–L10 sample mapping against the original field log and manuscript, if available.
- [x] Obtain co-author approval for the author list, ORCID, revised numerical results, interpretation, title, and the exact proposed license scopes (MIT for code and CC BY 4.0 for photographs/dataset materials), as confirmed by the repository owner.
- [x] Manually inspect all ten photographs and generated figures for unintended identifying content; no faces, documents, labels, or obvious personal identifiers were visible.
- [ ] Confirm that no unreviewed manual annotations or derived annotation exports need to be published.
- [x] Change repository visibility to public after the privacy and research-review gates were completed; public status verified through GitHub.
- [ ] Verify public access to the repository, photographs, code, and license notices in a signed-out browser.
- [ ] Connect GitHub to Zenodo and enable this clean repository.
- [ ] After Zenodo ingests the release, add CC BY 4.0 as an additional license for photographs and dataset materials alongside MIT for software. Verify that both approved licenses appear on the Zenodo record; if that cannot be represented accurately, deposit the dataset separately.
- [ ] Create a versioned GitHub release after enabling Zenodo integration.
- [ ] Verify that Zenodo archived the exact release and minted the DOI.
- [ ] Add only verified DOI(s) and release version(s) to the manuscript and citation metadata.
- [ ] Re-run final public-release checks and archive the release metadata.

## Separation from the original repository

The original repository, https://github.com/maulidahalya/leaf-damage-signal-processing, remains separate. Its old commits, branches, tags, and pull requests were not copied into this clean repository. Any request to remove cached historical material from the original repository would be a separate matter and is not a prerequisite for this clean repository.

## Important

The clean repository is public. Do not add a guessed DOI or claim Zenodo archiving before the exact release has been processed and its record verified. A GitHub release is not itself a Zenodo DOI. Public visibility exposes the current repository history and Actions logs, not only the latest files.

The commits created in the clean repository use GitHub's noreply address. Recheck the branch history after future updates; this does not replace the remaining human review required before public release.