# Public release checklist

## Completed

- [x] Active branch histories were rewritten and post-push verified to contain no academic-domain author/committer email metadata.

- [x] Ten original photographs L01–L10 and manifest.csv are present.
- [x] Analysis scripts, Jupyter Notebook, pinned dependencies, and reproduction documentation are present.
- [x] Current and earlier manuscript reference tables are preserved.
- [x] MIT License is present at the repository root for software code.
- [x] CC BY 4.0 license notice is present under dataset/ for the author-taken photographs and dataset-specific descriptive materials.
- [x] README, Code and Data Availability, dataset documentation, and provenance notes distinguish the two license scopes.
- [x] The original analysis input dataset/L05.webp is preserved unchanged; figures/L05_upright.webp is a separate lossless portrait display copy.
- [x] The annotation app decoded all ten original analysis images.
- [x] The pipeline and strict manuscript consistency check passed on the unchanged original dataset (126/126 checks).
- [x] Local manual annotation JSON and generated annotation exports are excluded by .gitignore.
- [x] Licensing and documentation updates are present on main; Pull Request #3 was merged.


## Still required before public release

- [ ] Complete a full review of reachable Git history, repository files, and GitHub Actions logs for credentials, personal/private data, or material not cleared for public release. The branch email check is not a complete sensitive-data audit.
- [ ] Obtain GitHub Support review of cached historical commits and old Pull Request #2/#3 references. Active branch histories are clean, but PR references and cached commit pages may still expose old metadata.
- [ ] Confirm the L01–L10 sample mapping against the original field log and manuscript, if available.
- [ ] Obtain co-author approval for the revised numerical results, interpretation, title, and licensing, where applicable.
- [ ] Confirm that no unreviewed manual annotations or derived annotation exports need to be published.
- [ ] Change repository visibility to public only after the privacy and research-review gates are complete.
- [ ] Verify public access to the repository, photographs, code, and license notices in a signed-out browser.
- [ ] Connect GitHub to Zenodo and enable this repository.
- [ ] Review Zenodo metadata carefully because the software and dataset have different licenses. If one record cannot represent both accurately, deposit the dataset separately from the software.
- [ ] Create a versioned GitHub release after enabling Zenodo integration.
- [ ] Verify that Zenodo archived the exact release and minted the DOI.
- [ ] Add only verified DOI(s) and release version(s) to the manuscript and citation metadata.
- [ ] Re-run final public-release checks and archive the release metadata.

## Important

The repository remains private. Do not add a guessed DOI or claim public availability before the repository and archive are publicly accessible. A GitHub release is not itself a Zenodo DOI. Public visibility exposes repository history and Actions logs, not only the latest files.

The branch email audit checks author/committer email fields on current branch histories. It does not remove or verify GitHub's cached historical commit objects or Pull Request references; that requires a separate GitHub Support review.
