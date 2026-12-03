# Example evidence

**Test reports, screenshots and logs** are published by CI, not committed: every run of the `automation` job uploads its run directory as the `rms-results-<run id>-<attempt>` artifact (Actions → run → Artifacts, kept 14 days), on success and on failure.

| File in the artifact | What it shows |
|---|---|
| `workflow-summary.md` / `.json` | Workflow status (PASSED / CONDITIONAL / FAILED), counts, gate result, revision, run ID |
| `allure-report/index.html` | Allure 3 report (open in a browser) |
| `junit.xml`, `quality-gate.log` | The evidence the release decision is made from |
| `characters_introduction.txt`, `application.log` | Part A output and its log |
| `screenshots/` | Element screenshot `NAME-ID-TIMESTAMP.png` from the Selenium test |
| `test-console.log`, `pytest.log` | Test execution logs |

To produce the same set locally (`full-run/` is git-ignored):

```sh
RANDOM_SEED=42 PIPELINE_RUN_ID=local-example ARTIFACT_DIR=examples/full-run ./run.sh
```

`cleanup-report.txt` in this folder is real output of `rms.cleanup` in dry-run and simulated-apply mode (exit 3 because the sample inventory deliberately holds an invalid record).
