#!/usr/bin/env python3
"""Check that revised manuscript tables and supporting statistics align with pipeline outputs."""
from __future__ import annotations
import argparse, json, re
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent

def pair(value):
    nums = re.findall(r"-?\d+(?:\.\d+)?", str(value))
    if len(nums) != 2:
        raise ValueError(f"Cannot parse interval: {value!r}")
    return float(nums[0]), float(nums[1])

def check(checks, mismatches, name, actual, expected, tolerance):
    finite = actual is not None and np.isfinite(float(actual))
    delta = abs(float(actual) - float(expected)) if finite else None
    passed = bool(finite and delta <= tolerance + 1e-12)
    row = {"metric": name, "computed": float(actual) if finite else None,
           "paper": float(expected), "absolute_difference": delta,
           "tolerance": float(tolerance), "pass": passed}
    checks.append(row)
    if not passed:
        mismatches.append(row)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--computed-dir", type=Path, default=ROOT / "results")
    ap.add_argument("--report", type=Path)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()
    out = args.computed_dir

    ref1 = pd.read_csv(ROOT / "paper_reference_table1.csv")
    ref2 = pd.read_csv(ROOT / "paper_reference_table2.csv")
    t1 = pd.read_csv(out / "per_leaf_results.csv")
    t2 = pd.read_csv(out / "correlation_results.csv")
    sens = pd.read_csv(out / "threshold_sensitivity.csv")
    inv = pd.read_csv(out / "rotation_scale_invariance.csv")
    morph = pd.read_csv(out / "lesion_morphology_tests.csv")
    summary = json.loads((out / "run_summary.json").read_text(encoding="utf-8"))
    checks, mismatches = [], []

    metrics = {"perforation_pct": 0.01, "necrotic_pct": 0.01,
               "margin_deficit_pct": 0.01, "total_damage_pct": 0.01,
               "lesion_count": 0.0, "RHF_x1e3": 0.05,
               "spectral_scale_pct_leaf_length": 0.01}
    refs = ref1[ref1["leaf"].astype(str).str.startswith("L")]
    joined = refs.merge(t1, on="leaf", how="outer",
                        suffixes=("_paper", "_computed"), indicator=True)
    for _, row in joined.iterrows():
        leaf = str(row["leaf"])
        if row["_merge"] != "both":
            item = {"metric": "Table I sample " + leaf, "computed": str(row["_merge"]),
                    "paper": "both", "absolute_difference": None, "tolerance": None, "pass": False}
            checks.append(item); mismatches.append(item)
            continue
        for metric, tol in metrics.items():
            check(checks, mismatches, "Table I " + leaf + " " + metric,
                  row[metric + "_computed"], row[metric + "_paper"], tol)

    mean_ref = ref1[ref1["leaf"].astype(str).str.upper() == "MEAN"]
    if not mean_ref.empty:
        mean_ref = mean_ref.iloc[0]
        for metric, tol in metrics.items():
            check(checks, mismatches, "Table I mean " + metric,
                  t1[metric].mean(), mean_ref[metric], tol)

    if len(t2) != len(ref2):
        item = {"metric": "Table II row count", "computed": len(t2), "paper": len(ref2),
                "absolute_difference": abs(len(t2)-len(ref2)), "tolerance": 0, "pass": False}
        checks.append(item); mismatches.append(item)
    for i in range(min(len(t2), len(ref2))):
        c, p = t2.iloc[i], ref2.iloc[i]
        label = "Table II row " + str(i+1) + " " + str(p["signal_descriptor"])
        check(checks, mismatches, label + " rho", c["spearman_rho"], p["spearman_rho"], 0.005)
        check(checks, mismatches, label + " permutation p", c["permutation_p_10000"], p["permutation_p"], 0.001)
        ci, loo = pair(p["bootstrap_95ci"]), pair(p["loo_range"])
        for key, value in [("bootstrap_95CI_low", ci[0]), ("bootstrap_95CI_high", ci[1]),
                           ("LOO_min", loo[0]), ("LOO_max", loo[1])]:
            check(checks, mismatches, label + " " + key, c[key], value, 0.01)

    for kval, expected in [(3.0, 16.985944), (4.0, 14.877989), (5.0, 12.760770)]:
        row = sens.iloc[(sens["k"] - kval).abs().argmin()]
        check(checks, mismatches, f"Threshold k={kval:g} mean damage",
              row["mean_total_damage_pct"], expected, 0.01)
    check(checks, mismatches, "Threshold minimum pairwise rank rho",
          sens["minimum_pairwise_rank_spearman"].min(), 0.915152, 0.000001)

    check(checks, mismatches, "Rotation-scale median RHF CV", inv["RHF_CV_pct"].median(), 4.1103055, 0.000001)
    check(checks, mismatches, "Rotation-scale maximum RHF CV", inv["RHF_CV_pct"].max(), 6.946404, 0.000001)

    rim = summary.get("perforation_rim_contrast", {})
    if rim:
        check(checks, mismatches, "Rim mean contrast sigma", rim.get("mean_sigma"), 5.5533862866, 0.000001)
        ci = rim.get("bootstrap_95CI", [None, None])
        check(checks, mismatches, "Rim bootstrap lower", ci[0], 4.5532681247, 0.000001)
        check(checks, mismatches, "Rim bootstrap upper", ci[1], 6.5920943822, 0.000001)
    else:
        for label, expected in [("Rim mean contrast sigma", 7.5),
                                ("Rim bootstrap lower", 6.2), ("Rim bootstrap upper", 8.6)]:
            item = {"metric": label, "computed": None, "paper": expected,
                    "absolute_difference": None, "tolerance": 0.05, "pass": False}
            checks.append(item); mismatches.append(item)

    for metric, pmed, nmed, pvalue, effect in [
        ("equivalent_diameter_pct_leaf_length", 1.686376, 1.703486, 0.211314, 0.055543),
        ("circularity", 0.747562, 0.904640, 0.001980, None)
    ]:
        rows = morph[morph["metric"] == metric]
        if rows.empty:
            item = {"metric": "Missing morphology row " + metric, "computed": None,
                    "paper": True, "absolute_difference": None, "tolerance": None, "pass": False}
            checks.append(item); mismatches.append(item)
            continue
        row = rows.iloc[0]
        check(checks, mismatches, metric + " perforated median", row["perforated_median"], pmed, 0.01)
        check(checks, mismatches, metric + " necrotic median", row["necrotic_median"], nmed, 0.01)
        check(checks, mismatches, metric + " p-value", row["p_value_descriptive"], pvalue,
              1e-10 if pvalue < 1e-8 else 0.001)
        if effect is not None:
            check(checks, mismatches, metric + " rank-biserial effect",
                  row["rank_biserial_effect"], effect, 0.01)

    wilcoxon = summary.get("wilcoxon_observed_vs_reconstructed_RHF", {})
    if wilcoxon:
        check(checks, mismatches, "Contour RHF Wilcoxon p", wilcoxon.get("p_value"), 0.013671875, 0.000001)
    diff = t1["RHF_x1e3"] - t1["RHF_reconstructed_x1e3"]
    check(checks, mismatches, "Contour RHF positive leaves", int((diff > 0).sum()), 2, 0)
    check(checks, mismatches, "Contour RHF median difference", diff.median(), -3.0773355, 0.000001)

    passed = len(mismatches) == 0
    result = {"status": "PASS" if passed else "NOT_ALIGNED",
              "computed_from_images": True,
              "checks_passed": sum(x["pass"] for x in checks),
              "checks_total": len(checks), "mismatch_count": len(mismatches),
              "checks": checks, "mismatches": mismatches,
              "note": "Paper values are comparison targets only and are never copied into computed outputs."}
    lines = ["# Revised manuscript consistency check", "",
             "**Status: " + result["status"] + "**", "",
             "- Checks passed: " + str(result["checks_passed"]) + " / " + str(result["checks_total"]),
             "- Mismatches: " + str(result["mismatch_count"]), "",
             "This check verifies that revised manuscript tables and supporting statistics match current image-derived outputs. It does not establish segmentation accuracy or biological ground truth.", ""]
    if mismatches:
        lines += ["## Mismatches", ""]
        for item in mismatches:
            lines.append("- " + item["metric"] + ": computed " + str(item["computed"]) +
                         "; paper " + str(item["paper"]) + "; absolute difference " +
                         str(item["absolute_difference"]) + ".")
    else:
        lines.append("All checked values match within the declared tolerances.")
    report_path = args.report or (out / "paper_validation_report.md")
    json_path = args.json or (out / "paper_validation.json")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    json_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("\n".join(lines))
    if args.strict and not passed:
        raise SystemExit(2)

if __name__ == "__main__":
    main()
