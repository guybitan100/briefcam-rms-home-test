# BriefCam RMS | Automation & DevOps Home Assignment

A small Python automation system for the Rick and Morty API, with Pytest/Selenium test infrastructure, Docker, Jenkins and GitHub Actions pipelines, Azure Terraform and a TTL cleanup utility. Supporting documents: `docs/RMS_Engineering_Masterbook.pdf` (engineering book, incl. the troubleshooting answer) and `docs/RMS_Architecture.pdf` (30-slide interview deck). When a document and the code differ, the code and this README are authoritative.

## Requirement map
| Task | Implementation | Tests / evidence |
|---|---|---|
| 1 API + data model | `rms/api.py` (pagination, retries, batched character GET), `rms/models.py` (`Character`, `same_location`), `rms/main.py` (selection, config, report) | `tests/test_unit.py`, `tests/test_workflow.py` |
| 2 Pytest | fixtures in `tests/conftest.py`; markers `live`, `ui` in `pytest.ini` | positive/404 API tests in `tests/test_live.py`; location tests in `tests/test_unit.py` |
| 3 Selenium | `rms/image_page.py` (Page Object, explicit image-load wait, element screenshot) | `tests/test_live.py`, `tests/test_image_page.py` |
| 4 Docker | `Dockerfile`, `run.sh` | artifacts bind-mounted to `/artifacts` |
| 5 CI/CD | `Jenkinsfile`, `.github/workflows/automation.yml`, `rms/gate.py`, `rms/summary.py` | `tests/test_gate.py`, `tests/test_summary.py` |
| 6 Azure IaC | `infra/main.tf`, `infra/variables.tf` | `terraform validate` in CI |
| 7 Cleanup CLI | `rms/cleanup.py`, `examples/resources.json` | `tests/test_cleanup.py` |
| 8 Troubleshooting | Masterbook chapters 18-19 (`docs/RMS_Engineering_Masterbook.pdf`) | - |

## Architecture
`rms.main` -> `RickMortyClient` (pagination + one batched character GET) -> `Character` models -> `characters_introduction.txt`. Transport, models and business logic are separate modules. Pytest runs deterministic offline tests (mocks and loopback HTTP servers) and independent `live` API/Chrome checks with fixed IDs, so random selection never decides a test result. `ImagePage` encapsulates browser synchronisation and screenshots. `run.sh` runs the application, Pytest, the quality gate (`rms.gate`), Allure 3 and the workflow summary (`rms.summary`) and preserves all evidence. Jenkins and GitHub Actions build a revision-tagged image, run it, publish artifacts and remove only run-specific resources. Terraform proposes a short-lived Azure Container Instance; `rms.cleanup` simulates TTL cleanup.

