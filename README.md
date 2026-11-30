# BriefCam RMS | Automation & DevOps Home Assignment

A small Python automation system for the Rick and Morty API, with test infrastructure, Docker, Jenkins, Azure IaC and operational cleanup. APM is development-time guidance only. See `docs/requirements.md` for traceability and `docs/validation.md` for actual execution evidence.

## Architecture
`rms.main` -> `RickMortyClient` (pagination + batch GET) -> `Character` models -> introduction report. Pytest runs deterministic local tests and independent live API/Chrome checks. `ImagePage` encapsulates synchronization and screenshots. `run.sh` preserves evidence and enforces `rms.gate`. Jenkins builds a revision-tagged image, runs the container, archives artifacts and cleans up. Terraform proposes a short-lived Azure Container Instance (ACI); `rms.cleanup` simulates TTL cleanup.

## Local setup
Python 3.12 recommended; install Google Chrome for the live UI test (Selenium Manager can obtain a matching driver, or set CHROME_BINARY and CHROMEDRIVER). Network access is needed for live tests.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
OFFLINE=true ./run.sh       # local deterministic checks, not release validation
./run.sh                    # full API workflow + unit/API/UI tests
python -m rms.main          # only generate introductions
python -m pytest -m live    # only live integration checks
```

Configuration: `API_BASE_URL` (default https://rickandmortyapi.com/api), `API_TIMEOUT` (15s), `MIN_CHARACTERS` (30), `RANDOM_SEED` (optional), `UI_CHARACTER_ID` (1), `HEADLESS` (true), `ARTIFACT_DIR` (artifacts), `OFFLINE` (false), `MAX_FAILURES` (0), `MIN_TESTS` (see run.sh), `CHROME_BINARY`, `CHROMEDRIVER`, `CHROME_NO_SANDBOX` (false outside Docker). Use a fresh output directory per run; a successful retry must never overwrite first-attempt evidence. Image filenames use sanitized character name, ID and UTC timestamp. Unknown location is reported separately rather than falsely claiming a match.

## Docker and Jenkins
```sh
docker build -t briefcam-rms:local .
mkdir -p artifacts && chmod 777 artifacts  # disposable local directory; container UID 10001
docker run --rm --shm-size=1g -v "$PWD/artifacts:/artifacts" briefcam-rms:local
```
For Apple Silicon, Docker BuildKit selects the matching Chrome for Testing architecture; use `--platform linux/amd64` for the Azure image. Browser and driver share a pinned version; base image and transitive packages are not digest-locked. Docker runs non-root with Chrome sandbox disabled for compatibility; use only isolated CI workers and trusted test URLs. In production prefer sandbox-capable runners, image digest and dependency lock hashes, and shared-volume UID/ACL permissions rather than mode 777.

Jenkins requires a Linux `docker` agent, Docker CLI/daemon, Git, Python 3 and JUnit plugin. Set up a Pipeline from SCM. Parameters control offline mode, allowed assertion failures and seed. Default full validation fails on any test failure, missing report, collection/runtime errors or app failure. An offline run is not a release validation. `post always` archives logs/JUnit/screenshots and removes only run-specific Docker resources; node loss can prevent cleanup, so an external janitor is recommended. No secrets needed for public API. If using private registries, use Jenkins credentials binding, not hard-coded tokens.

## Azure / Terraform
ACI is appropriate for a short-lived, one-shot container without a VM or cluster to maintain. The proposed Linux container group has no public inbound IP and restart policy Never. A unique environment name and separate resource group per pipeline run avoid collisions; use run ID in the name. Tags align exactly with cleanup CLI metadata. Creation timestamp is passed once, not recalculated by `timestamp()` on each plan. Use an accessible Linux amd64 image, preferably pinned by digest. An actual deploy is not required and was not done. No registry is provisioned. For cloud artifact durability, extend with Azure Files or Blob upload using managed identity before teardown; current cloud example retains only container-local files until removal. Local Docker/Jenkins persists artifacts by bind mount.

```sh
terraform -chdir=infra fmt -check
terraform -chdir=infra init -backend=false
terraform -chdir=infra validate
```
If authorized to deploy, configure Azure authentication and supply all variables (see `infra/example.tfvars.example`). In a shared team use an Azure Blob backend with separate keys per environment/run, Azure AD authentication, restricted RBAC, versioning and blob-lease locking. Bootstrap state storage separately; keep state outside ephemeral RG. Run `terraform destroy` in a finally/always stage using the same state key and variables after collecting artifacts. TTL is metadata, not automatic deletion; run a separate authorized janitor to cover cancellation or agent loss. Never apply/destroy as part of this submission without approval.

## Cleanup utility
```sh
python -m rms.cleanup examples/resources.json --now 2026-11-30T12:00:00Z
python -m rms.cleanup examples/resources.json --now 2026-11-30T12:00:00Z --apply
```
Dry-run is default. Only tagged `briefcam-rms-test` resources with valid ownership, UTC-convertible creation time and positive integer TTL qualify. `--apply` reports simulated deletion and never changes the JSON or Azure. Exit codes: 0 valid inventory, 2 unreadable/malformed inventory or arguments, 3 at least one invalid record (other valid candidates still reported). Expiration is inclusive at creation+TTL.

## APM / AI assistance
Install Microsoft Agent Package Manager using its official instructions, then from repo root:
```sh
apm install --target copilot,claude
apm compile
apm audit
```
The local skill is `.apm/skills/briefcam-rms/SKILL.md`; agent, instructions and prompts are included. See `docs/ai-usage.md`. APM is not required for runtime and has not been executed in this environment. Review generated changes before committing.

## Limitations and future improvements
- See validation.md: real API, Selenium, Docker, Jenkins, Terraform provider validation and APM installation require a suitable environment and remain unverified. No fabricated browser screenshots included.
- Public API availability and schema changes are external dependencies. Tests use fixed IDs and do not depend on random selection; live checks may still fail on upstream changes. Retries are bounded for idempotent GETs only.
- Production extensions: dependency lock hashes, registry authentication, remote artifact storage, run-specific state backend, stronger metadata ownership allowlist, live janitor with permission boundaries, metrics/traces and contract tests. Do not overbuild for the timebox.
- Troubleshooting scenario: `docs/troubleshooting.md`.

## Sources
- https://rickandmortyapi.com/documentation
- https://microsoft.github.io/apm/producer/create-a-package/
- https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/container_group
- https://googlechromelabs.github.io/chrome-for-testing/
