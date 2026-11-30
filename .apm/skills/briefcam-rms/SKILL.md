---
name: briefcam-rms
description: Build, review or modify the BriefCam RMS Python automation, Pytest, Selenium, Docker, Jenkins, Terraform and TTL cleanup assignment. Use when working on this repository.
---
# BriefCam RMS engineering skill

## Objective
Deliver a small maintainable end-to-end automation system within the recommended three-hour timebox. Follow the eight requirements in docs/requirements.md. Do not optimize for impressive complexity.

## Workflow
1. Read the requirement checklist and README; identify the smallest change that satisfies the task.
2. Keep HTTP transport, data models, business logic and browser concerns independent. Use batched character retrieval, bounded timeouts and GET retries. Never assume randomness is a stable test oracle.
3. Implement deterministic unit tests first. Keep public API and Chrome tests explicitly marked `live`; tests that need Chrome but no public network are marked `ui` only. Offline mode runs `not live and not ui`. When tests are added, update the minimums in run.sh. Use explicit image-load conditions and always release the browser.
4. Run `python -m compileall -q rms tests` and `OFFLINE=true ./run.sh`. Inspect JUnit, log output and exit codes. Run `./run.sh` with network/Chrome available. Never mark skipped or unexecuted checks as passed.
5. Build the image, execute with mounted artifacts, inspect the quality gate and test a forced failure. Review Jenkins post cleanup on failure and cancellation.
6. For infrastructure, run `terraform -chdir=infra fmt -check`, `terraform -chdir=infra init -backend=false` and `terraform -chdir=infra validate` where available. Do not apply or create Azure resources without explicit authorization.
7. Run the cleanup CLI in dry-run first; invalid metadata must never become a candidate. `--apply` only simulates deletion.
8. Record relevant prompts, decisions, limitations and actual validation evidence in docs/ai-usage.md and docs/validation.md. Never include secrets.

## Acceptance criteria
All eight task areas are mapped to files. Code is readable, configuration is external, unit tests pass, failures are visible, reports survive the container, and every unverified capability is disclosed. Candidate must personally review and be able to defend or modify every component.


## Reporting extension review
Review `allurerc.mjs`, `rms/summary.py`, `tests/test_summary.py`, `run.sh`, Dockerfile and `.github/workflows/automation.yml`. Allure CLI must be 3.x (default 3.17.0), distinct from the Python adapter version. Preserve genuine raw results, screenshot attachments and JUnit. Generate the report after test failure; do not conceal gate failures or missing evidence. Require a fresh run directory and verify Markdown/JSON summaries agree with JUnit and exit codes. Offline-only validation is conditional, never release-ready. Run `OFFLINE=true ALLURE_ENABLED=false ARTIFACT_DIR=<fresh-dir> ./run.sh` only when Allure cannot be installed, then record the limitation; on an equipped machine use default reporting and verify the actual HTML. Review GitHub step summary, artifact upload and Jenkins description/cleanup. Never claim cancellation cleanup or rendering was exercised without evidence.
