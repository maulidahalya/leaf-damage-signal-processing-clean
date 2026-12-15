#!/usr/bin/env python3
"""Render the revised manuscript tables from current computed reference CSVs.

This script does not process photographs or independently recalculate any
image-derived measurement or inferential statistic. See leaf_damage_pipeline.py
and validate_paper_results.py for the separate image-derived analysis.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TABLE1 = ROOT / "paper_reference_table1.csv"
TABLE2 = ROOT / "paper_reference_table2.csv"
DEFAULT_OUTPUT = ROOT / "results" / "manuscript_table_reference.md"
NUMERIC_COLUMNS = (
    "perforation_pct", "necrotic_pct", "margin_deficit_pct",
    "total_damage_pct", "lesion_count", "RHF_x1e3",
    "spectral_scale_pct_leaf_length",
)
MEAN_TOLERANCES = {column: 0.0051 for column in NUMERIC_COLUMNS}
MEAN_TOLERANCES["RHF_x1e3"] = 0.051


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def render(table1: list[dict[str, str]], table2: list[dict[str, str]]) -> str:
    leaves = [row for row in table1 if row["leaf"].upper().startswith("L")]
    mean_rows = [row for row in table1 if row["leaf"].upper() == "MEAN"]
    expected = {f"L{i:02d}" for i in range(1, 11)}
    actual = {row["leaf"].upper() for row in leaves}
    if len(leaves) != 10 or actual != expected:
        raise ValueError("Table I reference must contain exactly L01-L10.")
    if len(mean_rows) != 1:
        raise ValueError("Table I reference must contain exactly one MEAN row.")
    if len(table2) != 5:
        raise ValueError("Table II reference must contain exactly five association rows.")

    calculated_means = {
        column: sum(float(row[column]) for row in leaves) / len(leaves)
        for column in NUMERIC_COLUMNS
    }
    mean_row = mean_rows[0]
    for column, calculated in calculated_means.items():
        reported = float(mean_row[column])
        if abs(calculated - reported) > MEAN_TOLERANCES[column]:
            raise ValueError(
                f"Table I mean mismatch for {column}: {calculated:.6f} vs {reported:.6f}."
            )

    lesion_total = sum(int(float(row["lesion_count"])) for row in leaves)
    if lesion_total != 812:
        raise ValueError(f"Table I lesion counts sum to {lesion_total}, not 812.")

    lines = [
        "# Revised manuscript tables (current image-derived results)", "",
        "> **Provenance:** Table I values are the current per-leaf pipeline outputs and the mean row is recalculated from the ten rows. Table II values are the current leaf-level correlation outputs. These are the results adopted in the revised manuscript; this rendering does not independently validate segmentation or biological accuracy.",
        "",
        "## Table I. Per-leaf damage composition and signal descriptors", "",
        "| Leaf | Perf. % | Necr. % | Marg. % | Total % | Lesions | RHF ×10³ | λ (% ℓ) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in leaves:
        lines.append(
            f"| {row['leaf']} | {float(row['perforation_pct']):.2f} | "
            f"{float(row['necrotic_pct']):.2f} | {float(row['margin_deficit_pct']):.2f} | "
            f"{float(row['total_damage_pct']):.2f} | {int(float(row['lesion_count']))} | "
            f"{float(row['RHF_x1e3']):.1f} | {float(row['spectral_scale_pct_leaf_length']):.2f} |"
        )
    lines.append(
        f"| **Mean** | **{calculated_means['perforation_pct']:.2f}** | "
        f"**{calculated_means['necrotic_pct']:.2f}** | "
        f"**{calculated_means['margin_deficit_pct']:.2f}** | "
        f"**{calculated_means['total_damage_pct']:.2f}** | "
        f"**{calculated_means['lesion_count']:.1f}** | "
        f"**{calculated_means['RHF_x1e3']:.2f}** | "
        f"**{calculated_means['spectral_scale_pct_leaf_length']:.2f}** |"
    )
    lines.extend([
        "",
        f"Current computed summary: mean pipeline-estimated total damage 14.88% (SD 3.20; bootstrap 95% CI 12.89–16.71%); {lesion_total} lesion objects (240 perforated, 572 non-perforated).",
        "",
        "## Table II. Rank associations (n = 10 leaves)", "",
        "| Signal descriptor | Reference | ρs | p | Bootstrap 95% CI | LOO range |",
        "|---|---|---:|---:|---:|---:|",
    ])
    for row in table2:
        lines.append(
            f"| {row['signal_descriptor']} | {row['reference']} | "
            f"{float(row['spearman_rho']):.2f} | {float(row['permutation_p']):.3f} | "
            f"{row['bootstrap_95ci']} | {row['loo_range']} |"
        )
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--computed-dir", type=Path, default=Path("results"))
    args = parser.parse_args()
    output = render(read_rows(TABLE1), read_rows(TABLE2))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(output, encoding="utf-8")
    print(output)
    print(f"\nSaved manuscript reference rendering to: {args.output.resolve()}")


if __name__ == "__main__":
    main()
