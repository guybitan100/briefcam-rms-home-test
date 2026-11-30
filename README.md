# BriefCam RMS | Automation & DevOps Home Assignment

A small Python automation system for the Rick and Morty API, with test infrastructure, Docker, Jenkins, Azure IaC and operational cleanup. APM is development-time guidance only. See `docs/requirements.md` for traceability and `docs/validation.md` for actual execution evidence. The interview slide deck is `docs/BriefCam_Automation_Architecture_Guide.pdf`; `docs/architecture-guide.md` maps each slide to code and lists where the slides differ from the implementation.

## Architecture
`rms.main` -> `RickMortyClient` (pagination + batch GET) -> `Character` models -> introduction report. Pytest runs deterministic local tests and independent live API/Chrome checks. `ImagePage` encapsulates synchronization and screenshots. `run.sh` preserves evidence, enforces `rms.gate`, generates Allure 3 HTML and creates a workflow summary in JSON and Markdown. Jenkins and GitHub Actions build a revision-tagged image, run the container, archive artifacts and clean up. Terraform proposes a short-lived Azure Container Instance (ACI); `rms.cleanup` simulates TTL cleanup.

## Local setup
Python 3.12 recommended; install Google Chrome for the live UI test (Selenium Manager can obtain a matching driver, or set CHROME_BINARY and CHROMEDRIVER). Network access is needed for live tests.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
npm install -g allure@3.17.0   # Node.js 22, Allure Report 3 CLI
allure --version
OFFLINE=true ARTIFACT_DIR=artifacts/offline ./run.sh       # local deterministic checks, not release validation
ARTIFACT_DIR=artifacts/full ./run.sh  # full API workflow + unit/API/UI tests
# run.sh can be invoked from any directory; ARTIFACT_DIR is resolved against the caller's directory.
python -m rms.main          # only generate introductions
python -m pytest -m live    # only live integration checks
```

Configuration: `API_BASE_URL` (default https://rickandmortyapi.com/api), `API_TIMEOUT` (15s), `MIN_CHARACTERS` (30), `RANDOM_SEED` (optional), `UI_CHARACTER_ID` (1), `HEADLESS` (true), `ARTIFACT_DIR` (artifacts), `OFFLINE` (false), `MAX_FAILURES` (0), `MIN_TESTS` (see run.sh), `CHROME_BINARY`, `CHROMEDRIVER`, `CHROME_NO_SANDBOX` (false outside Docker), `ALLURE_ENABLED` (true; false only for offline diagnostic runs), `SOURCE_REVISION` and `PIPELINE_RUN_ID` (optional traceability metadata). Use a fresh output directory per run; a successful retry must never overwrite first-attempt evidence. Image filenames use sanitized character name, ID and UTC timestamp. Unknown location is reported separately rather than falsely claiming a match.

## Docker and Jenkins
```sh
docker build -t briefcam-rms:local .
mkdir -p artifacts && chmod 777 artifacts  # disposable local directory; container UID 10001
docker run --rm --shm-size=1g -v "$PWD/artifacts:/artifacts" briefcam-rms:local
```
For Apple Silicon, Docker BuildKit selects the matching Chrome for Testing architecture; use `--platform linux/amd64` for the Azure image. Browser and driver share a pinned version; base image and transitive packages are not digest-locked. Docker runs non-root with Chrome sandbox disabled for compatibility; use only isolated CI workers and trusted test URLs. In production prefer sandbox-capable runners, image digest and dependency lock hashes, and shared-volume UID/ACL permissions rather than mode 777.

Jenkins requires a Linux `docker` agent, Docker CLI/daemon, Git, Python 3 and JUnit plugin. Set up a Pipeline from SCM. Parameters control offline mode, allowed assertion failures and seed. Default full validation fails on any test failure, missing report, collection/runtime errors or app failure. An offline run is not a release validation. `post always` archives logs/JUnit/screenshots and removes only run-specific Docker resources; node loss can prevent cleanup, so an external janitor is recommended. No secrets needed for public API. If using private registries, use Jenkins credentials binding, not hard-coded tokens.

## Allure 3 and workflow summary
Allure Report **3.17.0** is the Node.js CLI; `allure-pytest==2.16.2` is the separate Pytest integration, not the report version. Docker installs both. `allurerc.mjs` selects the Awesome plugin with a portable single-file HTML report. Raw results, logs, JUnit and screenshots are retained even when the quality gate fails. Selenium attaches screenshots on success or failure when available. No report is uploaded externally.

```sh
# Use a new artifact directory for each invocation.
OFFLINE=true ARTIFACT_DIR=artifacts/run-001 ./run.sh
allure open artifacts/run-001/allure-report
# Regenerate a report from existing genuine raw results:
allure generate artifacts/run-001/allure-results --config allurerc.mjs \
  --output artifacts/run-001/allure-report
