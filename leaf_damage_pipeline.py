#!/usr/bin/env python3
"""Few-sample leaf-damage analysis using classical signal processing.

Implements the pipeline described in the supplied paper draft:
GrabCut segmentation, outline reconstruction, CIE Lab a* residual, MAD-based
lesion detection, perforation/necrosis separation, Fourier contour descriptors,
radial power-spectrum scale, transect peak density, Haar detail energy,
perforation-rim profile, and small-sample statistics.

Important: numerical results are computed from the supplied images. The paper's
reported Table I is stored separately as paper_reference_table1.csv; it is NOT
used to overwrite or fabricate the computed measurements.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Dict, List, Tuple

import cv2
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import ndimage, stats
from scipy.ndimage import median_filter, gaussian_filter
from scipy.signal import find_peaks

RANDOM_SEED = 2026
N_CONTOUR = 256
N_TRANSECTS = 40
K_DEFAULT = 4.0
MORPH_OPEN_FACTOR = 0.02
MORPH_CLOSE_FACTOR = 0.06


def odd_int(value: float, minimum: int = 3) -> int:
    value = max(minimum, int(round(value)))
    return value if value % 2 else value + 1


def ellipse_kernel(radius: float) -> np.ndarray:
    r = max(1, int(round(radius)))
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def major_axis_length(mask: np.ndarray) -> float:
    yy, xx = np.nonzero(mask)
    if len(xx) < 2:
        return float(max(mask.shape))
    points = np.column_stack((xx, yy)).astype(np.float64)
    points -= points.mean(axis=0)
    covariance = np.cov(points.T)
    eigenvalues, eigenvectors = np.linalg.eigh(covariance)
    axis = eigenvectors[:, int(np.argmax(eigenvalues))]
    projection = points @ axis
    return float(projection.max() - projection.min())


def largest_component(mask: np.ndarray, centre_xy: Tuple[int, int] | None = None) -> np.ndarray:
    count, labels, stats_cc, centroids = cv2.connectedComponentsWithStats(mask.astype(np.uint8), 8)
    if count <= 1:
        return mask.astype(bool)
    if centre_xy is not None:
        cx, cy = centre_xy
        label = int(labels[cy, cx])
        if label > 0:
            return labels == label
        distances = np.sum((centroids[1:] - np.array([cx, cy])) ** 2, axis=1)
        label = 1 + int(np.argmin(distances))
    else:
        label = 1 + int(np.argmax(stats_cc[1:, cv2.CC_STAT_AREA]))
    return labels == label


def remove_small_components(mask: np.ndarray, min_pixels: int = 6) -> np.ndarray:
    count, labels, stats_cc, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), 8)
    out = np.zeros(mask.shape, dtype=bool)
    for label in range(1, count):
        if stats_cc[label, cv2.CC_STAT_AREA] >= min_pixels:
            out[labels == label] = True
    return out


def segment_leaf(image_bgr: np.ndarray) -> Dict[str, np.ndarray | float]:
    """Centre-prior GrabCut segmentation and morphological outline repair."""
    height, width = image_bgr.shape[:2]
    grabcut_labels = np.zeros((height, width), np.uint8)
    rect = (
        int(0.06 * width), int(0.06 * height),
        max(1, int(0.88 * width)), max(1, int(0.88 * height)),
    )
    bg_model = np.zeros((1, 65), np.float64)
    fg_model = np.zeros((1, 65), np.float64)
    cv2.grabCut(image_bgr, grabcut_labels, rect, bg_model, fg_model, 5, cv2.GC_INIT_WITH_RECT)
    tissue = np.isin(grabcut_labels, [cv2.GC_FGD, cv2.GC_PR_FGD])
    tissue = largest_component(tissue, (width // 2, height // 2))
    tissue = cv2.morphologyEx(tissue.astype(np.uint8), cv2.MORPH_OPEN, ellipse_kernel(2)).astype(bool)
    if tissue.sum() < 100:
        raise RuntimeError("GrabCut did not isolate a sufficiently large leaf. Check the input image.")

    # F: tissue outline with internal holes filled.
    outline = ndimage.binary_fill_holes(tissue)
    ell = major_axis_length(outline)

    # F-hat: reconstructed intact outline. Preserve observed tissue pixels so
    # that the deficit is a non-negative set difference F-hat minus F.
    reconstructed = cv2.morphologyEx(
        outline.astype(np.uint8), cv2.MORPH_OPEN, ellipse_kernel(MORPH_OPEN_FACTOR * ell)
    )
    reconstructed = cv2.morphologyEx(
        reconstructed, cv2.MORPH_CLOSE, ellipse_kernel(MORPH_CLOSE_FACTOR * ell)
    ).astype(bool)
    reconstructed = ndimage.binary_fill_holes(reconstructed) | outline

    return {
        "tissue": tissue,
        "outline": outline,
        "reconstructed": reconstructed,
        "ell": ell,
    }


def lab_components(image_bgr: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    lab = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    lightness = lab[:, :, 0]
    a_star = lab[:, :, 1] - 128.0
    b_star = lab[:, :, 2] - 128.0
    chroma = np.sqrt(a_star**2 + b_star**2)
    return lightness, a_star, b_star, chroma


def build_damage_masks(
    image_bgr: np.ndarray,
    masks: Dict[str, np.ndarray | float],
    k: float = K_DEFAULT,
) -> Dict[str, object]:
    tissue = np.asarray(masks["tissue"], dtype=bool)
    outline = np.asarray(masks["outline"], dtype=bool)
    reconstructed = np.asarray(masks["reconstructed"], dtype=bool)
    lightness, a_star, _, chroma = lab_components(image_bgr)

    # Replace non-leaf pixels with the median leaf a* before median filtering.
    # OpenCV's uint8 medianBlur is substantially faster than a large-kernel
    # floating-point rank filter; subtracting the 128 Lab offset cancels out.
    lab8 = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2LAB)
    a_raw = lab8[:, :, 1]
    median_leaf_a = int(np.median(a_raw[tissue]))
    filled_a = a_raw.copy()
    filled_a[~tissue] = median_leaf_a
    filter_width = odd_int(0.15 * math.sqrt(float(outline.sum())))
    background_raw = cv2.medianBlur(filled_a, filter_width)
    residual = a_raw.astype(np.float32) - background_raw.astype(np.float32)
    residual[~tissue] = 0.0

    leaf_values = residual[tissue]
    residual_median = float(np.median(leaf_values))
    sigma = float(1.4826 * np.median(np.abs(leaf_values - residual_median)))
    # A zero MAD can occur after 8-bit quantisation; use the smallest non-zero
    # residual scale rather than divide by zero.
    if sigma <= 0:
        nonzero = np.abs(leaf_values - residual_median)
        sigma = float(np.min(nonzero[nonzero > 0])) if np.any(nonzero > 0) else 1.0

    candidates = remove_small_components((residual > k * sigma) & tissue, min_pixels=6)

    # Estimate healthy-lamina lightness/chroma from non-outlier pixels.
    healthy = tissue & ~candidates
    if healthy.sum() < 20:
        healthy = tissue
    median_healthy_L = float(np.median(lightness[healthy]))
    median_healthy_C = float(np.median(chroma[healthy]))

    # Candidate perforation pixels: GrabCut holes plus unusually dark/bright,
    # low-chroma pixels within the residual candidate set.
    grabcut_holes = outline & ~tissue
    low_chroma = chroma < median_healthy_C
    extreme_lightness = (lightness < 0.4 * median_healthy_L) | (lightness > 1.3 * median_healthy_L)
    tone_candidates = candidates & low_chroma & extreme_lightness

    # Reject a single dark component larger than 1% of the lamina as shadow.
    dark_components = remove_small_components((lightness < 0.4 * median_healthy_L) & low_chroma & tissue, 1)
    count, labels, stats_cc, _ = cv2.connectedComponentsWithStats(dark_components.astype(np.uint8), 8)
    rejected_shadow = np.zeros(outline.shape, dtype=bool)
    for label in range(1, count):
        if stats_cc[label, cv2.CC_STAT_AREA] > 0.01 * tissue.sum():
            rejected_shadow |= labels == label
    tone_candidates &= ~rejected_shadow

    perforation = (grabcut_holes | tone_candidates) & outline
    necrotic = candidates & ~perforation
    margin_deficit = reconstructed & ~outline

    # Object-level lesion table. Objects are connected components of P union N.
    lesion_union = perforation | necrotic
    count, labels, stats_cc, _ = cv2.connectedComponentsWithStats(lesion_union.astype(np.uint8), 8)
    lesion_rows = []
    perforated_object_mask = np.zeros(outline.shape, dtype=bool)
    for label in range(1, count):
        area = int(stats_cc[label, cv2.CC_STAT_AREA])
        if area < 6:
            continue
        component = labels == label
        p_fraction = float(np.count_nonzero(component & perforation) / area)
        is_perforated = p_fraction > 0.30
        if is_perforated:
            perforated_object_mask |= component
        contours, _ = cv2.findContours(component.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        perimeter = float(cv2.arcLength(contours[0], True)) if contours else 0.0
        hull = cv2.convexHull(contours[0]) if contours else None
        if hull is not None:
            hull_mask = np.zeros(component.shape, dtype=np.uint8)
            cv2.fillConvexPoly(hull_mask, hull, 1)
            hull_area = float(hull_mask.sum())
        else:
            hull_area = float(area)
        circularity = float(4.0 * math.pi * area / (perimeter**2)) if perimeter > 0 else np.nan
        equivalent_diameter = math.sqrt(4.0 * area / math.pi)
        lesion_rows.append({
            "area_px": area,
            "perforation_fraction": p_fraction,
            "type": "perforated" if is_perforated else "necrotic",
            "equivalent_diameter_pct_leaf_length": equivalent_diameter / float(masks["ell"]) * 100.0,
            "circularity": circularity,
            "solidity": float(min(1.0, area / hull_area)) if hull_area > 0 else np.nan,
        })

    denominator = max(int(reconstructed.sum()), 1)
    return {
        "residual": residual,
        "sigma": sigma,
        "filter_width": filter_width,
        "candidates": candidates,
        "perforation": perforation,
        "necrotic": necrotic,
        "margin_deficit": margin_deficit,
        "perforated_object_mask": perforated_object_mask,
        "lesions": pd.DataFrame(lesion_rows),
        "perforation_pct": float(perforation.sum() / denominator * 100.0),
        "necrotic_pct": float(necrotic.sum() / denominator * 100.0),
        "margin_pct": float(margin_deficit.sum() / denominator * 100.0),
        "total_pct": float((perforation.sum() + necrotic.sum() + margin_deficit.sum()) / denominator * 100.0),
        "lesion_count": len(lesion_rows),
        "perforated_count": int(sum(row["type"] == "perforated" for row in lesion_rows)),
        "necrotic_count": int(sum(row["type"] == "necrotic" for row in lesion_rows)),
    }


def contour_signal(mask: np.ndarray, n_points: int = N_CONTOUR) -> Tuple[np.ndarray, np.ndarray]:
    contours, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not contours:
        raise RuntimeError("No external contour was found.")
    contour = max(contours, key=cv2.contourArea).reshape(-1, 2).astype(np.float64)
    if len(contour) < 3:
        raise RuntimeError("Contour has fewer than three points.")
    closed = np.vstack([contour, contour[0]])
    segment_lengths = np.sqrt(np.sum(np.diff(closed, axis=0) ** 2, axis=1))
    cumulative = np.concatenate([[0.0], np.cumsum(segment_lengths)])
    perimeter = cumulative[-1]
    sample_positions = np.linspace(0.0, perimeter, n_points, endpoint=False)
    x = np.interp(sample_positions, cumulative, closed[:, 0])
    y = np.interp(sample_positions, cumulative, closed[:, 1])
    points = np.column_stack([x, y])
    centroid = points.mean(axis=0)
    radial = np.sqrt(np.sum((points - centroid) ** 2, axis=1))
    radial /= max(float(radial.mean()), 1e-12)
    return radial, points


def fourier_roughness(mask: np.ndarray, cutoff: int = 8) -> Tuple[float, np.ndarray, np.ndarray]:
    radial, _ = contour_signal(mask)
    # Use the non-redundant positive-frequency half of the real-valued signal.
    coeff = np.fft.rfft(radial)
    power = np.abs(coeff) ** 2
    denominator = float(power[1:].sum())
    numerator = float(power[cutoff + 1 :].sum())
    rhf = numerator / denominator if denominator > 0 else 0.0
    return rhf, radial, power


def spectral_characteristic_scale(residual: np.ndarray, leaf_mask: np.ndarray, ell: float) -> Tuple[float, np.ndarray, np.ndarray]:
    ys, xs = np.nonzero(leaf_mask)
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    crop = residual[y0:y1, x0:x1].astype(np.float64).copy()
    mask_crop = leaf_mask[y0:y1, x0:x1]
    crop[~mask_crop] = 0.0
    if crop.size < 4:
        return np.nan, np.array([]), np.array([])
    wy = np.hanning(crop.shape[0]) if crop.shape[0] > 1 else np.ones(1)
    wx = np.hanning(crop.shape[1]) if crop.shape[1] > 1 else np.ones(1)
    window = np.outer(wy, wx)
    spectrum = np.abs(np.fft.fftshift(np.fft.fft2(crop * window))) ** 2
    fy = np.fft.fftshift(np.fft.fftfreq(crop.shape[0]))
    fx = np.fft.fftshift(np.fft.fftfreq(crop.shape[1]))
    FX, FY = np.meshgrid(fx, fy)
    radius = np.sqrt(FX**2 + FY**2)
    bins = np.linspace(0.0, float(radius.max()), 100)
    centres = (bins[:-1] + bins[1:]) / 2.0
    radial_power = np.zeros(len(centres), dtype=np.float64)
    for i in range(len(centres)):
        selected = (radius >= bins[i]) & (radius < bins[i + 1])
        if selected.any():
            radial_power[i] = float(spectrum[selected].mean())
    valid = centres > 0.02
    if not valid.any() or radial_power[valid].sum() <= 0:
        return np.nan, centres, radial_power
    f_bar = float(np.sum(centres[valid] * radial_power[valid]) / np.sum(radial_power[valid]))
    lambda_px = 1.0 / f_bar if f_bar > 0 else np.nan
    lambda_pct = lambda_px / ell * 100.0
    return lambda_pct, centres, radial_power


def rotate_to_vertical(array: np.ndarray, mask: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Rotate the leaf's major axis vertically without clipping the image."""
    yy, xx = np.nonzero(mask)
    points = np.column_stack([xx, yy]).astype(np.float64)
    points -= points.mean(axis=0)
    _, vectors = np.linalg.eigh(np.cov(points.T))
    major = vectors[:, -1]
    angle = math.degrees(math.atan2(major[1], major[0]))
    rotation = 90.0 - angle
    h, w = mask.shape
    centre = (w / 2.0, h / 2.0)
    matrix = cv2.getRotationMatrix2D(centre, rotation, 1.0)
    rad = math.radians(rotation)
    new_w = int(math.ceil(h * abs(math.sin(rad)) + w * abs(math.cos(rad))))
    new_h = int(math.ceil(h * abs(math.cos(rad)) + w * abs(math.sin(rad))))
    matrix[0, 2] += new_w / 2.0 - centre[0]
    matrix[1, 2] += new_h / 2.0 - centre[1]
    rotated_array = cv2.warpAffine(array.astype(np.float32), matrix, (new_w, new_h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    rotated_mask = cv2.warpAffine(mask.astype(np.uint8), matrix, (new_w, new_h), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0).astype(bool)
    return rotated_array, rotated_mask


def transect_peak_density(residual: np.ndarray, leaf_mask: np.ndarray, sigma: float, ell: float, k: float) -> Tuple[float, int]:
    rotated_residual, rotated_mask = rotate_to_vertical(residual, leaf_mask)
    ys = np.where(rotated_mask.any(axis=1))[0]
    if len(ys) == 0:
        return np.nan, 0
    scan_y = np.linspace(ys.min(), ys.max(), N_TRANSECTS).astype(int)
    total_peaks = 0
    for y in np.unique(scan_y):
        row_mask = rotated_mask[y]
        if row_mask.sum() < 5:
            continue
        row = gaussian_filter(rotated_residual[y].astype(np.float64), sigma=1.0)
        peaks, _ = find_peaks(row, height=k * sigma, prominence=(k * sigma / 2.0), distance=3)
        peaks = peaks[row_mask[peaks]]
        total_peaks += len(peaks)
    return float(total_peaks / max(ell, 1.0)), int(total_peaks)


def haar_detail_energy(residual: np.ndarray, leaf_mask: np.ndarray, levels: int = 3) -> float:
    """Three-level 2-D Haar detail energy on the masked tissue bounding box."""
    ys, xs = np.nonzero(leaf_mask)
    if len(xs) == 0:
        return np.nan
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    data = residual[y0:y1, x0:x1].astype(np.float64).copy()
    mask_crop = leaf_mask[y0:y1, x0:x1]
    data[~mask_crop] = 0.0
    detail_energy = 0.0
    for _ in range(levels):
        h, w = data.shape
        if h % 2:
            data = np.pad(data, ((0, 1), (0, 0)), mode="constant")
        if w % 2:
            data = np.pad(data, ((0, 0), (0, 1)), mode="constant")
        a = data[0::2, 0::2]
        b = data[0::2, 1::2]
        c = data[1::2, 0::2]
        d = data[1::2, 1::2]
        lh = (a - b + c - d) / 2.0
        hl = (a + b - c - d) / 2.0
        hh = (a - b - c + d) / 2.0
        detail_energy += float(np.sum(lh**2) + np.sum(hl**2) + np.sum(hh**2))
        data = (a + b + c + d) / 2.0
    return detail_energy / max(int(leaf_mask.sum()), 1)


def perforation_rim_profile(residual: np.ndarray, leaf_mask: np.ndarray, perforated_object_mask: np.ndarray, sigma: float) -> Tuple[np.ndarray, float]:
    if not perforated_object_mask.any():
        return np.full(12, np.nan), np.nan
    edge = perforated_object_mask & ~ndimage.binary_erosion(perforated_object_mask)
    distance = ndimage.distance_transform_edt(~edge)
    normalised = residual / max(sigma, 1e-12)
    profile = []
    for d in range(1, 13):
        ring = (distance >= d - 0.5) & (distance < d + 0.5) & leaf_mask & ~perforated_object_mask
        profile.append(float(np.mean(normalised[ring])) if ring.any() else np.nan)
    profile = np.asarray(profile, dtype=float)
    near = np.nanmean(profile[0:3])
    far = np.nanmean(profile[8:12])
    return profile, float(near - far)


def leaf_features(leaf_id: str, image_path: Path, k: float = K_DEFAULT) -> Tuple[dict, dict, pd.DataFrame]:
    image = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
    if image is None:
        raise FileNotFoundError(f"Could not read image: {image_path}")
    masks = segment_leaf(image)
    damage = build_damage_masks(image, masks, k=k)
    outline = np.asarray(masks["outline"], dtype=bool)
    reconstructed = np.asarray(masks["reconstructed"], dtype=bool)
    tissue = np.asarray(masks["tissue"], dtype=bool)
    ell = float(masks["ell"])

    rhf, radial_signal, fourier_power = fourier_roughness(outline)
    rhf_reconstructed, _, _ = fourier_roughness(reconstructed)
    lambda_pct, spectral_freq, spectral_power = spectral_characteristic_scale(damage["residual"], tissue, ell)
    peak_density, peak_count = transect_peak_density(damage["residual"], tissue, damage["sigma"], ell, k)
    wavelet_energy = haar_detail_energy(damage["residual"], tissue)
    rim_profile, rim_contrast = perforation_rim_profile(
        damage["residual"], tissue, damage["perforation"], damage["sigma"]
    )

    lesions = damage["lesions"]
    median_diameter = float(lesions["equivalent_diameter_pct_leaf_length"].median()) if len(lesions) else np.nan
    median_circularity = float(lesions["circularity"].median()) if len(lesions) else np.nan
    median_solidity = float(lesions["solidity"].median()) if len(lesions) else np.nan
    # Operational whole-leaf solidity: filled outline F area / convex-hull area.
    leaf_contours, _ = cv2.findContours(outline.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if leaf_contours:
        leaf_hull = cv2.convexHull(max(leaf_contours, key=cv2.contourArea))
        leaf_hull_mask = np.zeros(outline.shape, dtype=np.uint8)
        cv2.fillConvexPoly(leaf_hull_mask, leaf_hull, 1)
        leaf_solidity = float(outline.sum() / max(int(leaf_hull_mask.sum()), 1))
    else:
        leaf_solidity = np.nan

    row = {
        "leaf": leaf_id,
        "perforation_pct": damage["perforation_pct"],
        "necrotic_pct": damage["necrotic_pct"],
        "margin_deficit_pct": damage["margin_pct"],
        "total_damage_pct": damage["total_pct"],
        "lesion_count": damage["lesion_count"],
        "perforated_lesion_count": damage["perforated_count"],
        "necrotic_lesion_count": damage["necrotic_count"],
        "RHF_x1e3": rhf * 1000.0,
        "RHF_reconstructed_x1e3": rhf_reconstructed * 1000.0,
        "spectral_scale_pct_leaf_length": lambda_pct,
        "transect_peak_count": peak_count,
        "transect_peak_density_per_px": peak_density,
        "wavelet_detail_energy_per_leaf_px": wavelet_energy,
        "median_lesion_diameter_pct_leaf_length": median_diameter,
        "median_circularity": median_circularity,
        "median_solidity": median_solidity,
        "leaf_solidity": leaf_solidity,
        "perforation_rim_contrast_sigma": rim_contrast,
        "leaf_length_px": ell,
        "MAD_sigma": damage["sigma"],
        "median_filter_width_px": damage["filter_width"],
    }
    details = {
        "image": image,
        "masks": masks,
        "damage": damage,
        "radial_signal": radial_signal,
        "fourier_power": fourier_power,
        "spectral_freq": spectral_freq,
        "spectral_power": spectral_power,
        "rim_profile": rim_profile,
    }
    lesion_df = lesions.copy()
    if len(lesion_df):
        lesion_df.insert(0, "leaf", leaf_id)
        lesion_df.insert(1, "lesion_id", np.arange(1, len(lesion_df) + 1))
    return row, details, lesion_df


def rotation_scale_invariance(mask: np.ndarray) -> dict:
    """Recompute contour RHF over 5 rotations x 3 scales without clipping."""
    h, w = mask.shape
    values = []
    rotations = [0, 72, 144, 216, 288]
    scales = [0.9, 1.0, 1.1]
    for scale in scales:
        for angle in rotations:
            centre = (w / 2.0, h / 2.0)
            matrix = cv2.getRotationMatrix2D(centre, angle, scale)
            rad = math.radians(angle)
            new_w = int(math.ceil(scale * (w * abs(math.cos(rad)) + h * abs(math.sin(rad)))))
            new_h = int(math.ceil(scale * (w * abs(math.sin(rad)) + h * abs(math.cos(rad)))))
            matrix[0, 2] += new_w / 2.0 - centre[0]
            matrix[1, 2] += new_h / 2.0 - centre[1]
            transformed = cv2.warpAffine(
                mask.astype(np.uint8), matrix, (new_w, new_h),
                flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0,
            ).astype(bool)
            if transformed.sum() < 100:
                continue
            rhf, _, _ = fourier_roughness(transformed)
            values.append(rhf)
    values = np.asarray(values, dtype=float)
    mean = float(np.mean(values)) if len(values) else np.nan
    cv_pct = float(np.std(values, ddof=1) / mean * 100.0) if len(values) > 1 and mean != 0 else np.nan
    return {"n_transforms": int(len(values)), "RHF_mean_x1e3": mean * 1000.0, "RHF_CV_pct": cv_pct,
            "RHF_min_x1e3": float(np.min(values) * 1000.0) if len(values) else np.nan,
            "RHF_max_x1e3": float(np.max(values) * 1000.0) if len(values) else np.nan}


def permutation_spearman(x: np.ndarray, y: np.ndarray, permutations: int = 10000, seed: int = RANDOM_SEED) -> float:
    valid = np.isfinite(x) & np.isfinite(y)
    x, y = x[valid], y[valid]
    if len(x) < 3:
        return np.nan
    rx = stats.rankdata(x).astype(float)
    ry = stats.rankdata(y).astype(float)
    rx -= rx.mean()
    ry -= ry.mean()
    denom = np.sqrt(np.sum(rx**2) * np.sum(ry**2))
    if denom <= 0:
        return np.nan
    observed = float(np.sum(rx * ry) / denom)
    rng = np.random.default_rng(seed)
    permuted = np.vstack([rng.permutation(ry) for _ in range(permutations)])
    rhos = (permuted @ rx) / denom
    count = int(np.count_nonzero(np.abs(rhos) >= abs(observed) - 1e-12))
    return float((count + 1) / (permutations + 1))


def bootstrap_spearman_ci(x: np.ndarray, y: np.ndarray, samples: int = 5000, seed: int = RANDOM_SEED) -> Tuple[float, float]:
    valid = np.isfinite(x) & np.isfinite(y)
    x, y = x[valid], y[valid]
    if len(x) < 3:
        return np.nan, np.nan
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, len(x), size=(samples, len(x)))
    xb = x[indices]
    yb = y[indices]
    # Rank each resampled row, then calculate row-wise Pearson correlation.
    rx = stats.rankdata(xb, axis=1).astype(float)
    ry = stats.rankdata(yb, axis=1).astype(float)
    rx -= rx.mean(axis=1, keepdims=True)
    ry -= ry.mean(axis=1, keepdims=True)
    numerator = np.sum(rx * ry, axis=1)
    denominator = np.sqrt(np.sum(rx**2, axis=1) * np.sum(ry**2, axis=1))
    rhos = np.divide(numerator, denominator, out=np.full(samples, np.nan), where=denominator > 0)
    rhos = rhos[np.isfinite(rhos)]
    if len(rhos) == 0:
        return np.nan, np.nan
    return tuple(np.percentile(rhos, [2.5, 97.5]).tolist())

def loo_spearman_range(x: np.ndarray, y: np.ndarray) -> Tuple[float, float]:
    valid = np.isfinite(x) & np.isfinite(y)
    x, y = x[valid], y[valid]
    if len(x) < 4:
        return np.nan, np.nan
    values = []
    for i in range(len(x)):
        keep = np.arange(len(x)) != i
        rho = stats.spearmanr(x[keep], y[keep]).statistic
        if np.isfinite(rho):
            values.append(float(rho))
    return (min(values), max(values)) if values else (np.nan, np.nan)


def correlation_row(label: str, x: np.ndarray, y: np.ndarray, reference: str) -> dict:
    valid = np.isfinite(x) & np.isfinite(y)
    xv, yv = x[valid], y[valid]
    rho = float(stats.spearmanr(xv, yv).statistic) if len(xv) >= 3 else np.nan
    p = permutation_spearman(xv, yv)
    lo, hi = bootstrap_spearman_ci(xv, yv)
    loo_lo, loo_hi = loo_spearman_range(xv, yv)
    return {
        "signal_descriptor": label,
        "reference_measure": reference,
        "spearman_rho": rho,
        "permutation_p_10000": p,
        "bootstrap_95CI_low": lo,
        "bootstrap_95CI_high": hi,
        "LOO_min": loo_lo,
        "LOO_max": loo_hi,
        "n_leaves": int(len(xv)),
    }


def make_figures(results: pd.DataFrame, details_by_leaf: Dict[str, dict], lesions: pd.DataFrame, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    # Damage composition (paper Fig. 3 style).
    fig, ax = plt.subplots(figsize=(9, 5))
    x = np.arange(len(results))
    p = results["perforation_pct"].to_numpy()
    n = results["necrotic_pct"].to_numpy()
    m = results["margin_deficit_pct"].to_numpy()
    ax.bar(x, p, label="Perforation")
    ax.bar(x, n, bottom=p, label="Necrotic lesion")
    ax.bar(x, m, bottom=p + n, label="Margin deficit")
    ax.set_xticks(x, results["leaf"])
    ax.set_ylabel("Damaged area (% reconstructed leaf area)")
    ax.set_xlabel("Leaf")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(out_dir / "fig_damage_composition.png", dpi=200)
    plt.close(fig)

    # Signal estimators against object-based references.
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    lesion_density = results["lesion_count"].to_numpy() / np.maximum(results["leaf_length_px"].to_numpy() ** 2, 1)
    axes[0].scatter(lesion_density, results["transect_peak_density_per_px"])
    for _, row in results.iterrows():
        xx = row["lesion_count"] / max(row["leaf_length_px"] ** 2, 1)
        axes[0].annotate(row["leaf"], (xx, row["transect_peak_density_per_px"]), fontsize=8)
    axes[0].set_xlabel("Object lesion density (count / leaf length²)")
    axes[0].set_ylabel("Transect peaks / leaf length")
    axes[0].ticklabel_format(axis="x", style="sci", scilimits=(0, 0), useMathText=True)
    axes[1].scatter(results["median_lesion_diameter_pct_leaf_length"], results["spectral_scale_pct_leaf_length"])
    for _, row in results.iterrows():
        axes[1].annotate(row["leaf"], (row["median_lesion_diameter_pct_leaf_length"], row["spectral_scale_pct_leaf_length"]), fontsize=8)
    axes[1].set_xlabel("Median object diameter (% leaf length)")
    axes[1].set_ylabel("Spectral scale (% leaf length)")
    fig.tight_layout()
    fig.savefig(out_dir / "fig_signal_estimators.png", dpi=200)
    plt.close(fig)

    # Example contour and Fourier spectrum for L07 (or first available leaf).
    selected = "L07" if "L07" in details_by_leaf else next(iter(details_by_leaf))
    detail = details_by_leaf[selected]
    fig, axes = plt.subplots(2, 1, figsize=(8, 6))
    axes[0].plot(np.linspace(0, 1, len(detail["radial_signal"]), endpoint=False), detail["radial_signal"])
    axes[0].set_xlabel("Normalised contour arc length")
    axes[0].set_ylabel("Normalised centroid distance")
    power = detail["fourier_power"]
    harmonics = np.arange(len(power))
    axes[1].semilogy(harmonics[1:], power[1:])
    axes[1].axvline(8, linestyle="--", label="Cut-off k = 8")
    axes[1].set_xlabel("Fourier harmonic")
    axes[1].set_ylabel("Power")
    axes[1].legend(frameon=False)
    fig.tight_layout()
    fig.savefig(out_dir / "fig_contour_fourier.png", dpi=200)
    plt.close(fig)

    # Mean radial spectrum and perforation rim profile.
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    spectra = []
    for d in details_by_leaf.values():
        if len(d["spectral_freq"]):
            spectra.append((d["spectral_freq"], d["spectral_power"]))
    if spectra:
        for freq, power in spectra:
            axes[0].loglog(np.maximum(freq, 1e-4), np.maximum(power, 1e-12), alpha=0.25)
    axes[0].set_xlabel("Spatial frequency (cycles/pixel)")
    axes[0].set_ylabel("Radial mean power")
    axes[1].plot(np.arange(1, 13), np.nanmean(np.vstack([d["rim_profile"] for d in details_by_leaf.values()]), axis=0), marker="o")
    axes[1].set_xlabel("Distance from perforation edge (px)")
    axes[1].set_ylabel("Mean residual / MAD sigma")
    fig.tight_layout()
    fig.savefig(out_dir / "fig_spectrum_rim.png", dpi=200)
    plt.close(fig)

    # Lesion size distributions.
    if len(lesions):
        fig, ax = plt.subplots(figsize=(8, 4))
        for lesion_type, subset in lesions.groupby("type"):
            ax.hist(subset["equivalent_diameter_pct_leaf_length"], bins=18, alpha=0.55, label=f"{lesion_type} (n={len(subset)})", density=True)
        ax.set_xlabel("Equivalent diameter (% leaf length)")
        ax.set_ylabel("Density")
        ax.legend(frameon=False)
        fig.tight_layout()
        fig.savefig(out_dir / "fig_lesion_size_distribution.png", dpi=200)
        plt.close(fig)

    # Per-leaf visual quality-control panels. These are generated from the
    # same in-memory objects used for the numeric outputs; no photo is altered.
    per_leaf_dir = out_dir / "per_leaf"
    per_leaf_dir.mkdir(parents=True, exist_ok=True)

    def make_leaf_panel(leaf_id: str, detail: dict, save_path: Path, compact: bool = False) -> None:
        image_rgb = cv2.cvtColor(detail["image"], cv2.COLOR_BGR2RGB)
        masks = detail["masks"]
        damage = detail["damage"]
        overlay = image_rgb.copy()
        overlay[np.asarray(damage["perforation"], dtype=bool)] = [30, 100, 255]
        overlay[np.asarray(damage["necrotic"], dtype=bool)] = [255, 100, 20]
        overlay[np.asarray(damage["margin_deficit"], dtype=bool)] = [20, 220, 120]

        fig, axes = plt.subplots(1, 4, figsize=(12, 4) if compact else (14, 4))
        panels = [
            (image_rgb, "Original RGB"),
            (masks["tissue"], "GrabCut tissue mask"),
            (damage["residual"], "CIE a* residual"),
            (overlay, "Detected damage overlay"),
        ]
        for ax, (data, title) in zip(axes, panels):
            if title == "CIE a* residual":
                ax.imshow(data, cmap="coolwarm")
            elif title == "GrabCut tissue mask":
                ax.imshow(data, cmap="gray", vmin=0, vmax=1)
            else:
                ax.imshow(data)
            ax.set_title(title, fontsize=9)
            ax.axis("off")
        fig.suptitle(f"{leaf_id}: blue = perforation; orange = necrotic; green = reconstructed margin deficit", fontsize=9)
        fig.tight_layout()
        fig.savefig(save_path, dpi=200, bbox_inches="tight")
        plt.close(fig)

    for leaf_id, detail in details_by_leaf.items():
        make_leaf_panel(leaf_id, detail, per_leaf_dir / f"{leaf_id}_processing.png")

    # Main two-leaf processing figure used in the manuscript (L05 and L07).
    selected_ids = [leaf_id for leaf_id in ("L05", "L07") if leaf_id in details_by_leaf]
    if not selected_ids:
        selected_ids = [next(iter(details_by_leaf))]
    fig, axes = plt.subplots(len(selected_ids), 4, figsize=(14, 4.2 * len(selected_ids)), squeeze=False)
    for row_index, leaf_id in enumerate(selected_ids):
        detail = details_by_leaf[leaf_id]
        image_rgb = cv2.cvtColor(detail["image"], cv2.COLOR_BGR2RGB)
        masks = detail["masks"]
        damage = detail["damage"]
        overlay = image_rgb.copy()
        overlay[np.asarray(damage["perforation"], dtype=bool)] = [30, 100, 255]
        overlay[np.asarray(damage["necrotic"], dtype=bool)] = [255, 100, 20]
        overlay[np.asarray(damage["margin_deficit"], dtype=bool)] = [20, 220, 120]
        panels = [
            (image_rgb, "Original RGB"),
            (masks["tissue"], "GrabCut tissue mask"),
            (damage["residual"], "CIE a* residual"),
            (overlay, "Detected damage"),
        ]
        for col_index, (data, title) in enumerate(panels):
            ax = axes[row_index, col_index]
            if title == "CIE a* residual":
                ax.imshow(data, cmap="coolwarm")
            elif title == "GrabCut tissue mask":
                ax.imshow(data, cmap="gray", vmin=0, vmax=1)
            else:
                ax.imshow(data)
            ax.set_title(f"{leaf_id} — {title}", fontsize=9)
            ax.axis("off")
    fig.tight_layout()
    fig.savefig(out_dir / "fig_processing_preview.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    # Dataset overview showing the exact source photographs and their L01-L10 IDs.
    ncols = 5
    nrows = int(math.ceil(len(details_by_leaf) / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(12, 5.5), squeeze=False)
    for ax in axes.ravel():
        ax.axis("off")
    for ax, (leaf_id, detail) in zip(axes.ravel(), details_by_leaf.items()):
        ax.imshow(cv2.cvtColor(detail["image"], cv2.COLOR_BGR2RGB))
        ax.set_title(leaf_id, fontsize=10)
        ax.axis("off")
    fig.suptitle("Original input photographs (L01–L10; upload-order mapping)", fontsize=11)
    fig.tight_layout()
    fig.savefig(out_dir / "fig_dataset_overview.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def read_manifest(input_dir: Path) -> List[Tuple[str, Path]]:
    manifest = input_dir.parent / "manifest.csv"
    if manifest.exists():
        df = pd.read_csv(manifest)
        return [(str(row.leaf_id), input_dir / str(row.filename)) for row in df.itertuples()]
    paths = sorted([p for p in input_dir.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff"}])
    return [(f"L{i:02d}", path) for i, path in enumerate(paths, start=1)]


def run_pipeline(input_dir: Path, output_dir: Path, k: float = K_DEFAULT) -> pd.DataFrame:
    output_dir.mkdir(parents=True, exist_ok=True)
    image_items = read_manifest(input_dir)
    if len(image_items) != 10:
        print(f"WARNING: expected 10 images from the paper; found {len(image_items)}.")

    # OpenCV GrabCut uses its own RNG. Seed it once per complete run so that
    # segmentation masks and all downstream measurements are reproducible.
    cv2.setRNGSeed(RANDOM_SEED)

    rows = []
    details_by_leaf = {}
    lesion_tables = []
    segmentation_qc_rows = []
    rim_profile_rows = []
    for leaf_id, image_path in image_items:
        print(f"Processing {leaf_id}: {image_path.name}")
        row, detail, lesion_df = leaf_features(leaf_id, image_path, k=k)
        rows.append(row)
        details_by_leaf[leaf_id] = detail
        tissue_mask = np.asarray(detail["masks"]["tissue"], dtype=bool)
        outline_mask = np.asarray(detail["masks"]["outline"], dtype=bool)
        reconstructed_mask = np.asarray(detail["masks"]["reconstructed"], dtype=bool)
        margin_mask = np.asarray(detail["damage"]["margin_deficit"], dtype=bool)
        segmentation_qc_rows.append({
            "leaf": leaf_id,
            "leaf_length_px": float(detail["masks"]["ell"]),
            "tissue_area_px": int(tissue_mask.sum()),
            "filled_outline_F_area_px": int(outline_mask.sum()),
            "reconstructed_outline_Fhat_area_px": int(reconstructed_mask.sum()),
            "margin_deficit_Fhat_minus_F_area_px": int(margin_mask.sum()),
            "margin_deficit_pct": float(detail["damage"]["margin_pct"]),
        })
        rim_row = {"leaf": leaf_id}
        for distance, value in enumerate(detail["rim_profile"], start=1):
            rim_row[f"ring_{distance:02d}_px_sigma"] = float(value) if np.isfinite(value) else np.nan
        rim_row["rim_contrast_sigma"] = float(row["perforation_rim_contrast_sigma"]) if np.isfinite(row["perforation_rim_contrast_sigma"]) else np.nan
        rim_profile_rows.append(rim_row)
        if len(lesion_df):
            lesion_tables.append(lesion_df)
        # Save intermediate masks for auditability.
        leaf_out = output_dir / "intermediate" / leaf_id
        leaf_out.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(leaf_out / "grabcut_tissue_mask.png"), detail["masks"]["tissue"].astype(np.uint8) * 255)
        cv2.imwrite(str(leaf_out / "filled_outline_F.png"), detail["masks"]["outline"].astype(np.uint8) * 255)
        cv2.imwrite(str(leaf_out / "reconstructed_outline_Fhat.png"), detail["masks"]["reconstructed"].astype(np.uint8) * 255)
        cv2.imwrite(str(leaf_out / "perforation_mask.png"), detail["damage"]["perforation"].astype(np.uint8) * 255)
        cv2.imwrite(str(leaf_out / "necrotic_mask.png"), detail["damage"]["necrotic"].astype(np.uint8) * 255)
        cv2.imwrite(str(leaf_out / "margin_deficit_mask.png"), detail["damage"]["margin_deficit"].astype(np.uint8) * 255)

    results = pd.DataFrame(rows)
    results.to_csv(output_dir / "per_leaf_results.csv", index=False, float_format="%.6f")
    lesions = pd.concat(lesion_tables, ignore_index=True) if lesion_tables else pd.DataFrame()
    lesions.to_csv(output_dir / "per_lesion_results.csv", index=False, float_format="%.6f")
    pd.DataFrame(segmentation_qc_rows).to_csv(output_dir / "segmentation_qc.csv", index=False, float_format="%.6f")
    pd.DataFrame(rim_profile_rows).to_csv(output_dir / "perforation_rim_profiles.csv", index=False, float_format="%.6f")

    # Rotation/scale invariance check (5 rotations x 3 scales per leaf).
    invariance_rows = []
    for leaf_id, detail in details_by_leaf.items():
        invariance_rows.append({"leaf": leaf_id, **rotation_scale_invariance(detail["masks"]["outline"])})
    pd.DataFrame(invariance_rows).to_csv(output_dir / "rotation_scale_invariance.csv", index=False, float_format="%.6f")

    # Lesion-level Mann-Whitney comparisons are descriptive because lesions are
    # nested within leaves (as noted in the paper draft).
    morphology_rows = []
    if len(lesions) and "type" in lesions:
        perforated = lesions[lesions["type"] == "perforated"]
        necrotic = lesions[lesions["type"] == "necrotic"]
        for metric in ["equivalent_diameter_pct_leaf_length", "circularity"]:
            a = perforated[metric].dropna().to_numpy(float)
            b = necrotic[metric].dropna().to_numpy(float)
            if len(a) and len(b):
                test = stats.mannwhitneyu(a, b, alternative="two-sided", method="asymptotic")
                effect = 2.0 * float(test.statistic) / (len(a) * len(b)) - 1.0
                morphology_rows.append({"metric": metric, "perforated_n": len(a), "necrotic_n": len(b),
                                        "perforated_median": float(np.median(a)), "necrotic_median": float(np.median(b)),
                                        "mann_whitney_U": float(test.statistic), "p_value_descriptive": float(test.pvalue),
                                        "rank_biserial_effect": effect})
    pd.DataFrame(morphology_rows).to_csv(output_dir / "lesion_morphology_tests.csv", index=False, float_format="%.6f")

    # Side-by-side comparison with the values transcribed from the paper.
    reference_path = Path(__file__).parent / "paper_reference_table1.csv"
    if reference_path.exists():
        reference = pd.read_csv(reference_path)
        reference = reference[reference["leaf"].astype(str).str.startswith("L")]
        comparison = results.merge(reference, on="leaf", how="left", suffixes=("_computed", "_paper"))
        for metric in ["perforation_pct", "necrotic_pct", "margin_deficit_pct", "total_damage_pct", "lesion_count", "RHF_x1e3", "spectral_scale_pct_leaf_length"]:
            paper_col = metric + "_paper"
            computed_col = metric + "_computed"
            if paper_col in comparison and computed_col in comparison:
                comparison[metric + "_absolute_difference"] = (comparison[computed_col] - comparison[paper_col]).abs()
        comparison.to_csv(output_dir / "comparison_to_paper.csv", index=False, float_format="%.6f")

    # Leaf-level associations, matching the paper's small-sample evaluation design.
    object_density = results["lesion_count"].to_numpy(dtype=float) / np.maximum(results["leaf_length_px"].to_numpy(dtype=float) ** 2, 1.0)
    correlations = [
        correlation_row("Transect peak density", results["transect_peak_density_per_px"].to_numpy(float), object_density, "Object lesion density (count / leaf length²)"),
        correlation_row("Spectral characteristic scale", results["spectral_scale_pct_leaf_length"].to_numpy(float), results["median_lesion_diameter_pct_leaf_length"].to_numpy(float), "Median lesion diameter"),
        correlation_row("Contour Fourier RHF", results["RHF_x1e3"].to_numpy(float), results["margin_deficit_pct"].to_numpy(float), "Margin deficit"),
        correlation_row("Contour Fourier RHF", results["RHF_x1e3"].to_numpy(float), results["leaf_solidity"].to_numpy(float), "Leaf solidity"),
        correlation_row("Haar wavelet detail energy", results["wavelet_detail_energy_per_leaf_px"].to_numpy(float), results["total_damage_pct"].to_numpy(float), "Total damage"),
    ]
    pd.DataFrame(correlations).to_csv(output_dir / "correlation_results.csv", index=False, float_format="%.6f")

    # Threshold sensitivity: rerun lesion detection at k = 3, 3.5, 4, 4.5, 5.
    sensitivity_rows = []
    rank_vectors = {}
    cached_inputs = {}
    for leaf_id, image_path in image_items:
        # Reuse the exact image and segmentation already created in the main pass.
        cached_inputs[leaf_id] = (details_by_leaf[leaf_id]["image"], details_by_leaf[leaf_id]["masks"])
    for threshold in [3.0, 3.5, 4.0, 4.5, 5.0]:
        totals = []
        for leaf_id, image_path in image_items:
            img, masks = cached_inputs[leaf_id]
            damage = build_damage_masks(img, masks, k=threshold)
            totals.append(damage["total_pct"])
        rank_vectors[threshold] = stats.rankdata(totals)
        sensitivity_rows.append({"k": threshold, "mean_total_damage_pct": float(np.mean(totals)), "min_total_damage_pct": float(np.min(totals)), "max_total_damage_pct": float(np.max(totals))})
    pairwise_rhos = []
    for a in rank_vectors:
        for b in rank_vectors:
            if a < b:
                pairwise_rhos.append(float(stats.spearmanr(rank_vectors[a], rank_vectors[b]).statistic))
    min_rank_rho = min(pairwise_rhos) if pairwise_rhos else np.nan
    for row in sensitivity_rows:
        row["minimum_pairwise_rank_spearman"] = min_rank_rho
    pd.DataFrame(sensitivity_rows).to_csv(output_dir / "threshold_sensitivity.csv", index=False, float_format="%.6f")

    # Paired observed-vs-reconstructed contour RHF comparison.
    try:
        wilcoxon_result = stats.wilcoxon(
            results["RHF_x1e3"].to_numpy(float),
            results["RHF_reconstructed_x1e3"].to_numpy(float),
            alternative="two-sided", method="exact",
        )
        wilcoxon_summary = {"statistic": float(wilcoxon_result.statistic), "p_value": float(wilcoxon_result.pvalue)}
    except ValueError:
        wilcoxon_summary = {"statistic": None, "p_value": None}

    rim_values = results["perforation_rim_contrast_sigma"].dropna().to_numpy(float)
    if len(rim_values):
        rim_rng = np.random.default_rng(RANDOM_SEED)
        rim_boot = np.array([
            rim_rng.choice(rim_values, size=len(rim_values), replace=True).mean()
            for _ in range(5000)
        ])
        rim_summary = {
            "mean_sigma": float(rim_values.mean()),
            "bootstrap_95CI": [float(v) for v in np.percentile(rim_boot, [2.5, 97.5])],
            "n_leaves": int(len(rim_values)),
        }
    else:
        rim_summary = {"mean_sigma": None, "bootstrap_95CI": [None, None], "n_leaves": 0}

    summary = {
        "n_leaves": int(len(results)),
        "perforation_rim_contrast": rim_summary,
        "total_lesion_objects": int(results["lesion_count"].sum()),
        "mean_total_damage_pct": float(results["total_damage_pct"].mean()),
        "mean_perforation_pct": float(results["perforation_pct"].mean()),
        "mean_necrotic_pct": float(results["necrotic_pct"].mean()),
        "mean_margin_deficit_pct": float(results["margin_deficit_pct"].mean()),
        "wilcoxon_observed_vs_reconstructed_RHF": wilcoxon_summary,
        "random_seed": RANDOM_SEED,
        "threshold_k": k,
        "note": "Computed from the included images; compare with paper_reference_table1.csv. No reported result is hard-coded into computed outputs.",
    }
    (output_dir / "run_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    make_figures(results, details_by_leaf, lesions, output_dir / "figures")
    print("\nAnalysis complete.")
    print(results[["leaf", "perforation_pct", "necrotic_pct", "margin_deficit_pct", "total_damage_pct", "lesion_count"]].round(3).to_string(index=False))
    print(f"\nOutputs saved to: {output_dir.resolve()}")
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Few-sample leaf damage signal-processing pipeline")
    parser.add_argument("--input-dir", type=Path, default=Path(__file__).parent / "dataset", help="Folder containing leaf images")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent / "results", help="Folder for CSV tables and figures")
    parser.add_argument("--k", type=float, default=K_DEFAULT, help="MAD threshold multiplier (paper default: 4)")
    args = parser.parse_args()
    run_pipeline(args.input_dir, args.output_dir, k=args.k)


if __name__ == "__main__":
    main()