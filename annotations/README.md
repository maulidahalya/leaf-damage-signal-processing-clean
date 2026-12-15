# Annotation data

- manual/ stores human polygon annotations as one JSON file per source image.
- derived/ stores rasterized masks, per-image summary CSV, per-object CSV and an export manifest.
- Annotation files include source image SHA-256 hashes and dimensions.
- Do not edit computed measurements to force agreement with the manuscript.
- See ../ANNOTATION_GUIDE.md for label definitions and the annotation protocol.

The manual/ and derived/ directories are intentionally kept separate from results/, which contains algorithm-derived pipeline outputs.
