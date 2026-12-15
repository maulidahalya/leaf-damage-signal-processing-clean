#!/usr/bin/env python3
"""Diagnostic sensitivity analysis for the manuscript's outline-reconstruction ambiguity.

This script evaluates a small, predeclared set of morphological interpretations.
It does not select a preferred variant, alter the production pipeline, or overwrite
paper reference values. All image-derived results remain in their own output files.
"""
from __future__ import annotations

import argparse
from itertools import product
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
from scipy import ndimage

import leaf_damage_pipeline as pipeline

ROOT = Path(__file__).resolve().parent
DATASET = ROOT / "dataset"
REFERENCE = ROOT / "paper_reference_table1.csv"
OPENING_FACTORS = (0.008, 0.020)
CLOSING_FACTORS = (0.024, 0.060)
FILL_HOLES_OPTIONS = (False, True)
PRESERVE_OUTLINE_OPTIONS = (False, True)
METRICS = (
    "perforation_pct", "necrotic_pct", "margin_deficit_pct",
    "total_damage_pct", "lesion_count",
)


def build_reconstruction(outline, ell, opening_factor, closing_factor, fill_holes, preserve_outline):
    reconstructed = cv2.morphologyEx(
        outline.astype(np.uint8), cv2.MORPH_OPEN,
        pipeline.ellipse_kernel(opening_factor * ell),
    )
    reconstructed = cv2.morphologyEx(
        reconstructed, cv2.MORPH_CLOSE,
        pipeline.ellipse_kernel(closing_factor * ell),
    ).astype(bool)
    if fill_holes:
        reconstructed = ndimage.binary_fill_holes(reconstructed)
    if preserve_outline:
        reconstructed |= outline
    return reconstructed


def run_diagnostics(output_dir: Path, k: float = 4.0):
    image_items = pipeline.read_manifest(DATASET)
    if len(image_items) != 10:
        raise RuntimeError(f"Expected 10 L01-L10 images, found {len(image_items)}.")
    reference = pd.read_csv(REFERENCE)
    reference = reference[reference["leaf"].astype(str).str.match(r"^L\d{2}$")].copy()
    if set(reference["leaf"]) != {f"L{i:02d}" for i in range(1, 11)}:
        raise RuntimeError("Reference Table I must contain exactly L01-L10.")

    cv2.setRNGSeed(pipeline.RANDOM_SEED)
    variants = list(product(
        OPENING_FACTORS, CLOSING_FACTORS, FILL_HOLES_OPTIONS, PRESERVE_OUTLINE_OPTIONS
    ))
    rows = []
    for leaf_id, image_path in image_items:
        image = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
        if image is None:
            raise FileNotFoundError(f"Could not read image: {image_path}")
        base_masks = pipeline.segment_leaf(image)
        outline = np.asarray(base_masks["outline"], dtype=bool)
        ell = float(base_masks["ell"])
        for opening_factor, closing_factor, fill_holes, preserve_outline in variants:
            reconstructed = build_reconstruction(
                outline, ell, opening_factor, closing_factor, fill_holes, preserve_outline
            )
            masks = dict(base_masks)
            masks["reconstructed"] = reconstructed
            damage = pipeline.build_damage_masks(image, masks, k=k)
            rows.append({
                "leaf": leaf_id,
                "opening_factor": opening_factor,
                "closing_factor": closing_factor,
                "fill_internal_holes": fill_holes,
                "preserve_observed_outline": preserve_outline,
                "reconstructed_area_px": int(reconstructed.sum()),
                "perforation_pct": float(damage["perforation_pct"]),
                "necrotic_pct": float(damage["necrotic_pct"]),
                "margin_deficit_pct": float(damage["margin_pct"]),
                "total_damage_pct": float(damage["total_pct"]),
                "lesion_count": int(damage["lesion_count"]),
                "perforated_lesion_count": int(damage["perforated_count"]),
                "necrotic_lesion_count": int(damage["necrotic_count"]),
            })

    per_leaf = pd.DataFrame(rows)
    joined = per_leaf.merge(reference, on="leaf", how="left", suffixes=("_computed", "_paper"))
    group_cols = [
        "opening_factor", "closing_factor",
        "fill_internal_holes", "preserve_observed_outline",
    ]
    summary_rows = []
    for key, group in joined.groupby(group_cols, sort=True):
        summary = dict(zip(group_cols, key))
        summary["n_leaves"] = int(group["leaf"].nunique())
        for metric in METRICS:
            computed = group[f"{metric}_computed"].to_numpy(dtype=float)
            target = group[f"{metric}_paper"].to_numpy(dtype=float)
            difference = computed - target
            summary[f"mean_{metric}_computed"] = float(np.mean(computed))
            summary[f"mean_{metric}_paper"] = float(np.mean(target))
            summary[f"mae_{metric}"] = float(np.mean(np.abs(difference)))
            summary[f"rmse_{metric}"] = float(np.sqrt(np.mean(difference**2)))
        summary_rows.append(summary)

    summary_df = pd.DataFrame(summary_rows)
    output_dir.mkdir(parents=True, exist_ok=True)
    per_leaf.to_csv(output_dir / "morphology_variants_per_leaf.csv", index=False, float_format="%.6f")
    summary_df.to_csv(output_dir / "morphology_variants_summary.csv", index=False, float_format="%.6f")
    report_lines = [
        "# Morphological reconstruction sensitivity diagnostic", "",
        "This is a sensitivity analysis, not a parameter-selection procedure.",
        "The manuscript's stated factors (0.02ℓ opening and 0.06ℓ closing) are included.",
        "The smaller 0.008ℓ/0.024ℓ factors appeared in an earlier exploratory file in this",
        "repository; they are not confirmed by the manuscript.",
        "Hole-filling and preservation of the observed outline are varied separately because",
        "the manuscript does not specify those implementation conventions.", "",
        "No variant is automatically selected, and no computed value is overwritten.",
        "Review all per-leaf rows and segmentation masks before changing production defaults.", "",
        f"- Images processed: {per_leaf['leaf'].nunique()}",
        f"- Variants evaluated: {len(variants)}",
        f"- Threshold k: {k}",
        f"- Per-leaf rows: {len(per_leaf)}", "",
        "## Summary by variant", "", "~~~text",
        summary_df.to_string(index=False), "~~~", "",
    ]
    (output_dir / "morphology_variants_report.md").write_text("\n".join(report_lines), encoding="utf-8")
    return per_leaf, summary_df


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "results" / "reproduction_diagnostics")
    parser.add_argument("--k", type=float, default=4.0)
    args = parser.parse_args()
    per_leaf, summary = run_diagnostics(args.output_dir, k=args.k)
    print(f"Images: {per_leaf['leaf'].nunique()}")
    print(f"Variants: {len(summary)}")
    print(f"Per-leaf rows: {len(per_leaf)}")
    print(f"Outputs: {args.output_dir.resolve()}")


if __name__ == "__main__":
    main()
