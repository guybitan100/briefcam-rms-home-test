# Improvement pass - what changed and why

Test count: 25 offline / 28 full -> **75 offline / 79 full**. All offline tests pass; see `docs/validation.md`.

## Correctness and safety
| Area | Before | After |
|---|---|---|
| Quality gate (`rms/gate.py`, `rms/summary.py`) | The same pass/fail rule was written twice, so the two copies could drift; `gate.py` had no tests and only printed PASS/FAIL | One `evaluate()` rule shared by both. It returns specific reasons (e.g. `75 executed < minimum 999`), which go to `quality-gate.log`, `workflow-summary.json` (`gate_reasons`) and the Markdown summary |
| Cleanup TTL (`rms/cleanup.py`) | `int()` silently truncated `1.9` to 1 hour and accepted `true` as 1 | Only whole numbers (`24` or `"24"`) are accepted; anything else is INVALID |
| Cleanup ownership | A resource with no `purpose` tag was reported INVALID (exit 3), so any unrelated resource in an inventory failed the run | Untagged or foreign resources are PROTECTED: never candidates, and not an error. Records that do claim `briefcam-rms-test` but have broken metadata remain INVALID |
| Cleanup output | Status only | Each line gives a reason (`expires at ...`, `missing ownership tag(s): owner`) plus a final `SUMMARY` line; errors go to stderr |
| API client (`rms/api.py`) | A malformed page raised a bare `KeyError`/`TypeError` from inside the generator | Schema problems raise `ApiError`. The origin check is computed once and covers both scheme and host. Adds a `User-Agent`, honours `Retry-After` and shares one retry adapter |
| Model (`rms/models.py`) | `location: null` raised `TypeError`; whitespace was kept | Raises `ValueError` consistently and strips values |
| Workflow (`rms/main.py`) | One malformed character URL crashed the run; a bad `MIN_CHARACTERS` produced a generic traceback; the report was built with an inline dict inside an f-string | Malformed URLs are skipped with a warning; `load_config()` validates the environment with clear messages; `format_report()` is a testable function |
| `run.sh` | Only worked when started from the repository root (`allurerc.mjs`, `pytest.ini`) | Resolves `ARTIFACT_DIR` against the caller's directory and then runs from the repo root; prints a one-line exit-code summary |
| Pytest | Typos in marker names were silently accepted | `--strict-markers`, `-ra`, `xfail_strict` |

## Test coverage added
- `tests/test_gate.py`: every gate rule, CLI exit codes 0/1/2, malformed JUnit.
- `tests/test_cleanup.py`: TTL strictness, untagged/foreign/non-object records, blank owner, future and naive timestamps, exit codes 2 and 3, summary line.
- `tests/test_unit.py`: cross-origin refusal, episode schema errors, missing batch IDs, duplicate IDs, invalid characters, URL parsing, unknown-location report, config validation.
- `tests/test_image_page.py`: screenshot filename sanitisation (including `../../etc/passwd`) and failure handling without a browser; a `ui` test that drives real Chrome against a loopback server, so `ImagePage` is checked even when the public API is down.

## Reporting
- Allure results are grouped by dependency (Offline / Local UI / Live API / Live UI) and by module.
- A real Allure 3.17.0 report was generated and rendered (`examples/allure3-offline-run/allure-report/index.html`). It was previously listed as unverified.

## CI and infrastructure
- GitHub Actions: a fast `checks` job (offline suite and Terraform fmt/init/validate) gates the Docker job. Adds a concurrency group, and push runs only on main/master, so a PR no longer triggers two identical runs.
- Jenkins: `MAX_FAILURES` and `RANDOM_SEED` are validated before the build, and `sh -n run.sh` checks the script syntax.
- Terraform: the container now receives `SOURCE_REVISION`/`PIPELINE_RUN_ID`. `random_seed`/`max_failures` are variables. `owner` and `pipeline_run_id` must not be blank (cleanup would treat blank values as invalid). `creation_time` must be UTC (`Z`). The `cleanup_tags` output was added. Validated with Terraform 1.17.2.

## Not changed (deliberately)
- The Docker Chrome pin, the base images and the Allure/pytest versions were not changed because they could not be verified here.
- The original evidence in `examples/validation/` and `examples/reporting-validation*` is kept as history.
