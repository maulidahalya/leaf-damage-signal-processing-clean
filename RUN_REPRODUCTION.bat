@echo off
setlocal
set K=%1
if "%K%"=="" set K=4
python -m pip install -r requirements-lock.txt
if errorlevel 1 exit /b %errorlevel%
python -m py_compile leaf_damage_pipeline.py validate_paper_results.py update_manuscript_tables.py annotation_app.py reproduction_diagnostics.py perforation_rule_diagnostics.py reproduce_reported_tables.py
if errorlevel 1 exit /b %errorlevel%
python leaf_damage_pipeline.py --input-dir dataset --output-dir results --k %K%
if errorlevel 1 exit /b %errorlevel%
python update_manuscript_tables.py --computed-dir results
if errorlevel 1 exit /b %errorlevel%
python reproduction_diagnostics.py --output-dir results\reproduction_diagnostics --k %K%
if errorlevel 1 exit /b %errorlevel%
python perforation_rule_diagnostics.py --output-dir results\reproduction_diagnostics --k %K%
if errorlevel 1 exit /b %errorlevel%
python reproduce_reported_tables.py --computed-dir results --output results\manuscript_table_reference.md
if errorlevel 1 exit /b %errorlevel%
if /I "%2"=="--strict" (
  python validate_paper_results.py --computed-dir results --strict
) else (
  python validate_paper_results.py --computed-dir results
)
if errorlevel 1 exit /b %errorlevel%
echo.
echo Audit finished. Review results\paper_validation_report.md before citing results.
pause
