# Architecture guide - companion to the slide deck

`BriefCam_Automation_Architecture_Guide.pdf` (30 slides) is a visual presentation of the system's architecture, made for the technical interview ("Senior Engineering Defense"). The slides were generated with Gemini Notebook (see `docs/ai-usage.md`).

This file has two parts: an index that maps every slide to the code that implements it, and a list of places where the slides differ from the repository. **When they differ, the code, README and `docs/*.md` are correct.** The slides are illustrative and include some target-state ideas that are not implemented.

## Slide index

| # | Slide | Implemented in |
|---|---|---|
| 1 | Cover - Infrastructure Architecture | - |
| 2 | Mission, constraints (Python, 3 h, 48 h, zero cloud budget), deliverables map | `docs/requirements.md` |
| 3 | High-level E2E architecture: commit -> CI -> build -> test -> gate -> delivery -> execute -> teardown | `Jenkinsfile`, `.github/workflows/automation.yml`, `infra/` |
| 4 | Pipeline topography: local dev / CI runner / cloud delivery | Same as 3; cloud column is a proposal (see differences) |
| 5 | Separation of concerns: code / tests / infrastructure | `rms/`, `tests/`, `infra/` + `Dockerfile` + CI |
| 6 | File tree blueprint | Repository root (see differences) |
| 7 | REST API ingestion: follow `info.next` until exhausted | `rms/api.py` `episodes()` (with cycle and origin protection) |
| 8 | Filter >= 30 characters, random episode, sample 2, one batch GET | `rms/main.py` `select_pair()`, `rms/api.py` `characters()` |
| 9 | Immutable data model (`frozen=True`) | `rms/models.py` `Character` |
| 10 | Unknown location is not a match; compare by URL before name | `rms/models.py` `same_location()` |
| 11 | Multi-tier test strategy (unit / API / UI) | `tests/`, markers in `pytest.ini` |
| 12 | State injection via fixtures, fixed data, no random oracles | `tests/conftest.py`, `tests/test_workflow.py` (loopback server, fixed seed) |
| 13 | Selenium 4 sequence (bindings -> ChromeDriver -> headless Chrome) | `tests/conftest.py` `browser`, `rms/image_page.py` |
| 14 | Image validation: `complete` + `naturalWidth/Height > 0` + displayed; `NAME-ID-TIMESTAMP.png` | `rms/image_page.py`, `tests/test_image_page.py` |
| 15 | Docker reproducible runtime layers; Chrome/driver match architecture | `Dockerfile` (pinned Chrome for Testing per `TARGETARCH`) |
| 16 | Container execution: env inputs, `--shm-size=1g`, bind-mount outputs | `Dockerfile`, `README.md` Docker section, `run.sh` |
| 17 | CI orchestration boundary; `if: always()` artifact collection | `.github/workflows/automation.yml`, `Jenkinsfile` `post { always }` |
| 18 | Strict quality gate: never swallow an exit code to produce a report | `rms/gate.py`, `rms/summary.py`, final line of `run.sh` |
| 19 | Immutable artifacts: deploy by digest, never `latest` | Revision-tagged image in CI; `var.image` asks for a digest |
| 20 | Ephemeral ACI lifecycle: provision -> run -> output -> destroy | `infra/main.tf` (ACI, restart `Never`, no public IP) |
| 21 | Terraform with remote locked state, unique key per run | `README.md` Azure section (described, not configured) |
| 22 | Security: OIDC -> Entra ID -> Terraform -> ACI -> managed identity -> Blob | Proposal only |
| 23 | TTL cleanup tool loop | `rms/cleanup.py` |
| 24 | Cleanup safety: dry-run default, explicit `--apply`, protect shared resources | `rms/cleanup.py`, `tests/test_cleanup.py` |
| 25 | SRE scenario: the 20% nightly failure | `docs/troubleshooting.md` |
| 26 | Fault classification and reliability KPIs | `docs/troubleshooting.md` |
| 27-28 | AWS portability (ECR / Fargate / S3 / IAM / CloudWatch) | Discussion only; nothing in the repository |
| 29 | AI-assisted governance, 8-step verification plan | `.apm/`, `AGENTS.md`, `docs/ai-usage.md`, `docs/validation.md` |
| 30 | Synthesis | - |

## Where the slides differ from the repository

Know these before the interview. The interviewer can see the code.

| Slide | Slide says | Repository actually does |
|---|---|---|
| 6 | `tests/unit/`, `tests/api/`, `tests/ui/`; `infra/azure/providers.tf` | Flat `tests/` split by **markers**; `infra/main.tf` + `infra/variables.tf` (provider block is in `main.tf`) |
| 6 | Only `api.py` and `image_page.py` under `rms/` | Also `models.py`, `main.py`, `gate.py`, `summary.py`, `cleanup.py` |
| 11, 13 | Markers `@pytest.mark.unit`, `api`, `ui` | Markers are `live` (needs public network) and `ui` (needs Chrome). Unmarked = offline. Offline mode runs `not live and not ui`. `--strict-markers` rejects `unit`/`api` |
| 11 | UI tests need the live app | `test_image_page_local` drives Chrome against a loopback server with no public network; only `test_character_image` is live |
| 16 | `RUN_ID=12345`; mount `$PWD/artifacts:/app/artifacts` | Variables are `PIPELINE_RUN_ID` and `SOURCE_REVISION`; container writes to **`/artifacts`** (`ARTIFACT_DIR=/artifacts`) |
| 18 | Hard block on "missing screenshots on failure" | Failure screenshot is **best effort** (it must not replace the original exception). The gate is JUnit-based: errors, exit code, minimum executed tests, allowed failures; reporting failure fails the workflow |
| 3, 4, 19 | Push to ACR by digest, then Terraform apply | No registry is provisioned and nothing is pushed or applied. CI tags the image `<sha>-<build>` / `<run_id>` and removes it after the run |
| 4, 20, 22 | Artifacts exported to Blob Storage, logs to Azure Monitor, managed identity, OIDC | **Not implemented.** Listed as future work in `README.md`. In ACI, artifacts live only in the container until removal |
| 21 | Remote state locked in Blob, key per run | Recommended in `README.md`; the configuration has no backend and is validated with `init -backend=false` |
| 23 | Tags `created_at`, `ttl_hours`; actions Keep / Dry-Run / Delete | Tags are `creation_time`, `ttl_hours`, `purpose`, `owner`, `pipeline_run_id`. Statuses EXPIRED / ACTIVE / PROTECTED / INVALID; `--apply` only **simulates** deletion |
| 24 | "Deleting resource group via --apply" | Prints `SIMULATED_DELETE`; never contacts Azure or modifies the inventory |
| 26 | Alert: infrastructure failure rate > 5% over 7 days | `docs/troubleshooting.md` defines: first-attempt failure > 10% over the last 20 comparable runs, and runner memory > 90% for 10 min / OOM |
| 25 | Chart of failures at 02:00 | Illustrative only; there is no real telemetry |
| 30 | "All constraints met. Ready for production simulation." | Live API, Selenium, Docker, Jenkins, APM and Azure are **not yet validated** (`docs/validation.md`). An offline run is CONDITIONAL, not release-ready |

## Using the deck in the interview
- Present slides 3-24 as "design, then what is implemented". For slides 19-22, say clearly that they are the target state.
- If asked "where is this in the code?", use the index above.
- Fix the slides that conflict with the code (6, 11, 16, 23) before presenting, or acknowledge the difference out loud.
