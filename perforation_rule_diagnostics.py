#!/usr/bin/env python3
"""Diagnostic audit of alternative perforation-classification interpretations.

The manuscript says perforations include GrabCut holes and colour-qualified pixels,
and that large dark components are rejected as shadows. It does not fully specify
whether that shadow rejection also applies to the GrabCut-hole set. This script
compares explicit interpretations without changing production defaults.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

import leaf_damage_pipeline as pipeline

ROOT = Path(__file__).resolve().parent
DATASET = ROOT / "dataset"
REFERENCE = ROOT / "paper_reference_table1.csv"

VARIANTS = (
    "current_code",
    "shadow_filter_grabcut_holes_only",
    "shadow_filter_all_candidate_and_hole_pixels",
    "colour_gate_grabcut_holes",
    "colour_gate_holes_and_shadow_filter_all",
    "remove_small_grabcut_holes",
    "tone_candidates_only",
    "grabcut_holes_only",
)
METRICS = (
    "perforation_pct", "necrotic_pct", "total_damage_pct", "lesion_count",
)


def shadow_mask(lightness, low_chroma, domain, median_healthy_l):
    dark = (lightness < 0.4 * median_healthy_l) & low_chroma & domain
    count, labels, stats_cc, _ = cv2.connectedComponentsWithStats(dark.astype(np.uint8), 8)
    rejected = np.zeros(domain.shape, dtype=bool)
    rejected_components = 0
    for label in range(1, count):
        if stats_cc[label, cv2.CC_STAT_AREA] > 0.01 * int(domain.sum()):
            rejected |= labels == label
            rejected_components += 1
    return rejected, rejected_components


def object_counts(perforation, necrotic, connectivity):
    lesion_union = perforation | necrotic
    count, labels, stats_cc, _ = cv2.connectedComponentsWithStats(
        lesion_union.astype(np.uint8), connectivity=connectivity
    )
    lesion_count = perforated_count = necrotic_count = 0
    for label in range(1, count):
        area = int(stats_cc[label, cv2.CC_STAT_AREA])
        if area < 6:
            continue
        component = labels == label
        p_fraction = float(np.count_nonzero(component & perforation) / area)
        lesion_count += 1
        if p_fraction > 0.30:
            perforated_count += 1
        else:
            necrotic_count += 1
    return lesion_count, perforated_count, necrotic_count


def run_diagnostics(output_dir: Path, k: float = 4.0):
    image_items = pipeline.read_manifest(DATASET)
    if len(image_items) != 10:
        raise RuntimeError(f"Expected 10 L01-L10 images, found {len(image_items)}.")
    reference = pd.read_csv(REFERENCE)
    reference = reference[reference["leaf"].astype(str).str.match(r"^L\d{2}$")].copy()

    cv2.setRNGSeed(pipeline.RANDOM_SEED)
    rows = []
    for leaf_id, image_path in image_items:
        image = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
        if image is None:
            raise FileNotFoundError(f"Could not read image: {image_path}")
        masks = pipeline.segment_leaf(image)
        tissue = np.asarray(masks["tissue"], dtype=bool)
        outline = np.asarray(masks["outline"], dtype=bool)
        reconstructed = np.asarray(masks["reconstructed"], dtype=bool)
        base = pipeline.build_damage_masks(image, masks, k=k)
        candidates = np.asarray(base["candidates"], dtype=bool)
        lightness, _, _, chroma = pipeline.lab_components(image)

        healthy = tissue & ~candidates
        if healthy.sum() < 20:
            healthy = tissue
        median_healthy_l = float(np.median(lightness[healthy]))
        median_healthy_c = float(np.median(chroma[healthy]))
        low_chroma = chroma < median_healthy_c
        extreme_lightness = (
            (lightness < 0.4 * median_healthy_l)
            | (lightness > 1.3 * median_healthy_l)
        )
        holes = outline & ~tissue
        tone = candidates & low_chroma & extreme_lightness

        # Compare the manuscript's "large dark component" rule on T and F.
        shadow_t, shadow_count_t = shadow_mask(lightness, low_chroma, tissue, median_healthy_l)
        shadow_f, shadow_count_f = shadow_mask(lightness, low_chroma, outline, median_healthy_l)
        denominator = max(int(reconstructed.sum()), 1)

        for variant in VARIANTS:
            if variant == "current_code":
                perforation = np.asarray(base["perforation"], dtype=bool)
                necrotic = np.asarray(base["necrotic"], dtype=bool)
                shadow = shadow_t
                rejected_components = shadow_count_t
            elif variant == "shadow_filter_grabcut_holes_only":
                perforation = ((holes & ~shadow_f) | tone) & outline
                necrotic = candidates & ~perforation
                shadow = shadow_f
                rejected_components = shadow_count_f
            elif variant == "shadow_filter_all_candidate_and_hole_pixels":
                clean_candidates = candidates & ~shadow_f
                clean_holes = holes & ~shadow_f
                clean_tone = clean_candidates & low_chroma & extreme_lightness
                perforation = (clean_holes | clean_tone) & outline
                necrotic = clean_candidates & ~perforation
                shadow = shadow_f
                rejected_components = shadow_count_f
            elif variant == "colour_gate_grabcut_holes":
                perforation = ((holes & low_chroma & extreme_lightness) | tone) & outline
                necrotic = candidates & ~perforation
                shadow = np.zeros(outline.shape, dtype=bool)
                rejected_components = 0
            elif variant == "colour_gate_holes_and_shadow_filter_all":
                clean_candidates = candidates & ~shadow_f
                clean_holes = holes & low_chroma & extreme_lightness & ~shadow_f
                clean_tone = clean_candidates & low_chroma & extreme_lightness
                perforation = (clean_holes | clean_tone) & outline
                necrotic = clean_candidates & ~perforation
                shadow = shadow_f
                rejected_components = shadow_count_f
            elif variant == "remove_small_grabcut_holes":
                filtered_holes = pipeline.remove_small_components(holes, min_pixels=6)
                perforation = (filtered_holes | tone) & outline
                necrotic = candidates & ~perforation
                shadow = np.zeros(outline.shape, dtype=bool)
                rejected_components = 0
            elif variant == "tone_candidates_only":
                perforation = tone & ~shadow_f & outline
                necrotic = candidates & ~perforation
                shadow = shadow_f
                rejected_components = shadow_count_f
            elif variant == "grabcut_holes_only":
                perforation = holes & outline
                necrotic = candidates & ~perforation
                shadow = np.zeros(outline.shape, dtype=bool)
                rejected_components = 0
            else:
                raise ValueError(variant)

            perforation &= outline
            necrotic &= outline
            for connectivity in (4, 8):
                lesion_count, perforated_count, necrotic_count = object_counts(
                    perforation, necrotic, connectivity
                )
                rows.append({
                    "leaf": leaf_id,
                    "variant": variant,
                    "connectivity": connectivity,
                    "grabcut_hole_pixels": int(holes.sum()),
                    "tone_candidate_pixels": int(tone.sum()),
                    "rejected_shadow_pixels": int(shadow.sum()),
                    "rejected_shadow_components": int(rejected_components),
                    "perforation_area_px": int(perforation.sum()),
                    "necrotic_area_px": int(necrotic.sum()),
                    "perforation_pct": float(perforation.sum() / denominator * 100.0),
                    "necrotic_pct": float(necrotic.sum() / denominator * 100.0),
                    "margin_deficit_pct": float(base["margin_pct"]),
                    "total_damage_pct": float(
                        (perforation.sum() + necrotic.sum() + base["margin_deficit"].sum())
                        / denominator * 100.0
                    ),
                    "lesion_count": lesion_count,
                    "perforated_lesion_count": perforated_count,
                    "necrotic_lesion_count": necrotic_count,
                })

    per_leaf = pd.DataFrame(rows)
    joined = per_leaf.merge(reference, on="leaf", how="left", suffixes=("_computed", "_paper"))
    summary_rows = []
    for (variant, connectivity), group in joined.groupby(["variant", "connectivity"], sort=False):
        summary = {
            "variant": variant,
            "connectivity": int(connectivity),
            "n_leaves": int(group["leaf"].nunique()),
            "total_perforated_lesion_count": int(group["perforated_lesion_count"].sum()),
            "total_necrotic_lesion_count": int(group["necrotic_lesion_count"].sum()),
            "paper_perforated_lesion_count": 83,
            "paper_necrotic_lesion_count": 750,
        }
        for metric in METRICS:
            computed = group[f"{metric}_computed"].to_numpy(float)
            target = group[f"{metric}_paper"].to_numpy(float)
            difference = computed - target
            summary[f"mean_{metric}_computed"] = float(np.mean(computed))
            summary[f"mean_{metric}_paper"] = float(np.mean(target))
            summary[f"mae_{metric}"] = float(np.mean(np.abs(difference)))
            summary[f"rmse_{metric}"] = float(np.sqrt(np.mean(difference**2)))
        summary_rows.append(summary)
    summary_df = pd.DataFrame(summary_rows)

    output_dir.mkdir(parents=True, exist_ok=True)
    per_leaf.to_csv(output_dir / "perforation_variants_per_leaf.csv", index=False, float_format="%.6f")
    summary_df.to_csv(output_dir / "perforation_variants_summary.csv", index=False, float_format="%.6f")
    report = [
        "# Perforation classification sensitivity diagnostic", "",
        "This diagnostic compares explicit interpretations of the manuscript's perforation",
        "and shadow-rejection wording, plus 4- versus 8-connected object counting. It does not",
        "select a preferred rule or alter production.",
        "The main unresolved point is whether large dark components should also be removed from",
        "the GrabCut-hole set F minus T, rather than only from colour-qualified lesion candidates.",
        "Colour-gating all GrabCut holes is also shown as a separate interpretation, not as an",
        "author-confirmed rule.", "",
        "No computed value is overwritten. Review per-leaf rows and masks before any change.", "",
        f"- Images processed: {per_leaf['leaf'].nunique()}",
        f"- Perforation-rule variants: {len(VARIANTS)}",
        "- Object connectivity: 4 and 8",
        f"- Combined variants evaluated: {len(VARIANTS) * 2}",
        f"- Threshold k: {k}", "",
        "## Summary by variant", "", "~~~text",
        summary_df.to_string(index=False), "~~~", "",
    ]
    (output_dir / "perforation_variants_report.md").write_text("\n".join(report), encoding="utf-8")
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
    print(summary.to_string(index=False))
    print(f"Outputs: {args.output_dir.resolve()}")


if __name__ == "__main__":
    main()
