#!/usr/bin/env bash
set -euo pipefail
K=4
if [ -n "$1" ]; then K="$1"; fi
STRICT=""
if [ "$#" -ge 2 ] && [ "$2" = "--strict" ]; then STRICT="--strict"; fi
python -m pip install -r requirements-lock.txt
python -m py_compile leaf_damage_pipeline.py validate_paper_results.py update_manuscript_tables.py annotation_app.py reproduction_diagnostics.py perforation_rule_diagnostics.py reproduce_reported_tables.py
python leaf_damage_pipeline.py --input-dir dataset --output-dir results --k "$K"
python update_manuscript_tables.py --computed-dir results
python reproduction_diagnostics.py --output-dir results/reproduction_diagnostics --k "$K"
python perforation_rule_diagnostics.py --output-dir results/reproduction_diagnostics --k "$K"
python reproduce_reported_tables.py --computed-dir results --output results/manuscript_table_reference.md
python validate_paper_results.py --computed-dir results $STRICT
