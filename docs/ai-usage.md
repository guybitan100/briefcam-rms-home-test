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
