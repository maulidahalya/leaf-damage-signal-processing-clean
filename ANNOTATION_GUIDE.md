# Manual annotation protocol for L01-L10

## Purpose

This protocol creates a human-reviewed reference annotation set for the ten supplied leaf photographs. It is intended to audit and improve the image-processing pipeline. It does not guarantee that the paper's reported numbers will be reproduced.

## Start the tool

From the repository root:

~~~bash
pip install -r requirements-lock.txt
python annotation_app.py
~~~

The browser opens at http://127.0.0.1:8765. Keep the terminal open while annotating. The server binds to the local computer only by default. Stop it with Ctrl+C.

The tool uses the image order and filenames in manifest.csv. It stores one JSON annotation file per image under annotations/manual/. It records the SHA-256 hash and image dimensions so labels cannot silently be reused against a changed image.

## Label definitions

1. **perforation** — a true opening through the leaf lamina where the background is visible. Do not label a dark shadow or a brown patch as a perforation unless the image shows a genuine hole.
2. **necrotic** — dead, brown, discoloured or necrotic tissue that remains attached to the leaf.
3. **margin_deficit** — leaf material missing from the outer margin. Trace the estimated missing area between the visible edge and the reconstructed cyan outline. This class is more interpretive than the two tissue classes and should receive a second review.

## Polygon rules

- Draw one polygon per distinct perforation or necrotic lesion object. Do not combine multiple separate objects into one polygon.
- Draw around the visible boundary of the lesion, not a large surrounding region of healthy tissue.
- For margin deficit, create a separate polygon for each distinct missing-margin patch.
- Avoid overlaps between classes. If two classes meet, draw their shared boundary carefully.
- Use the zoom controls for small lesions and irregular edges.
- The green line is the algorithm's segmented tissue outline. The cyan line is its reconstructed outline. The coloured fills are the algorithm's current classification and are guides only; the annotator should decide the final polygon from the source photograph.
- If no lesion of a class is visible, do not draw a polygon for that class.
- Save each image as a draft while working, then select **Tandai Selesai** only after reviewing the entire photograph.

## Quality checks

The export writes:
- annotations/derived/annotation_summary.csv — per-image area, percentage, overlap and object-count summary.
- annotations/derived/annotation_objects.csv — per-lesion polygon area, equivalent diameter, circularity and solidity.
- annotations/derived/Lxx_perforation.png, Lxx_necrotic.png and Lxx_margin_deficit.png — rasterized class masks.
- annotations/derived/annotation_manifest.json — source image hashes and annotation status.

The reported percentage denominator is the area of the algorithm-reconstructed leaf mask (F-hat), consistent with the current pipeline's denominator. Polygon areas are human-annotated. Pixels outside F-hat and overlaps are reported rather than silently clipped or hidden. Therefore, this is a human-reviewed numerator with an algorithm-derived denominator, not a fully independent manual leaf-area measurement.

## Re-run exports

After stopping the web app, run:

~~~bash
python annotation_app.py --export-only
~~~

You can also use the **Ekspor CSV dan mask PNG** button in the browser.

## Important reproducibility rule

Do not edit the exported measurements to force agreement with paper_reference_table1.csv or paper_reference_table2.csv. The manuscript reference files are comparison targets only. Keep the original image, image hash, polygon annotations, generated masks and computed outputs together so that every result can be traced back to its source.
