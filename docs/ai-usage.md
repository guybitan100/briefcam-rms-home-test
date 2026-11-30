# AI usage disclosure
The initial implementation was generated with ChatGPT at the candidate's request. The candidate must review and independently validate before submission. No personal credentials or confidential data were included in the repository.

## Actual candidate request (translated from Hebrew)
“I received a home assignment. Study it, explain in Hebrew what needs to be done. I want to build it with .apm, a skill and code.”

## Actual workflow in this session
The assistant read the attached BriefCam RMS assignment, mapped all eight requirements, checked public APM/API/Azure/Chrome documentation, created the Python source and infrastructure files, and ran available local checks. The assistant selected Jenkins, ACI, deterministic fixtures and batched character fetching. See validation.md for measured evidence and blockers.

## Reusable prompts for subsequent work (authored for future use, not claimed as previously executed)
- Implement the eight requirements with simple Python modules, deterministic tests, live API and Selenium separation, Docker, Jenkins, minimal Terraform and dry-run TTL cleanup.
- Review quality-gate fail-closed behavior, cancellation cleanup, tag consistency, and resource ownership. Add tests for any defects.
- Run available commands and record the exact observed results; never fabricate external API results, screenshots or Terraform validation.

Agent configuration, instructions and skill: `apm.yml`, `.apm/`, and `AGENTS.md`. They were authored as development guidance, not executed by an installed APM runtime in this environment. No APM installation or cloud deployment was performed.

## Reporting extension (subsequent AI-assisted request)
Actual user request: “add allure report version 3++ to this project also add wf summery to the results status and test results and give me zip file to all including the eng book and code-reviewer in the zip”.
The assistant inspected the existing ZIP and agent, verified the Allure 3 configuration conventions from public documentation, implemented reporting and CI integration, added focused summary tests, reran offline checks, and preserved explicit failure evidence. The CLI and adapter registry downloads were blocked; no real Allure report was fabricated. The candidate must review the code, run the full workflow and independently verify reports.

## Improvement pass (Claude Code, 2026-11-30)
Actual user request (translated from Hebrew): "Go over the project and make improvements."
The assistant reviewed every module, fixed defects, added tests and ran the checks listed in `docs/validation.md` ("Improvement pass"). The changes are summarised in `docs/improvements.md`. Live API, Docker, Jenkins and Azure remain unverified; the candidate must review every change before submission.

## Architecture slide deck
`docs/BriefCam_Automation_Architecture_Guide.pdf` (30 slides) was generated with Gemini Notebook and supplied by the candidate. It was added unchanged at the candidate's request ("add this to the project as a document"). Its images and claims were not produced from executed evidence. `docs/architecture-guide.md` maps each slide to the code and lists where the slides differ from the implementation (for example ACR/Blob/OIDC delivery, marker names and tag names).
