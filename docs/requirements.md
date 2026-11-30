# Requirement traceability
Source: BriefCam RMS Home Assignment (five-page candidate document).

| Part | Requirement | Implementation |
|---|---|---|
| A1 | All pages, random eligible episode (30+ distinct characters), two distinct characters, models, intros, location comparison | rms/api.py, models.py, main.py |
| A2 | Positive/negative API tests, deterministic comparison, fixtures | tests/test_live.py, test_unit.py, conftest.py |
| A3 | Selenium Chrome image navigation, display/actual load, screenshot naming, release browser | rms/image_page.py, tests/test_live.py, tests/test_image_page.py, conftest.py |
| B4 | Docker, headless, environment variables, external artifacts | Dockerfile, run.sh, README |
| B5 | Validation, image build/tag, tests, configurable gate, artifacts, cleanup, traceability | Jenkinsfile, .github/workflows/automation.yml, rms/gate.py, rms/summary.py, tests/test_gate.py, tests/test_summary.py, allurerc.mjs, run.sh |
| B6 | Azure RG and compute, names, tags, state, isolation, cleanup | infra/, README |
| B7 | TTL CLI, dry run, explicit simulation, invalid metadata, exit codes | rms/cleanup.py, examples/resources.json, tests/test_cleanup.py |
| B8 | Nightly regression RCA, metrics, two alerts, improvements | docs/troubleshooting.md |
| Submission | README, source, artifacts, AI disclosures, limitations | README.md, examples/, docs/, .apm/; architecture deck docs/BriefCam_Automation_Architecture_Guide.pdf with docs/architecture-guide.md |

Timebox recommended: 3 hours; submission 48 hours unless agreed; Python; AI permitted with disclosure; actual Azure deployment not required. Technical interview requires personal understanding and live modifications.
