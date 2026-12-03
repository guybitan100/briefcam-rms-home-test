# Milestone RMS | From Code to Cloud

[![RMS automation](https://github.com/guybitan100/briefcam-rms-home-test/actions/workflows/automation.yml/badge.svg)](https://github.com/guybitan100/briefcam-rms-home-test/actions/workflows/automation.yml)

**Automation infrastructure, DevOps and operational reliability: one small, maintainable, end-to-end solution for the Milestone RMS home assignment.**

The assignment uses the public Rick and Morty API as a stand-in for a product environment. It tests application automation, release infrastructure and operational ownership, not Milestone product access or video analytics. The design goal is the smallest reliable solution that a teammate can take over: clear module boundaries, deterministic tests, fail-closed release gates, supply-chain controls and honest evidence.

| At a glance | |
|---|---|
| Language and tests | Python 3.12, Pytest, Selenium 4 + Chrome |
| Test suite | 86 tests: 82 offline (deterministic) + 4 live/UI; 6 Terraform tests (mocked provider) |
| Runtime | Docker (headless Chrome, Allure 3 reporting), artifacts on a host mount or an Azure Files share |
| CI/CD | GitHub Actions: checks → image (GHCR, SBOM, scan) → run by digest → optional Azure run. Jenkins with the same container contract |
| Cloud | Terraform: resource group, Azure Container Instance, artifact storage, remote state; deploy/collect/destroy job via OIDC |
| Security | Hash-locked dependencies, digest-pinned images, SHA-pinned actions, pip-audit, Trivy (IaC + image), SBOM, no stored cloud secrets, Dependabot |
| Operations | TTL cleanup CLI (dry-run by default); flakiness/reliability report (`rms.flaky`) and the B8 investigation |

## Assignment scope
| # | Task | Implementation |
|---|---|---|
| A1 | API pagination, random eligible episode, two characters, object model, report, location comparison | `rms/api.py`, `rms/models.py`, `rms/main.py` |
| A2 | Deterministic positive/negative API tests and location tests, with fixtures | `tests/`, `pytest.ini` |
| A3 | Selenium + Chrome image validation and `NAME-ID-TIMESTAMP.png` screenshot | `rms/image_page.py`, `tests/test_live.py` |
| B4 | Docker image, headless execution, env configuration, artifacts outside the container | `Dockerfile`, `run.sh` |
| B5 | CI with validation, build/tag, execution, quality gate, publishing, cleanup, credentials | `.github/workflows/automation.yml`, `Jenkinsfile`, `rms/gate.py`, `rms/summary.py` |
| B6 | Azure Terraform: resource group, compute, naming, five tags, state, removal | `infra/` (+ `infra/tests/`), `azure` job in the workflow |
| B7 | Safe TTL cleanup CLI | `rms/cleanup.py`, `infra/resources.example.json` |
| B8 | Investigation of the 20% intermittent nightly failure | [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md), `rms/flaky.py`, `.github/workflows/reliability.yml` |
| Deliverable | Example reports, screenshots and logs | `rms-results-*` artifact of every CI run; [`examples/`](examples/) |

## Architecture
```mermaid
flowchart LR
  A[Commit<br/>Git SHA] --> B[Checks<br/>lint, audit, offline tests,<br/>Terraform validate+test, IaC scan]
  B --> C[Image<br/>build, push to GHCR,<br/>SBOM, CVE scan]
  C -->|digest| D[Run on runner<br/>app + Pytest + gate]
  C -->|digest| E[Run in Azure<br/>OIDC, terraform apply,<br/>ACI + Azure Files]
  D --> F[Publish<br/>reports, logs, screenshots]
  E --> G[Collect evidence,<br/>terraform destroy]
  F --> H[Reliability report<br/>across runs]
```

The image is built once per commit and addressed by **digest** afterwards, so the scanned image, the image tested on the runner and the image run in Azure are the same bytes. Every run is traceable to its commit (`SOURCE_REVISION`, OCI revision label), its pipeline run (`PIPELINE_RUN_ID`) and its seed.

**Separation of concerns**

| Layer | Responsibility | Files |
|---|---|---|
| Application | HTTP transport and retries; domain model; orchestration and configuration | `rms/api.py`, `rms/models.py`, `rms/main.py` |
| Testing | Fixtures, assertions, browser Page Object | `tests/`, `rms/image_page.py` |
| Release | Runtime, gate, reporting, CI orchestration | `Dockerfile`, `run.sh`, `rms/gate.py`, `rms/summary.py`, CI definitions |
| Infrastructure and operations | Azure resources and tags; TTL cleanup; reliability reporting | `infra/`, `rms/cleanup.py`, `rms/flaky.py` |

APM agent configuration (`.apm/`, `apm.yml`) guides development only and is never a runtime dependency.

## How it works
**Application.** The client starts at `/episode` and follows `info.next` until it is empty, rejecting repeated links, unexpected hosts and malformed payloads. It keeps episodes with at least 30 distinct characters (configurable), picks one at random, samples two distinct IDs and fetches both in **one batched request**, so a run needs P episode pages + 1 character request. Characters are immutable, validated objects. Location comparison prefers canonical location URLs and never treats `unknown` as a match. Results go to `characters_introduction.txt`.

**Testing.** Randomness never decides a test result:

| Selection | Scope |
|---|---|
| `-m "not live and not ui"` | 82 offline tests: mocks, loopback HTTP servers, gate, summary, cleanup and flakiness-analysis edge cases |
| `-m "live and not ui"` | Positive (fixed ID 1) and nonexistent-character (404) checks against the public API |
| `-m ui` | Real Chrome: a local loopback image and a live character image |

**Browser validation.** The Page Object waits explicitly for a visible `img` whose `complete` flag is set and whose natural width and height are positive. This proves the image loaded, not just that navigation succeeded. A successful load produces an element screenshot. A failure attempts a best-effort screenshot that can never mask the original error. The browser is always released by fixture teardown.

**Runtime and artifact contract.** `run.sh` refuses a reused output directory, so first-attempt evidence is never overwritten. It then runs the application, runs Pytest, applies the gate, generates Allure 3 and writes the workflow summary. Each run directory contains `junit.xml`, `allure-results/`, `allure-report/`, `workflow-summary.md|json`, logs and `screenshots/`. CI publishes this directory as the `rms-results-<run id>-<attempt>` artifact on every outcome.

## Quality gate and status model
Allure presents evidence; it does not decide releases. `rms.gate` makes the decision from JUnit and exit codes. It fails when fewer tests run than expected (86 full / 82 offline), when failures exceed `MAX_FAILURES` (default 0), on any test error, on a pytest crash or collection error, on a missing or malformed report, or when the exit code and the report disagree. `rms.summary` reuses the same rule, so the build status and the published summary can never disagree.

| Status | Meaning |
|---|---|
| **PASSED** | Full run: application, gate and report all succeeded with zero failures |
| **CONDITIONAL** | Offline-only or tolerated failures; never release approval |
| **FAILED** | Application, gate, reporting or evidence failure |

## CI/CD
### GitHub Actions ([`automation.yml`](.github/workflows/automation.yml))
| Job | What it does | Fails the build when |
|---|---|---|
| `checks` | `ruff`, `pip-audit` on the hash-locked dependencies, offline suite + gate, `terraform fmt`/`validate`/**`test`**, Trivy misconfiguration scan of `infra/` and the Dockerfile | Lint error, known-vulnerable dependency, gate failure, invalid or failing Terraform, HIGH/CRITICAL misconfiguration |
| `image` | Builds once, pushes `ghcr.io/<owner>/milestone-rms:<sha>` with provenance and SBOM attestations, exports a CycloneDX SBOM, scans the pushed digest | Build failure, fixable CRITICAL CVE |
| `automation` | Pulls **the scanned digest**, runs the full suite and gate, writes the job summary, uploads `artifacts/` on every outcome, removes its container and image | Application, gate or report failure |
| `azure` | Optional, see below: the same digest in a temporary Azure environment | Container exit code ≠ 0 |

Parameters (`workflow_dispatch`): offline mode, allowed failures, seed, Azure run. Permissions are least privilege per job (`contents: read` by default; `packages: write` only to push; `id-token: write` only for Azure). Every third-party action is pinned to a commit SHA. Cleanup runs with `if: always()`, which also covers failure and cancellation.

[`reliability.yml`](.github/workflows/reliability.yml) downloads the JUnit evidence of the last N automation runs and runs `rms.flaky` over it (B8). It reads existing results only.

### Jenkins ([`Jenkinsfile`](Jenkinsfile))
Validated parameters (offline mode, allowed failures, seed, optional image push), a revision-and-build-tagged image, a Trivy scan stage, execution with the gate, archiving before JUnit publication, the build description taken from the workflow summary, conditional runs marked unstable, and cleanup in `post { always }`. Registry credentials come from the Jenkins credential store (`withCredentials`, masked, passed via stdin, logged out afterwards).

## Azure (Terraform)
`infra/` defines, per environment name:
- `rg-<name>`: resource group;
- an **Azure Container Instance**: Linux, 2 vCPU / 4 GB, restart policy `Never`, no public IP, run revision, run ID, seed and failure threshold as environment variables, optional private-registry credential;
- a **storage account + Azure Files share** mounted at `/artifacts`, so reports, logs and screenshots outlive the container (TLS 1.2, HTTPS only, no public blobs);
- an `azurerm` **remote backend** (partial configuration supplied at `init`).

All resources carry the five tags `owner`, `purpose`, `creation_time`, `ttl_hours`, `pipeline_run_id`, which are the contract `rms.cleanup` reads. Inputs are validated (name format, UTC timestamp, positive whole-number TTL, nonblank owner and run ID). [`infra/tests/plan.tftest.hcl`](infra/tests/plan.tftest.hcl) proves the tag contract, naming, isolation, hardening, credential wiring and input rejection with a **mocked provider: no Azure account needed**, on every push.

Answers the assignment asks for:
- **Why ACI:** a one-shot container needs no VM to patch and no cluster to run; billing is per second of execution.
- **Independent environments:** each pipeline run gets its own environment name (`rms-<run id>-<attempt>`), so its own resource group, storage and **its own state key**. Runs never share or lock each other's state.
- **Shared state:** an Azure Blob backend (`key=rms/<env>.tfstate`) with blob-lease locking, accessed with Entra ID (`use_azuread_auth`), so no storage key is needed for state.
- **Removal:** the `azure` job runs `terraform destroy` with the same state and variables in an `if: always()` step, after collecting evidence, including on failure or cancellation. The TTL tags plus `rms.cleanup` are the safety net for anything a crashed runner leaves behind.

### Azure end to end (the `azure` job)
`OIDC login → terraform init (per-run state) → apply (image by digest) → wait for the container to terminate → collect container logs and the Azure Files share → upload as rms-azure-* → terraform destroy → gate on the container exit code`.

There are no stored cloud secrets: Azure trusts the workflow through **OIDC federation**, and ACI pulls the private GHCR image with the job's short-lived `GITHUB_TOKEN`. The job is **off by default**. To enable it (one-time, with an Azure subscription, including the free tier):
1. Create an app registration or user-assigned identity with a federated credential for `repo:<owner>/<repo>:environment:azure-test`, with *Contributor* on a test subscription or resource group and *Storage Blob Data Contributor* on the state container.
2. Create a storage account and container for state.
3. In GitHub, create the `azure-test` environment (optionally with required reviewers) and set the repository variables `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `TFSTATE_RESOURCE_GROUP`, `TFSTATE_STORAGE_ACCOUNT`, `TFSTATE_CONTAINER` and `AZURE_DEPLOY=true`.

## Security
| Control | Where |
|---|---|
| Dependencies hash-locked (`requirements.in` → `requirements.txt`), installed with `--require-hashes` | `Dockerfile`, CI |
| Known-vulnerability audit of dependencies (`pip-audit`); it found and drove the upgrade of `requests` and `pytest` | `checks` job |
| Base images pinned by digest; actions pinned by commit SHA; Dependabot keeps all four ecosystems current | `Dockerfile`, workflows, `.github/dependabot.yml` |
| Image CVE scan (fails on fixable CRITICAL), CycloneDX SBOM, provenance attestation. Its first CI run caught CVE-2026-137199 (`cross-spawn` bundled with npm); the runtime image now carries only the Allure CLI, not npm or corepack | `image` job, Jenkins scan stage, `Dockerfile` |
| IaC and Dockerfile misconfiguration scan; one accepted risk documented inline (AZU-0012) | `checks` job, `infra/main.tf` |
| No long-lived cloud credentials: OIDC to Azure, `GITHUB_TOKEN` for GHCR, Jenkins credential store for Jenkins | `azure` job, `Jenkinsfile` |
| Least-privilege job permissions; `azure-test` environment for approvals | workflows |
| Container runs as UID 10001, no public IP in Azure, private registry | `Dockerfile`, `infra/` |
| API client refuses cross-origin pagination links; bounded retries for idempotent GETs only | `rms/api.py` |

## Operations
**TTL cleanup.** `rms.cleanup` evaluates a JSON inventory against a UTC clock and classifies each resource as **expired**, **active**, **protected** or **invalid**. Only resources tagged `purpose=milestone-rms-test`, with an owner, a run ID, a timezone-aware creation time and a whole-number TTL, can ever be candidates. Anything else is protected or invalid. The CLI is a dry-run by default; `--apply` only simulates deletion and never modifies the file or contacts Azure. Exit codes: `0` valid, `2` bad input, `3` invalid records found ([example](examples/cleanup-report.txt)).

**Reliability (B8).** `rms.flaky` reads the JUnit files of many runs and reports the red-run rate, flaky tests (passed and failed across runs), consistently failing tests and **normalised failure signatures**, so one infrastructure cause behind many *different* failing tests shows up as one group. Exit `1` when the red-run rate exceeds `--max-run-failure-rate` or a test fails consistently: that is the alert. The full written investigation, metrics, alerts and improvement plan are in [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md).

## Quick start
```sh
python3.12 -m venv .venv && source .venv/bin/activate
pip install --require-hashes -r requirements.txt
npm install -g allure@3.17.0                              # Allure Report 3 CLI (Node.js 22)

OFFLINE=true ARTIFACT_DIR=artifacts/offline ./run.sh      # deterministic checks (CONDITIONAL)
ARTIFACT_DIR=artifacts/full ./run.sh                      # full run: app + API + Chrome

docker build -t milestone-rms:local .                      # use --platform linux/amd64 on Apple Silicon if needed
mkdir -p artifacts/d1 && chmod 777 artifacts/d1           # container runs as UID 10001
docker run --rm --shm-size=1g -v "$PWD/artifacts/d1:/artifacts" milestone-rms:local

python -m rms.cleanup infra/resources.example.json --now 2026-11-30T12:00:00Z [--apply]
python -m rms.flaky artifacts/*/junit.xml --max-run-failure-rate 0.05

terraform -chdir=infra fmt -check -recursive
terraform -chdir=infra init -backend=false && terraform -chdir=infra validate && terraform -chdir=infra test
```

**Configuration** (environment variables): `API_BASE_URL`, `API_TIMEOUT` (15), `MIN_CHARACTERS` (30), `RANDOM_SEED`, `UI_CHARACTER_ID` (1), `HEADLESS` (true), `ARTIFACT_DIR`, `OFFLINE` (false), `MAX_FAILURES` (0), `MIN_TESTS` (86/82), `ALLURE_ENABLED` (true), `CHROME_BINARY`, `CHROMEDRIVER`, `CHROME_NO_SANDBOX`, `SOURCE_REVISION`, `PIPELINE_RUN_ID`. Invalid values fail fast with a clear message.

## Key decisions and trade-offs
| Decision | Why | Trade-off |
|---|---|---|
| `requests` + dataclasses | Small dependency surface, explicit boundaries | Manual payload validation |
| Fixed live IDs + seedable selection | Reproducible tests, independent of random choice | Still depends on the public API |
| One batched character request | Fewer API calls; response order handled explicitly | Validation of returned IDs is required |
| Independent JUnit gate | Release decision cannot be hidden by reporting | Minimum counts must be updated with the suite |
| Build once, run by digest | Scanned, tested and deployed image are provably identical | Registry push needed even for PRs (fork PRs cannot push) |
| ACI, not AKS or a VM | One-shot workload with no cluster or OS to operate | Cold start; Azure Files mount needs a storage key |
| Per-run state key | Runs are fully independent; destroy can never touch another run | Many small state blobs; lifecycle rule needed to expire them |
| `terraform test` with a mocked provider | Infra logic is tested on every push without a subscription | Proves configuration, not Azure behaviour |
| Simulated TTL deletion | Safe and sufficient for the brief | Does not reclaim real resources |

## Evidence status
| Verified | Not yet executed |
|---|---|
| **GitHub Actions:** `checks`, `image` and `automation` green on `main` ([run 47114606296](https://github.com/guybitan100/briefcam-rms-home-test/actions/runs/47114606296)): lint, dependency audit, offline suite, Terraform validate/test, IaC scan, Docker build, push to GHCR, SBOM, image scan, full containerised run by digest with results published as `rms-results-*`. The image scan gate was proven on a real finding (the previous run failed on a CRITICAL CVE until the fix). **Locally** (Python 3.12, macOS): full suite **86/86 with live API, Chrome and Allure 3 → PASSED**; `terraform test` **6/6** (and a deliberately broken tag contract fails the test). | The `azure` job (needs an Azure subscription and the variables above); `reliability.yml` (manual workflow, not yet dispatched); Jenkins. |

## Known limitations and future improvements
- **Limitations:**
  - Public API availability and schema are external dependencies.
  - The UI test uses a fixed character for determinism.
  - The Chrome sandbox is disabled in the container (ACI grants no user namespaces); compensated by a non-root user and no inbound network.
  - The artifact storage account is reachable over its public endpoint (accepted risk AZU-0012, lifetime of one run).
  - GHCR images accumulate per commit; a retention policy is not automated.
  - Fork pull requests cannot push to GHCR, so their image job fails.
- **Future improvements:**
  - VNet-integrated ACI with a storage private endpoint.
  - Signed images (cosign) verified before deploy.
  - Scheduled nightly run plus scheduled reliability report feeding a dashboard (Azure Monitor workbook or Grafana).
  - Real TTL deletion through the Azure Resource Graph and `az resource delete`, behind the same dry-run/`--apply` contract.

## AI assistance
- **Tools:**
  - ChatGPT: initial implementation.
  - Claude Code: improvement, optimisation, review and hardening passes.
- **Requests** (translated where originally in Hebrew):
  - "I received a home assignment. Study it, explain what needs to be done. I want to build it with .apm, a skill and code."
  - "Add Allure report version 3 and a workflow summary with status and test results."
  - "Go over the project and make improvements."
  - "Go over the repo and optimize it, remove dead code and duplicate code, check against the attached requirements."
  - "Build a high-level README based on the PDFs under docs."
  - "Close the gaps against the assignment: end-to-end cloud and CI/CD integration, security and maintainability, and the B8 troubleshooting answer, without an Azure account."
  - "The image job failed" (fixed by removing npm from the runtime image after the scan flagged it).
- **Agent configuration:** `.apm/agents/code-reviewer.agent.md` and `apm.yml`, used at development time only. Agents may read CI results but never trigger, re-run or cancel Jenkins or GitHub Actions. The APM CLI was not executed.
- **Validation:**
  - Every change passes the offline suite and gate locally; the last pass also ran the full live/Chrome/Allure suite, `terraform test`, Trivy and `pip-audit` locally.
  - Tools are checked against real and deliberate failures (a broken tag contract, known-vulnerable dependencies, a CRITICAL image CVE).
  - CI results are read after each push; fixes are made locally and pushed by the candidate.
  - Review findings are checked against the code before being fixed.
  - The candidate reviews every change and must be able to explain and modify it in the interview.

## References
[Rick and Morty API](https://rickandmortyapi.com/documentation) · [azurerm container group](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/container_group) · [Terraform test & mocks](https://developer.hashicorp.com/terraform/language/tests/mocking) · [GitHub OIDC with Azure](https://docs.github.com/en/actions/security-for-github-actions/security-hardening-your-deployments/configuring-openid-connect-in-azure) · [Chrome for Testing](https://googlechromelabs.github.io/chrome-for-testing/) · [Allure Report](https://allurereport.org/docs/) · [Trivy](https://trivy.dev/)
