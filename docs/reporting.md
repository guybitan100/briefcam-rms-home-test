# Allure 3 | Workflow reporting extension

The assignment requires test reports, logs, screenshots, build status and quality gates. This extension retains the original JUnit gate as the independent decision mechanism, adds Allure Report 3 as the diagnostic UI, and produces a compact workflow summary. No Azure deployment or external publishing is required.

## Components and data flow

1. `run.sh` checks for stale output, runs the application in full mode, and starts Pytest with JUnit and Allure result collection.
2. `allure-pytest==2.16.2` writes raw results. The Selenium test attaches its real PNG when captured; failure capture is best effort and cannot replace the original exception.
3. `rms.gate` reads JUnit and evaluates minimum executed tests, allowed assertion failures, errors and Pytest exit status. The default minimum is 75 offline / 79 full. `rms.summary` reuses the same `rms.gate.evaluate` rule and records its reasons in `gate_reasons`.
4. Node.js 22 and `allure@3.17.0` generate the Awesome single-file report from raw results. Reporting failure is visible and fails the run. No fake or stale HTML is accepted.
5. `rms.summary` creates Markdown and JSON from the same JUnit plus exit codes, with deselection counts captured by Pytest. It reconciles test, application and reporting status.
6. Jenkins archives artifacts and shows a build description. GitHub Actions publishes the Markdown in `GITHUB_STEP_SUMMARY` and uploads artifacts. `always` hooks are best effort if the runner is lost.

## Status contract

| Status | Meaning |
|---|---|
| PASSED | Full execution, app success, gate passed, zero assertion failures and Allure HTML generated |
| CONDITIONAL | Offline-only validation or a configured tolerance allowed assertion failures |
| FAILED | App failure, gate failure, invalid/missing evidence, reporting failure, or disabled reporting in full mode |

The pass-rate denominator is executed cases, excluding skipped cases; deselected cases are reported separately. No test counts are inferred when no JUnit exists (zero observed results, with an explicit error). A local offline conditional run exits 0 only when the configured checks pass. Jenkins marks it unstable; GitHub shows the conditional state in the summary. Do not use a conditional run as release approval.

## Run locally

```sh
pip install -r requirements.txt
npm install -g allure@3.17.0
allure --version
OFFLINE=true ARTIFACT_DIR=artifacts/run-001 ./run.sh
allure open artifacts/run-001/allure-report
ARTIFACT_DIR=artifacts/run-002 ./run.sh
```

For a machine without access to npm/PyPI, run the explicit no-report offline mode with already installed base Python dependencies:

```sh
OFFLINE=true ALLURE_ENABLED=false ARTIFACT_DIR=artifacts/run-003 ./run.sh
```

Never present the fallback summary as an actual Allure HTML report. The original evidence (`examples/reporting-validation*`) shows 25 passed with Allure DISABLED. Current evidence with a real Allure 3.17.0 report is in `examples/allure3-offline-run/` (75 passed, gate PASS, Allure GENERATED, workflow CONDITIONAL). Results are grouped in the report by dependency (Offline, Local UI, Live API, Live UI) and by test module. Forced-gate and missing-adapter failure examples are also included. The packaged English book preserves its original baseline chapters with a reporting addendum; current code and this document take precedence for reporting behavior.

## References
- https://allurereport.org/docs/v3/generate-report/
- https://allurereport.org/docs/v3/configure/
- https://allurereport.org/docs/v3/migrate/
- https://pypi.org/project/allure-pytest/2.16.2/
- https://allurereport.org/docs/integrations-maven/ (documents Allure 3.17.0)
