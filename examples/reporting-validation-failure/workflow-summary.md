# BriefCam RMS | Workflow Summary

| Metric | Result |
|---|---|
| Workflow status | FAILED |
| Validation scope | offline |
| Git revision | unknown |
| Run ID | local |
| Application exit | Not available |
| Pytest exit | 0 |
| Quality gate | FAIL / NOT RUN |
| Allure 3 report | DISABLED |
| Selected results | 25 |
| Executed | 25 |
| Passed | 25 |
| Failed | 0 |
| Errors | 0 |
| Skipped | 0 |
| Deselected | 3 |
| Pass rate (executed) | 100.0% |
| Gate minimum / max failures | 999 / 0 |

**Offline only:** public API, browser and application workflow were not validated live.

## Individual test results

| Test | Status | Seconds |
|---|---|---:|
| tests.test_cleanup::test_expired_at_boundary | PASSED | 0.022 |
| tests.test_cleanup::test_active | PASSED | 0.000 |
| tests.test_cleanup::test_invalid_and_protected | PASSED | 0.000 |
| tests.test_cleanup::test_dry_run_and_apply | PASSED | 0.003 |
| tests.test_summary::test_status[full-0-0-0-GENERATED-&lt;testcase name="ok"/&gt;-PASSED] | PASSED | 0.001 |
| tests.test_summary::test_status[offline-None-0-0-GENERATED-&lt;testcase name="ok"/&gt;-CONDITIONAL] | PASSED | 0.001 |
| tests.test_summary::test_status[full-0-0-0-DISABLED-&lt;testcase name="ok"/&gt;-FAILED] | PASSED | 0.001 |
| tests.test_summary::test_status[full-0-0-0-FAILED-&lt;testcase name="ok"/&gt;-FAILED] | PASSED | 0.001 |
| tests.test_summary::test_status[full-1-0-0-GENERATED-&lt;testcase name="ok"/&gt;-FAILED] | PASSED | 0.001 |
| tests.test_summary::test_status[full-0-1-1-GENERATED-&lt;testcase name="bad"&gt;&lt;failure/&gt;&lt;/testcase&gt;-FAILED] | PASSED | 0.001 |
| tests.test_summary::test_status[full-0-2-0-GENERATED-&lt;testcase name="ok"/&gt;-FAILED] | PASSED | 0.001 |
| tests.test_summary::test_status[full-0-0-0-GENERATED-&lt;testcase name="skip"&gt;&lt;skipped/&gt;&lt;/testcase&gt;-FAILED] | PASSED | 0.001 |
| tests.test_summary::test_status[full-0-0-0-GENERATED-None-FAILED] | PASSED | 0.001 |
| tests.test_summary::test_status[full-0-0-0-GENERATED-&lt;testcase name="err"&gt;&lt;error/&gt;&lt;/testcase&gt;-FAILED] | PASSED | 0.001 |
| tests.test_summary::test_tolerated_failure_is_conditional | PASSED | 0.001 |
| tests.test_unit::test_location[Earth-https://example.test/location/1-True] | PASSED | 0.000 |
| tests.test_unit::test_location[Mars-https://example.test/location/2-False] | PASSED | 0.000 |
| tests.test_unit::test_location[unknown--None] | PASSED | 0.000 |
| tests.test_unit::test_pagination | PASSED | 0.001 |
| tests.test_unit::test_pagination_cycle | PASSED | 0.000 |
| tests.test_unit::test_select_pair | PASSED | 0.001 |
| tests.test_unit::test_no_eligible_episode | PASSED | 0.000 |
| tests.test_unit::test_not_found_mapping | PASSED | 0.000 |
| tests.test_unit::test_batch_order | PASSED | 0.000 |
| tests.test_workflow::test_end_to_end_local | PASSED | 0.508 |

## Artifacts

See `junit.xml`, `pytest.log`, `test-console.log`, `allure-results/`,
`allure-report/` (when generated), `screenshots/` (when captured),
and `workflow-summary.json` in this run directory.
