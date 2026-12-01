# BriefCam RMS | From Code to Cloud

[![RMS automation](https://github.com/guybitan100/briefcam-rms-home-test/actions/workflows/automation.yml/badge.svg)](https://github.com/guybitan100/briefcam-rms-home-test/actions/workflows/automation.yml)

**Automation infrastructure, DevOps and operational reliability: one small, maintainable, end-to-end solution for the BriefCam RMS home assignment.**

The assignment uses the public Rick and Morty API as a stand-in for a product environment. It tests application automation, release infrastructure and operational ownership, not BriefCam product access or video analytics. The design goal is the smallest reliable solution that a teammate can take over: clear module boundaries, deterministic tests, fail-closed release gates and honest evidence.

| At a glance | |
|---|---|
| Language and tests | Python 3.12, Pytest, Selenium 4 + Chrome |
| Test suite | 79 tests: 75 offline (deterministic) + 4 live/UI |
| Runtime | Docker (headless Chrome, Allure 3 reporting), artifacts on a host mount |
| CI | GitHub Actions and Jenkins, sharing one container contract |
| Cloud | Azure Container Instance via Terraform (`fmt`/`validate` in CI, not deployed) |
| Operations | TTL cleanup CLI (dry-run by default, simulated deletion) |

## Documentation
| Document | Content |
|---|---|
| [`docs/RMS_Engineering_Masterbook.pdf`](docs/RMS_Engineering_Masterbook.pdf) | 22-chapter engineering book: assignment, architecture, each component, CI/CD, cloud, reliability, AI governance |
| [`docs/RMS_Architecture.pdf`](docs/RMS_Architecture.pdf) | 30-slide architecture deck for the technical interview |

Both documents were prepared from an earlier snapshot and also describe proposed, unimplemented designs. This README describes only what is in the code; where they differ, the code is authoritative.

## Assignment scope
| # | Task | Implementation |
|---|---|---|
| A1 | API pagination, random eligible episode, two characters, object model, report, location comparison | `rms/api.py`, `rms/models.py`, `rms/main.py` |
| A2 | Deterministic positive/negative API tests and location tests, with fixtures | `tests/`, `pytest.ini` |
| A3 | Selenium + Chrome image validation and `NAME-ID-TIMESTAMP.png` screenshot | `rms/image_page.py`, `tests/test_live.py` |
| B4 | Docker image, headless execution, env configuration, artifacts outside the container | `Dockerfile`, `run.sh` |
| B5 | CI with validation, build/tag, execution, quality gate, publishing and cleanup | `.github/workflows/automation.yml`, `Jenkinsfile`, `rms/gate.py`, `rms/summary.py` |
| B6 | Minimal Azure Terraform: resource group, compute, naming, five tags | `infra/` |
| B7 | Safe TTL cleanup CLI | `rms/cleanup.py`, `infra/resources.example.json` |
| B8 | Investigation of the 20% intermittent nightly failure | Written answer: Masterbook chapters 18-19 (no code) |

## Architecture
```mermaid
flowchart LR
  A[Commit<br/>Git SHA] --> B[Validate<br/>offline tests + Terraform]
  B --> C[Build<br/>revision-tagged image]
  C --> D[Execute<br/>app + Pytest]
  D --> E[Gate<br/>JUnit + summary]
  E --> F[Publish<br/>reports, logs, screenshots]
  F --> G[Clean up<br/>run-specific resources]
```

**Separation of concerns**

| Layer | Responsibility | Files |
|---|---|---|
| Application | HTTP transport and retries; domain model; orchestration and configuration | `rms/api.py`, `rms/models.py`, `rms/main.py` |
| Testing | Fixtures, assertions, browser Page Object | `tests/`, `rms/image_page.py` |
| Release | Runtime, gate, reporting, CI orchestration | `Dockerfile`, `run.sh`, `rms/gate.py`, `rms/summary.py`, CI definitions |
| Infrastructure and operations | Azure resources and tags; TTL cleanup | `infra/`, `rms/cleanup.py` |

APM agent configuration (`.apm/`, `apm.yml`) guides development only and is never a runtime dependency.

## How it works
**Application.** The client starts at `/episode` and follows `info.next` until it is empty, rejecting repeated links, unexpected hosts and malformed payloads. It keeps episodes with at least 30 distinct characters (configurable), picks one at random, samples two distinct IDs and fetches both in **one batched request**, so a run needs P episode pages + 1 character request. Characters are immutable, validated objects. Location comparison prefers canonical location URLs and never treats `unknown` as a match. Results go to `characters_introduction.txt`.

**Testing.** Randomness never decides a test result:

| Selection | Scope |
|---|---|
| `-m "not live and not ui"` | 75 offline tests: mocks, loopback HTTP servers, gate, summary and cleanup edge cases |
| `-m "live and not ui"` | Positive (fixed ID 1) and nonexistent-character (404) checks against the public API |
| `-m ui` | Real Chrome: a local loopback image and a live character image |

**Browser validation.** The Page Object waits explicitly for a visible `img` whose `complete` flag is set and whose natural width and height are positive. This proves the image loaded, not just that navigation succeeded. A successful load produces an element screenshot. A failure attempts a best-effort screenshot that can never mask the original error. The browser is always released by fixture teardown.

**Runtime and artifact contract.** `run.sh` refuses a reused output directory, so first-attempt evidence is never overwritten. It then runs the application, runs Pytest, applies the gate, generates Allure 3 and writes the workflow summary. Each run directory contains `junit.xml`, `allure-results/`, `allure-report/`, `workflow-summary.md|json`, logs and `screenshots/`.

## Quality gate and status model
Allure presents evidence; it does not decide releases. `rms.gate` makes the decision from JUnit and exit codes. It fails when fewer tests run than expected (79 full / 75 offline), when failures exceed `MAX_FAILURES` (default 0), on any test error, on a pytest crash or collection error, on a missing or malformed report, or when the exit code and the report disagree. `rms.summary` reuses the same rule, so the build status and the published summary can never disagree.

| Status | Meaning |
|---|---|
| **PASSED** | Full run: application, gate and report all succeeded with zero failures |
| **CONDITIONAL** | Offline-only or tolerated failures; never release approval |
| **FAILED** | Application, gate, reporting or evidence failure |

## CI/CD
Both pipelines check out a known commit, build an image tagged with the revision and run ID, execute the container, publish evidence and remove only their own Docker resources, including after failures.

- **GitHub Actions:** a fast `checks` job (offline suite and gate, `terraform fmt`/`init`/`validate`) gates the `automation` job (full containerised run). The summary goes to the job page, `artifacts/` is uploaded on every outcome, and permissions are read-only.
- **Jenkins:** validated parameters (offline mode, allowed failures, seed), archiving before JUnit publication, the build description taken from the workflow summary, and conditional runs marked unstable.

## Azure (Terraform)
`infra/` defines a resource group and a Linux Azure Container Instance with a configurable environment name (`rg-<name>`). The container gets 2 vCPU and 4 GB, restart policy `Never`, no public IP, and the run's revision, run ID, seed and failure threshold as environment variables. Both resources carry the five tags `owner`, `purpose`, `creation_time`, `ttl_hours` and `pipeline_run_id`, which are the same contract `rms.cleanup` reads; inputs are validated (UTC timestamp, positive whole-number TTL, nonblank owner and run ID). The Terraform has not been deployed.

Answers the assignment asks for:
- **Why ACI:** a one-shot container needs no VM to patch and no cluster to run.
- **Independent environments:** a unique environment name per pipeline run gives each run its own resource group.
- **Shared state:** an Azure Blob backend with one state key per run and blob-lease locking. No backend is configured in this repository.
- **Removal:** `terraform destroy` with the same state and variables after collecting artifacts. TTL tags are metadata, and `rms.cleanup` reports what has expired.

## Operations: TTL cleanup
`rms.cleanup` evaluates a JSON inventory against a UTC clock and classifies each resource as **expired**, **active**, **protected** or **invalid**. Only resources tagged `purpose=briefcam-rms-test`, with an owner, a run ID, a timezone-aware creation time and a whole-number TTL, can ever be candidates. Anything else is protected or invalid. The CLI is a dry-run by default; `--apply` only simulates deletion and never modifies the file or contacts Azure. Exit codes: `0` valid, `2` bad input, `3` invalid records found.

## Quick start
```sh
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
npm install -g allure@3.17.0                              # Allure Report 3 CLI (Node.js 22)

OFFLINE=true ARTIFACT_DIR=artifacts/offline ./run.sh      # deterministic checks (CONDITIONAL)
ARTIFACT_DIR=artifacts/full ./run.sh                      # full run: app + API + Chrome

docker build -t briefcam-rms:local .                      # use --platform linux/amd64 on Apple Silicon if needed
mkdir -p artifacts/d1 && chmod 777 artifacts/d1           # container runs as UID 10001
docker run --rm --shm-size=1g -v "$PWD/artifacts/d1:/artifacts" briefcam-rms:local

python -m rms.cleanup infra/resources.example.json --now 2026-11-30T12:00:00Z [--apply]
terraform -chdir=infra fmt -check && terraform -chdir=infra init -backend=false && terraform -chdir=infra validate
```

**Configuration** (environment variables): `API_BASE_URL`, `API_TIMEOUT` (15), `MIN_CHARACTERS` (30), `RANDOM_SEED`, `UI_CHARACTER_ID` (1), `HEADLESS` (true), `ARTIFACT_DIR`, `OFFLINE` (false), `MAX_FAILURES` (0), `MIN_TESTS` (79/75), `ALLURE_ENABLED` (true), `CHROME_BINARY`, `CHROMEDRIVER`, `CHROME_NO_SANDBOX`, `SOURCE_REVISION`, `PIPELINE_RUN_ID`. Invalid values fail fast with a clear message.

## Key decisions and trade-offs
| Decision | Why | Trade-off |
|---|---|---|
| `requests` + dataclasses | Small dependency surface, explicit boundaries | Manual payload validation |
| Fixed live IDs + seedable selection | Reproducible tests, independent of random choice | Still depends on the public API |
| One batched character request | Fewer API calls; response order handled explicitly | Validation of returned IDs is required |
| Independent JUnit gate | Release decision cannot be hidden by reporting | Minimum counts must be updated with the suite |
| ACI, not AKS or a VM | One-shot workload with no cluster or OS to operate | Artifacts are not persisted outside the container |
| Simulated TTL deletion | Safe and sufficient for the brief | Does not reclaim real resources |

## Evidence status
| Delivered and validated | Still open |
|---|---|
| Every push runs both CI jobs green on GitHub. A full run passes only when the application, at least 79 tests (live API and Chrome included) and the Allure report all succeed. Terraform `fmt`/`init`/`validate` passes in CI. Failure paths were exercised deliberately: forced gate failure, blocked network, reused directory, invalid thresholds. | No example reports or screenshots are committed; each CI run publishes them as the `rms-results-*` artifact (kept 14 days). Jenkins (including cancellation cleanup), the APM CLI and any Azure deployment have not been executed. |

## Known limitations and future improvements
- **Limitations:**
  - Public API availability and schema are external dependencies.
  - The UI test uses a fixed character for determinism.
  - Redirects are not re-checked against the API origin, and image URLs are not allowlisted.
  - Base images are not digest-pinned, and the container disables the Chrome sandbox.
  - The cloud example keeps no remote artifacts.
- **Future improvements:**
  - A remote Terraform state backend and remote artifact storage.
  - An origin check on redirects and an allowlist for image URLs.
  - Dependency lock hashes and digest-pinned base images.

## AI assistance
- **Tools:**
  - ChatGPT: initial implementation.
  - Claude Code: improvement, optimisation and review passes.
  - Gemini Notebook: the slide deck.
  - The engineering book is AI-generated study material supplied by the candidate.
- **Requests** (translated where originally in Hebrew):
  - "I received a home assignment. Study it, explain what needs to be done. I want to build it with .apm, a skill and code."
  - "Add Allure report version 3 and a workflow summary with status and test results."
  - "Go over the project and make improvements."
  - "Go over the repo and optimize it, remove dead code and duplicate code, check against the attached requirements."
  - "Build a high-level README based on the PDFs under docs."
- **Agent configuration:** `.apm/agents/code-reviewer.agent.md` and `apm.yml`, used at development time only. Agents may read CI results but never trigger, re-run or cancel Jenkins or GitHub Actions. The APM CLI was not executed.
- **Validation:**
  - Every change passes the offline suite and gate locally, and CI reruns the offline suite, Terraform validation and the full containerised run on each push.
  - Failure paths are exercised on purpose.
  - Review findings are checked against the code before being fixed.
  - The candidate reviews every change and must be able to explain and modify it in the interview.

## References
[Rick and Morty API](https://rickandmortyapi.com/documentation) · [azurerm container group](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/container_group) · [Chrome for Testing](https://googlechromelabs.github.io/chrome-for-testing/) · [Allure Report](https://allurereport.org/docs/)