# Explicit fallback for an offline machine without the Allure dependencies:
OFFLINE=true ALLURE_ENABLED=false ARTIFACT_DIR=artifacts/run-002 ./run.sh
```

`workflow-summary.md` provides workflow status, execution mode, revision, application/Pytest exit codes, gate, report generation status, passed/failed/errors/skipped/deselected, pass rate and individual test results. JSON is provided for programmatic consumers. The default minimum is 75 offline and 79 full tests (offline excludes the `live` and `ui` markers). Update both values in `run.sh` when adding or removing tests. `rms.gate` and `rms.summary` share one gate rule, so the CI exit code and the published summary cannot disagree, and both list the specific reasons for a gate failure. Full mode fails if reporting is disabled or generation fails. `CONDITIONAL` means offline-only or tolerated assertion failures; it is not release approval. Jenkins displays the summary in its build description and marks conditional builds unstable. `.github/workflows/automation.yml` writes the Markdown to `GITHUB_STEP_SUMMARY` and uploads the full evidence directory even on failure, subject to runner availability. In GitHub Actions the job exit code represents the configured gate; a successful offline job is still labelled CONDITIONAL in the summary. Cancellation/runner loss may prevent final publishing; no claim is made otherwise.

See `docs/reporting.md`, `docs/BriefCam_RMS_Engineering_Masterbook_EN_Reporting_Edition.pdf` and `examples/reporting-validation/` for the actual offline evidence. Allure 3.17.0 HTML generation was executed and rendered in a later session; see `examples/allure3-offline-run/allure-report/index.html` and `docs/validation.md`. The included English masterbook contains a reporting addendum; earlier code listings and 14-test counts describe the historical baseline, not the revised sources.

## Azure / Terraform
ACI is appropriate for a short-lived, one-shot container without a VM or cluster to maintain. The proposed Linux container group has no public inbound IP and restart policy Never. A unique environment name and separate resource group per pipeline run avoid collisions; use run ID in the name. Tags align exactly with cleanup CLI metadata. Creation timestamp is passed once, not recalculated by `timestamp()` on each plan. Use an accessible Linux amd64 image, preferably pinned by digest. An actual deploy is not required and was not done. No registry is provisioned. For cloud artifact durability, extend with Azure Files or Blob upload using managed identity before teardown; current cloud example retains only container-local files until removal. Local Docker/Jenkins persists artifacts by bind mount.

```sh
terraform -chdir=infra fmt -check
terraform -chdir=infra init -backend=false
terraform -chdir=infra validate
```
`fmt -check`, `init -backend=false` and `validate` pass with Terraform 1.17.2 and azurerm 4.81.0 (see `docs/validation.md`). The container receives `SOURCE_REVISION` and `PIPELINE_RUN_ID` so cloud runs remain traceable; `random_seed` and `max_failures` are variables; `cleanup_tags` outputs the exact tag set evaluated by `rms.cleanup`.
If authorized to deploy, configure Azure authentication and supply all variables (see `infra/example.tfvars.example`). In a shared team use an Azure Blob backend with separate keys per environment/run, Azure AD authentication, restricted RBAC, versioning and blob-lease locking. Bootstrap state storage separately; keep state outside ephemeral RG. Run `terraform destroy` in a finally/always stage using the same state key and variables after collecting artifacts. TTL is metadata, not automatic deletion; run a separate authorized janitor to cover cancellation or agent loss. Never apply/destroy as part of this submission without approval.

## Cleanup utility
```sh
python -m rms.cleanup examples/resources.json --now 2026-11-30T12:00:00Z
python -m rms.cleanup examples/resources.json --now 2026-11-30T12:00:00Z --apply
```
Dry-run is default. Only tagged `briefcam-rms-test` resources with valid ownership, UTC-convertible creation time and positive integer TTL qualify. Resources without that purpose tag (including untagged ones) are `PROTECTED`, never candidates. TTL must be a whole number (`"24"` or `24`); `1.9`, `true` and `"6h"` are invalid rather than silently truncated. Every line states its reason and a final `SUMMARY` line gives the totals. `--apply` reports simulated deletion and never changes the JSON or Azure. Exit codes: 0 valid inventory, 2 unreadable/malformed inventory or arguments, 3 at least one invalid record (other valid candidates still reported). Expiration is inclusive at creation+TTL.

## APM / AI assistance
Install Microsoft Agent Package Manager using its official instructions, then from repo root:
```sh
apm install --target copilot,claude
apm compile
apm audit
```
The local skill is `.apm/skills/briefcam-rms/SKILL.md`; agent, instructions and prompts are included. See `docs/ai-usage.md`. APM is not required for runtime and has not been executed in this environment. Review generated changes before committing.

## Limitations and future improvements
- See validation.md: real API, Selenium, Docker, Jenkins and APM installation require a suitable environment and remain unverified. Allure HTML generation and Terraform validation have been executed. No fabricated browser screenshots included.
- Public API availability and schema changes are external dependencies. Tests use fixed IDs and do not depend on random selection; live checks may still fail on upstream changes. Retries are bounded for idempotent GETs only.
- Production extensions: dependency lock hashes, registry authentication, remote artifact storage, run-specific state backend, stronger metadata ownership allowlist, live janitor with permission boundaries, metrics/traces and contract tests. Do not overbuild for the timebox.
- Troubleshooting scenario: `docs/troubleshooting.md`.

## Sources
- https://rickandmortyapi.com/documentation
- https://microsoft.github.io/apm/producer/create-a-package/
- https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/container_group
- https://googlechromelabs.github.io/chrome-for-testing/