## Local setup
Python 3.12 recommended. Install Google Chrome for UI tests (Selenium Manager can obtain a matching driver, or set `CHROME_BINARY` and `CHROMEDRIVER`). Live tests need network access.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
npm install -g allure@3.17.0   # Node.js 22, Allure Report 3 CLI
OFFLINE=true ARTIFACT_DIR=artifacts/offline ./run.sh   # deterministic checks only, not release validation
ARTIFACT_DIR=artifacts/full ./run.sh                   # application + all unit/API/UI tests
python -m rms.main                                     # only generate introductions
python -m pytest -m live                               # only live checks
```

`run.sh` can be invoked from any directory (`ARTIFACT_DIR` is resolved against the caller's directory) and refuses a non-empty artifact directory, so a retry never overwrites first-attempt evidence.

Configuration: `API_BASE_URL` (https://rickandmortyapi.com/api), `API_TIMEOUT` (15 s), `MIN_CHARACTERS` (30), `RANDOM_SEED` (optional), `UI_CHARACTER_ID` (1), `HEADLESS` (true), `ARTIFACT_DIR` (artifacts), `OFFLINE` (false), `MAX_FAILURES` (0), `MIN_TESTS` (79 full / 75 offline), `CHROME_BINARY`, `CHROMEDRIVER`, `CHROME_NO_SANDBOX` (false outside Docker), `ALLURE_ENABLED` (true; false only for offline diagnostic runs), `SOURCE_REVISION` and `PIPELINE_RUN_ID` (traceability). Invalid values fail fast with a clear message. Screenshots are named `CHARACTER_NAME-ID-TIMESTAMP.png` (name sanitised, UTC timestamp). An unknown location is reported as `unknown`, never as a match.

## Docker
```sh
docker build -t briefcam-rms:local .
mkdir -p artifacts/d1 && chmod 777 artifacts/d1   # disposable local directory; container runs as UID 10001
docker run --rm --shm-size=1g -v "$PWD/artifacts/d1:/artifacts" briefcam-rms:local
```
Chrome for Testing and ChromeDriver share a pinned version. Use `--platform linux/amd64` on Apple Silicon if no arm64 build exists for that version, and for the Azure image. Base image and transitive packages are not digest-locked. The container runs non-root with the Chrome sandbox disabled for compatibility; use isolated CI workers and trusted test URLs. In production prefer sandbox-capable runners, image digests, dependency lock hashes and UID/ACL permissions instead of mode 777.

## CI/CD, quality gate and reporting
**GitHub Actions** (`.github/workflows/automation.yml`): a fast `checks` job (offline suite + gate, `terraform fmt/init/validate`), then `automation` builds a run-tagged image, runs it, writes the workflow summary to the job page, uploads `artifacts/` and removes run-specific Docker resources, all with `if: always()`. Manual runs accept offline mode, allowed failures and seed. Permissions are `contents: read`.

**Jenkins** (`Jenkinsfile`): needs a Linux `docker` agent with Docker, Git, Python 3 and the JUnit plugin. Parameters are validated, the image is tagged with the commit and unique build tag, `post always` archives artifacts, publishes JUnit, sets the build description from the summary and removes only this build's container and image. Node loss can prevent cleanup, so an external janitor is recommended. No secrets are needed for the public API; private registries would use credentials binding.

**Gate** (`rms.gate`): fails on too few executed tests, failures above `MAX_FAILURES`, any error, pytest exit codes other than 0/1, a missing or malformed report, or a pytest exit code that disagrees with the report. `rms.summary` reuses the same rule, so the exit code and the published summary cannot disagree. Status: `PASSED` (full run, no failures, report generated), `CONDITIONAL` (offline or tolerated failures; not release approval), `FAILED` (application, gate or reporting failure). Update both minimums in `run.sh` when adding or removing tests.

**Allure**: Allure Report 3.17.0 is the Node.js CLI; `allure-pytest==2.16.2` is the Pytest adapter. `allurerc.mjs` produces a single-file HTML report. Raw results, logs, JUnit and screenshots are kept even when the gate fails. Nothing is uploaded externally.

## Azure / Terraform
ACI fits a short-lived, one-shot container without a VM or cluster to maintain. The Linux container group has no public IP and restart policy `Never`. Each pipeline run uses a unique environment name and its own resource group, so runs are independent. Tags (`owner`, `purpose`, `creation_time`, `ttl_hours`, `pipeline_run_id`) match the cleanup CLI exactly; `creation_time` is passed once, not recalculated on each plan. The container receives `SOURCE_REVISION` and `PIPELINE_RUN_ID`.

```sh
terraform -chdir=infra fmt -check
terraform -chdir=infra init -backend=false
terraform -chdir=infra validate
```
Shared state: an Azure Blob backend with a separate key per environment/run, Entra ID auth, restricted RBAC, versioning and blob-lease locking; state storage is bootstrapped separately, outside the ephemeral resource group. Removal: `terraform destroy` with the same state key and variables in an always-run stage after collecting artifacts; TTL tags are metadata, not automatic deletion, so a scheduled janitor covers cancellation or agent loss. Not deployed. Limitations: no registry, no remote artifact storage (container-local files are lost on teardown; add Azure Files or Blob upload with a managed identity).

## Cleanup utility
```sh
python -m rms.cleanup examples/resources.json --now 2026-11-30T12:00:00Z          # dry-run (default)
python -m rms.cleanup examples/resources.json --now 2026-11-30T12:00:00Z --apply  # simulated deletion
```
Only resources tagged `purpose=briefcam-rms-test` with a name, owner, run ID, timezone-aware creation time and positive whole-number TTL can expire; anything else is `PROTECTED` or `INVALID`, never a candidate. `1.9`, `true` and `"6h"` are invalid, not truncated. Each line gives its reason, followed by a `SUMMARY` line. `--apply` never changes the JSON or Azure. Exit codes: 0 valid inventory, 2 unreadable inventory or bad arguments, 3 at least one invalid record. Expiry is inclusive at creation + TTL.

## Validation evidence
- **GitHub Actions**: every push on 2026-11-30 (commits `e696a72` to `c323d55`) completed with both jobs green. In full mode `run.sh` exits 0 only when the application succeeds, at least 79 tests run without failure and the Allure report is generated, so these runs exercised the live API, Chrome, the Docker build and Allure on GitHub's runners. Per-run evidence is in the `rms-results-*` workflow artifact.
- **Local, Allure 3.17.0** (`examples/`): `allure3-offline-run` (75 passed, gate PASS, CONDITIONAL), `allure3-forced-gate-failure` (`MIN_TESTS=999`, gate FAIL, exit 1), `allure3-full-run-network-blocked` (public API blocked: live tests fail, gate FAIL, workflow FAILED). Test names in these files reflect the suite at the time of recording.
- **Not executed**: Jenkins (including cancellation cleanup), APM CLI, any Azure deployment.

## Known limitations and incomplete tasks
- No browser screenshot is committed under `examples/`; it is produced by every full run (see the GitHub Actions artifact).
- Public API availability and schema are external dependencies; live checks use fixed IDs but can still fail on upstream changes. Retries are bounded and only for idempotent GETs.
- The UI test verifies a fixed character (`UI_CHARACTER_ID`) rather than one of the randomly selected pair, for determinism.
- HTTP redirects are followed without re-checking the origin, and Chrome navigates to the API-supplied image URL without an allowlist.

## Future improvements
Dependency lock hashes and image digests, registry authentication, remote artifact storage, a Terraform remote backend per run, a live janitor with permission boundaries, an ownership allowlist for cleanup, metrics/traces and contract tests.

## AI assistance
- **Tools**: ChatGPT produced the initial implementation; Claude Code performed the improvement and optimisation passes and the code review; the slide deck (`docs/RMS_Architecture.pdf`) was generated with Gemini Notebook; the engineering book is AI-generated study material supplied by the candidate.
- **Requests (translated where originally in Hebrew)**: "I received a home assignment. Study it, explain what needs to be done. I want to build it with .apm, a skill and code." / "Add Allure report version 3 and a workflow summary with status and test results." / "Go over the project and make improvements." / "Go over the repo and optimize it, remove dead code and duplicate code, check against the attached requirements."
- **Agent configuration**: `.apm/agents/code-reviewer.agent.md` with `apm.yml` (development-time only; not a runtime dependency). Agents may read CI results but never trigger, re-run or cancel Jenkins or GitHub Actions. The APM CLI (`apm install`, `apm compile`, `apm audit`) was not executed.
- **How AI output was validated**: every change runs the offline suite and gate locally; CI reruns the offline suite, Terraform validation and the full containerised run on each push; failure paths (forced gate failure, blocked network, reused artifact directory) were exercised deliberately and their evidence kept; review findings were checked against the code before being fixed. The candidate reviews each change and must be able to explain and modify it.

## Sources
- https://rickandmortyapi.com/documentation
- https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/container_group
- https://googlechromelabs.github.io/chrome-for-testing/
- https://allurereport.org/docs/
