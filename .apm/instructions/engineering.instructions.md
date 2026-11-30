---
applyTo: "**"
---
Keep the implementation small and explainable. Separate deterministic tests from live dependencies. Preserve failure evidence. Use UTC for resource tags and safe dry-run cleanup. Do not invent validation results or credentials. Update docs/validation.md when running checks.


## Reporting extension review
Review `allurerc.mjs`, `rms/summary.py`, `tests/test_summary.py`, `run.sh`, Dockerfile and `.github/workflows/automation.yml`. Allure CLI must be 3.x (default 3.17.0), distinct from the Python adapter version. Preserve genuine raw results, screenshot attachments and JUnit. Generate the report after test failure; do not conceal gate failures or missing evidence. Require a fresh run directory and verify Markdown/JSON summaries agree with JUnit and exit codes. Offline-only validation is conditional, never release-ready. Run `OFFLINE=true ALLURE_ENABLED=false ARTIFACT_DIR=<fresh-dir> ./run.sh` only when Allure cannot be installed, then record the limitation; on an equipped machine use default reporting and verify the actual HTML. Review GitHub step summary, artifact upload and Jenkins description/cleanup. Never claim cancellation cleanup or rendering was exercised without evidence.
