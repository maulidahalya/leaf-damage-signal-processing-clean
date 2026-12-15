#!/usr/bin/env python3
"""Local browser-based polygon annotation tool for the L01-L10 leaf dataset.

Human annotations are stored separately from algorithm outputs. The tool never
modifies manuscript reference values or computed pipeline results.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import threading
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import cv2
import numpy as np

import leaf_damage_pipeline as pipeline

ROOT = Path(__file__).resolve().parent
DATASET_DIR = ROOT / "dataset"
ANNOTATION_DIR = ROOT / "annotations" / "manual"
DERIVED_DIR = ROOT / "annotations" / "derived"
HTML_FILE = ROOT / "annotation_app.html"
MANIFEST_FILE = ROOT / "manifest.csv"
LABELS = {"perforation", "necrotic", "margin_deficit"}
SAMPLE_MAP: dict[str, str] = {}
IMAGE_CACHE: dict[str, tuple[np.ndarray, str, str]] = {}
OVERLAY_CACHE: dict[str, bytes] = {}
APP_K = 4.0


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_manifest() -> dict[str, str]:
    if not MANIFEST_FILE.exists():
        raise FileNotFoundError("manifest.csv was not found.")
    result: dict[str, str] = {}
    with MANIFEST_FILE.open("r", newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            sample_id = str(row.get("leaf_id", "")).strip()
            filename = str(row.get("filename", "")).strip()
            if not re.fullmatch(r"L\d{2}", sample_id):
                raise ValueError(f"Invalid sample ID in manifest: {sample_id!r}")
            if Path(filename).name != filename or not filename:
                raise ValueError(f"Unsafe image filename in manifest: {filename!r}")
            result[sample_id] = filename
    if not result:
        raise ValueError("manifest.csv contains no image records.")
    return result


def sample_path(sample_id: str) -> Path:
    if sample_id not in SAMPLE_MAP:
        raise ValueError(f"Unknown sample ID: {sample_id}")
    return DATASET_DIR / SAMPLE_MAP[sample_id]


def load_image(sample_id: str) -> tuple[np.ndarray, str, str]:
    if sample_id in IMAGE_CACHE:
        return IMAGE_CACHE[sample_id]
    path = sample_path(sample_id)
    raw = path.read_bytes()
    image = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise RuntimeError(f"Could not decode image {path.name}.")
    digest = hashlib.sha256(raw).hexdigest()
    IMAGE_CACHE[sample_id] = (image, digest, path.name)
    return IMAGE_CACHE[sample_id]


def annotation_path(sample_id: str) -> Path:
    if sample_id not in SAMPLE_MAP:
        raise ValueError(f"Unknown sample ID: {sample_id}")
    return ANNOTATION_DIR / f"{sample_id}.json"


def sample_metadata(sample_id: str) -> dict:
    image, digest, filename = load_image(sample_id)
    height, width = image.shape[:2]
    path = annotation_path(sample_id)
    status = "not_started"
    if path.exists():
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
            if saved.get("image_sha256") != digest:
                status = "image_changed"
            else:
                status = saved.get("review_status", "in_progress")
        except (OSError, json.JSONDecodeError):
            status = "invalid_annotation_file"
    return {
        "sample_id": sample_id,
        "filename": filename,
        "sha256": digest,
        "width": int(width),
        "height": int(height),
        "saved": path.exists(),
        "review_status": status,
    }


def get_annotation(sample_id: str) -> dict:
    meta = sample_metadata(sample_id)
    path = annotation_path(sample_id)
    if not path.exists():
        return {
            **meta, "annotations": [], "review_status": "not_started",
            "warning": None, "read_only": False,
        }
    stored = json.loads(path.read_text(encoding="utf-8"))
    if stored.get("image_sha256") != meta["sha256"]:
        return {
            **meta, "annotations": [], "review_status": "image_changed",
            "warning": (
                "The source image hash differs from the saved annotation. "
                "The existing file has been preserved and is not editable."
            ),
            "read_only": True,
        }
    return {
        **meta,
        "annotations": stored.get("annotations", []),
        "review_status": stored.get("review_status", "in_progress"),
        "annotated_at": stored.get("created_at"),
        "updated_at": stored.get("updated_at"),
        "warning": None,
        "read_only": False,
    }


def validate_payload(payload: dict) -> dict:
    sample_id = str(payload.get("sample_id", ""))
    meta = sample_metadata(sample_id)
    if payload.get("image_sha256") != meta["sha256"]:
        raise ValueError("Image hash mismatch. Reload the image before saving.")
    if int(payload.get("image_width", -1)) != meta["width"]:
        raise ValueError("Image width mismatch.")
    if int(payload.get("image_height", -1)) != meta["height"]:
        raise ValueError("Image height mismatch.")
    status = payload.get("review_status", "in_progress")
    if status not in {"in_progress", "complete"}:
        raise ValueError("review_status must be in_progress or complete.")
    annotations = payload.get("annotations")
    if not isinstance(annotations, list):
        raise ValueError("annotations must be a list.")
    if len(annotations) > 20000:
        raise ValueError("Too many annotation polygons.")
    clean = []
    seen_ids = set()
    for index, item in enumerate(annotations):
        if not isinstance(item, dict):
            raise ValueError(f"Annotation {index + 1} is not an object.")
        label = item.get("label")
        if label not in LABELS:
            raise ValueError(f"Unknown annotation label: {label!r}")
        points = item.get("points")
        if not isinstance(points, list) or len(points) < 3:
            raise ValueError(f"Annotation {index + 1} needs at least three points.")
        clean_points = []
        for point in points:
            if not isinstance(point, (list, tuple)) or len(point) != 2:
                raise ValueError("Each polygon point must be an [x, y] pair.")
            x, y = float(point[0]), float(point[1])
            if not math.isfinite(x) or not math.isfinite(y):
                raise ValueError("Polygon coordinates must be finite.")
            if x < 0 or y < 0 or x >= meta["width"] or y >= meta["height"]:
                raise ValueError("Polygon coordinates are outside the image.")
            clean_points.append([int(round(x)), int(round(y))])
        annotation_id = str(item.get("id") or f"{sample_id}-{index + 1}")
        if annotation_id in seen_ids:
            raise ValueError(f"Duplicate annotation ID: {annotation_id}")
        seen_ids.add(annotation_id)
        clean.append({"id": annotation_id, "label": label, "points": clean_points})
    return {
        "sample_id": sample_id,
        "image_filename": meta["filename"],
        "image_sha256": meta["sha256"],
        "image_width": meta["width"],
        "image_height": meta["height"],
        "schema_version": 1,
        "review_status": status,
        "annotations": clean,
    }


def save_annotation(payload: dict) -> dict:
    clean = validate_payload(payload)
    path = annotation_path(clean["sample_id"])
    path.parent.mkdir(parents=True, exist_ok=True)
    created_at = utc_now()
    if path.exists():
        try:
            previous = json.loads(path.read_text(encoding="utf-8"))
            if previous.get("image_sha256") != clean["image_sha256"]:
                raise ValueError(
                    "An existing annotation belongs to a different source image. "
                    "It was preserved; do not overwrite it without a separate backup."
                )
            created_at = previous.get("created_at", created_at)
        except (json.JSONDecodeError, OSError) as exc:
            raise ValueError("The existing annotation file is unreadable and was preserved.") from exc
    clean["created_at"] = created_at
    clean["updated_at"] = utc_now()
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(clean, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)
    return {
        "saved": True,
        "sample_id": clean["sample_id"],
        "review_status": clean["review_status"],
        "annotation_count": len(clean["annotations"]),
    }


def make_auto_overlay(sample_id: str) -> bytes:
    if sample_id in OVERLAY_CACHE:
        return OVERLAY_CACHE[sample_id]
    image, _, _ = load_image(sample_id)
    segmentation = pipeline.segment_leaf(image)
    damage = pipeline.build_damage_masks(image, segmentation, k=APP_K)
    height, width = image.shape[:2]
    overlay = np.zeros((height, width, 4), dtype=np.uint8)
    # OpenCV PNG arrays use BGRA channel order.
    overlay[np.asarray(damage["perforation"], dtype=bool)] = (0, 0, 255, 105)
    overlay[np.asarray(damage["necrotic"], dtype=bool)] = (0, 145, 255, 95)
    overlay[np.asarray(damage["margin_deficit"], dtype=bool)] = (210, 0, 210, 90)
    for key, color, thickness in [
        ("reconstructed", (255, 255, 0, 255), 2),
        ("outline", (0, 255, 0, 255), 2),
    ]:
        mask = np.asarray(segmentation[key], dtype=np.uint8)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(overlay, contours, -1, color, thickness)
    ok, encoded = cv2.imencode(".png", overlay)
    if not ok:
        raise RuntimeError("Could not encode algorithm overlay.")
    result = encoded.tobytes()
    OVERLAY_CACHE[sample_id] = result
    return result


def object_measurements(annotation: dict, image_shape: tuple[int, int], ell: float) -> dict:
    points = np.asarray(annotation["points"], dtype=np.int32).reshape((-1, 1, 2))
    mask = np.zeros(image_shape, dtype=np.uint8)
    cv2.fillPoly(mask, [points], 1)
    area = int(mask.sum())
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contour = max(contours, key=cv2.contourArea) if contours else None
    perimeter = float(cv2.arcLength(contour, True)) if contour is not None else 0.0
    hull_area = float(cv2.contourArea(cv2.convexHull(contour))) if contour is not None else 0.0
    diameter = math.sqrt(4.0 * area / math.pi) if area > 0 else 0.0
    return {
        "annotation_id": annotation["id"],
        "label": annotation["label"],
        "area_px": area,
        "perimeter_px": perimeter,
        "equivalent_diameter_pct_leaf_length": diameter / max(float(ell), 1e-12) * 100.0,
        "circularity": 4.0 * math.pi * area / (perimeter ** 2) if perimeter > 0 else "",
        "solidity": min(1.0, area / hull_area) if hull_area > 0 else "",
    }


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def export_annotations() -> dict:
    DERIVED_DIR.mkdir(parents=True, exist_ok=True)
    summary_rows = []
    object_rows = []
    manifest_rows = []

    for sample_id in sorted(SAMPLE_MAP):
        image, digest, filename = load_image(sample_id)
        height, width = image.shape[:2]
        segmentation = pipeline.segment_leaf(image)
        reconstructed = np.asarray(segmentation["reconstructed"], dtype=bool)
        ell = float(segmentation["ell"])
        leaf_area = int(reconstructed.sum())

        path = annotation_path(sample_id)
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            if data.get("image_sha256") != digest:
                raise ValueError(f"{sample_id}: annotation hash does not match source image.")
            annotations = data.get("annotations", [])
            review_status = data.get("review_status", "in_progress")
        else:
            annotations = []
            review_status = "not_started"

        masks = {label: np.zeros((height, width), dtype=np.uint8) for label in LABELS}
        for annotation in annotations:
            label = annotation["label"]
            poly = np.asarray(annotation["points"], dtype=np.int32).reshape((-1, 1, 2))
            cv2.fillPoly(masks[label], [poly], 1)
            if label in {"perforation", "necrotic"}:
                object_rows.append({
                    "sample_id": sample_id,
                    **object_measurements(annotation, (height, width), ell),
                })

        p_mask = masks["perforation"].astype(bool)
        n_mask = masks["necrotic"].astype(bool)
        m_mask = masks["margin_deficit"].astype(bool)
        unique_mask = p_mask | n_mask | m_mask
        class_sum = int(p_mask.sum() + n_mask.sum() + m_mask.sum())
        unique_area = int(unique_mask.sum())
        overlap_area = class_sum - unique_area
        outside_area = int(np.count_nonzero(unique_mask & ~reconstructed))
        denominator = max(leaf_area, 1)

        for label, mask in masks.items():
            cv2.imwrite(str(DERIVED_DIR / f"{sample_id}_{label}.png"), mask * 255)

        lesion_annotations = [
            item for item in annotations if item["label"] in {"perforation", "necrotic"}
        ]
        summary_rows.append({
            "sample_id": sample_id,
            "image_filename": filename,
            "image_sha256": digest,
            "image_width": width,
            "image_height": height,
            "review_status": review_status,
            "annotation_polygon_count": len(annotations),
            "reference_reconstructed_leaf_area_px": leaf_area,
            "perforation_area_px": int(p_mask.sum()),
            "necrotic_area_px": int(n_mask.sum()),
            "margin_deficit_area_px": int(m_mask.sum()),
            "unique_damage_area_px": unique_area,
            "sum_of_class_areas_px": class_sum,
            "overlap_area_px": overlap_area,
            "outside_reconstructed_area_px": outside_area,
            "perforation_pct": float(p_mask.sum() / denominator * 100.0),
            "necrotic_pct": float(n_mask.sum() / denominator * 100.0),
            "margin_deficit_pct": float(m_mask.sum() / denominator * 100.0),
            "total_damage_pct_unique": float(unique_area / denominator * 100.0),
            "total_damage_pct_class_sum": float(class_sum / denominator * 100.0),
            "perforation_object_count": sum(x["label"] == "perforation" for x in annotations),
            "necrotic_object_count": sum(x["label"] == "necrotic" for x in annotations),
            "lesion_object_count": len(lesion_annotations),
            "margin_patch_count": sum(x["label"] == "margin_deficit" for x in annotations),
        })
        manifest_rows.append({
            "sample_id": sample_id,
            "image_filename": filename,
            "image_sha256": digest,
            "annotation_file": str(path.relative_to(ROOT)) if path.exists() else "",
            "review_status": review_status,
            "annotation_count": len(annotations),
        })

    summary_fields = list(summary_rows[0].keys()) if summary_rows else []
    object_fields = [
        "sample_id", "annotation_id", "label", "area_px", "perimeter_px",
        "equivalent_diameter_pct_leaf_length", "circularity", "solidity",
    ]
    write_csv(DERIVED_DIR / "annotation_summary.csv", summary_rows, summary_fields)
    write_csv(DERIVED_DIR / "annotation_objects.csv", object_rows, object_fields)
    (DERIVED_DIR / "annotation_manifest.json").write_text(
        json.dumps({"exported_at": utc_now(), "samples": manifest_rows}, indent=2) + "\n",
        encoding="utf-8",
    )
    return {
        "sample_count": len(summary_rows),
        "complete_count": sum(x["review_status"] == "complete" for x in summary_rows),
        "polygon_count": sum(x["annotation_polygon_count"] for x in summary_rows),
        "summary_csv": "annotation_summary.csv",
        "objects_csv": "annotation_objects.csv",
        "mask_count": len(summary_rows) * len(LABELS),
        "note": (
            "Percentages use the algorithm-reconstructed leaf mask as denominator. "
            "Manual polygon areas are not silently clipped to that mask; outside-mask "
            "pixels and class overlaps are reported for quality review."
        ),
    }


def send_bytes(handler: BaseHTTPRequestHandler, data: bytes, content_type: str, status: int = 200) -> None:
    handler.send_response(status)
    handler.send_header("Content-Type", content_type)
    handler.send_header("Content-Length", str(len(data)))
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(data)


def send_json(handler: BaseHTTPRequestHandler, data: dict, status: int = 200) -> None:
    body = json.dumps(data, ensure_ascii=False).encode("utf-8")
    send_bytes(handler, body, "application/json; charset=utf-8", status)


class AnnotationHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        if parsed.path == "/":
            if not HTML_FILE.exists():
                return send_json(self, {"error": "annotation_app.html is missing"}, 500)
            return send_bytes(self, HTML_FILE.read_bytes(), "text/html; charset=utf-8")
        if parsed.path == "/api/samples":
            try:
                rows = [sample_metadata(sample_id) for sample_id in sorted(SAMPLE_MAP)]
                complete = sum(row["review_status"] == "complete" for row in rows)
                return send_json(self, {"samples": rows, "complete_count": int(complete)})
            except Exception as exc:
                return send_json(self, {"error": str(exc)}, 500)
        if parsed.path in {"/api/image", "/api/overlay", "/api/annotation"}:
            sample_id = query.get("id", [""])[0]
            try:
                if parsed.path == "/api/image":
                    return send_bytes(self, sample_path(sample_id).read_bytes(), "image/webp")
                if parsed.path == "/api/overlay":
                    return send_bytes(self, make_auto_overlay(sample_id), "image/png")
                return send_json(self, get_annotation(sample_id))
            except Exception as exc:
                return send_json(self, {"error": str(exc)}, 400)
        if parsed.path.startswith("/download/"):
            filename = parsed.path.rsplit("/", 1)[-1]
            allowed = {"annotation_summary.csv", "annotation_objects.csv", "annotation_manifest.json"}
            path = DERIVED_DIR / filename
            if filename not in allowed or not path.exists():
                return send_json(self, {"error": "File not found."}, 404)
            content_type = "application/json" if filename.endswith(".json") else "text/csv; charset=utf-8"
            return send_bytes(self, path.read_bytes(), content_type)
        if parsed.path == "/guide":
            guide = ROOT / "ANNOTATION_GUIDE.md"
            if guide.exists():
                return send_bytes(self, guide.read_bytes(), "text/markdown; charset=utf-8")
        return send_json(self, {"error": "Not found."}, 404)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path not in {"/api/annotation", "/api/export"}:
            return send_json(self, {"error": "Not found."}, 404)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 10_000_000:
                raise ValueError("Request body is empty or too large.")
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if parsed.path == "/api/annotation":
                return send_json(self, save_annotation(payload))
            return send_json(self, export_annotations())
        except Exception as exc:
            return send_json(self, {"error": str(exc)}, 400)

    def log_message(self, format_string: str, *args) -> None:
        print("[annotation-app] " + format_string % args)


def run_check() -> int:
    print("Checking the L01-L10 annotation inputs...")
    if len(SAMPLE_MAP) != 10:
        raise SystemExit(f"Expected 10 samples in manifest.csv, found {len(SAMPLE_MAP)}.")
    for sample_id in sorted(SAMPLE_MAP):
        meta = sample_metadata(sample_id)
        print(
            f"{sample_id}: {meta['filename']} | {meta['width']}x{meta['height']} | "
            f"SHA256 {meta['sha256'][:12]}..."
        )
    print("Input check passed. No annotations or paper values were modified.")
    return 0


def main() -> None:
    global APP_K
    parser = argparse.ArgumentParser(description="Browser-based manual leaf-damage annotation for L01-L10.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind address (default: local computer only).")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--k", type=float, default=4.0, help="Threshold for the optional algorithm overlay.")
    parser.add_argument("--no-browser", action="store_true", help="Do not open a browser automatically.")
    parser.add_argument("--check-only", action="store_true", help="Check manifest and decode all ten images, then exit.")
    parser.add_argument("--export-only", action="store_true", help="Export saved annotations to CSV and PNG masks, then exit.")
    args = parser.parse_args()
    APP_K = float(args.k)
    if args.port < 1 or args.port > 65535:
        raise SystemExit("Port must be between 1 and 65535.")
    if args.host not in {"127.0.0.1", "localhost", "::1"}:
        print("WARNING: The annotation server is not restricted to this computer.")
    if args.check_only:
        run_check()
        return
    if args.export_only:
        print(json.dumps(export_annotations(), indent=2))
        return

    server = ThreadingHTTPServer((args.host, args.port), AnnotationHandler)
    url = f"http://{args.host}:{args.port}/"
    print("Leaf annotation app is running at " + url)
    print("Keep this terminal open while annotating. Press Ctrl+C to stop.")
    if not args.no_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping annotation server...")
    finally:
        server.server_close()


if __name__ == "__main__":
    SAMPLE_MAP = load_manifest()
    main()
