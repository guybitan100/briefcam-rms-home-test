# BriefCam RMS | Workflow Summary

| Metric | Result |
|---|---|
| Workflow status | FAILED |
| Validation scope | full |
| Git revision | unknown |
| Run ID | local |
| Application exit | 1 |
| Pytest exit | 1 |
| Quality gate | FAIL / NOT RUN |
| Allure 3 report | GENERATED |
| Selected results | 79 |
| Executed | 79 |
| Passed | 75 |
| Failed | 2 |
| Errors | 2 |
| Skipped | 0 |
| Deselected | 0 |
| Pass rate (executed) | 94.94% |
| Gate minimum / max failures | 79 / 0 |

**Quality gate findings:**

- 2 test error(s)
- 2 failure(s) &gt; allowed 0

## Individual test results

| Test | Status | Seconds |
|---|---|---:|
| tests.test_cleanup::test_expired_at_boundary | PASSED | 0.001 |
| tests.test_cleanup::test_active | PASSED | 0.001 |
| tests.test_cleanup::test_invalid_and_protected | PASSED | 0.001 |
| tests.test_cleanup::test_dry_run_and_apply | PASSED | 0.003 |
| tests.test_cleanup::test_parse_ttl_valid[24-24] | PASSED | 0.001 |
| tests.test_cleanup::test_parse_ttl_valid[ 6 -6] | PASSED | 0.001 |
| tests.test_cleanup::test_parse_ttl_valid[3-3] | PASSED | 0.001 |
| tests.test_cleanup::test_parse_ttl_rejects_non_integers[1.9_0] | PASSED | 0.001 |
| tests.test_cleanup::test_parse_ttl_rejects_non_integers[1.9_1] | PASSED | 0.001 |
| tests.test_cleanup::test_parse_ttl_rejects_non_integers[True] | PASSED | 0.001 |
| tests.test_cleanup::test_parse_ttl_rejects_non_integers[0] | PASSED | 0.001 |
| tests.test_cleanup::test_parse_ttl_rejects_non_integers[-1] | PASSED | 0.001 |
| tests.test_cleanup::test_parse_ttl_rejects_non_integers[] | PASSED | 0.001 |
| tests.test_cleanup::test_parse_ttl_rejects_non_integers[None] | PASSED | 0.005 |
| tests.test_cleanup::test_parse_ttl_rejects_non_integers[6h] | PASSED | 0.001 |
| tests.test_cleanup::test_classify_edge_cases[resource0-protected] | PASSED | 0.001 |
| tests.test_cleanup::test_classify_edge_cases[resource1-protected] | PASSED | 0.001 |
| tests.test_cleanup::test_classify_edge_cases[resource2-invalid] | PASSED | 0.001 |
| tests.test_cleanup::test_classify_edge_cases[not-an-object-invalid] | PASSED | 0.001 |
| tests.test_cleanup::test_classify_edge_cases[resource4-invalid] | PASSED | 0.001 |
| tests.test_cleanup::test_classify_edge_cases[resource5-invalid] | PASSED | 0.001 |
| tests.test_cleanup::test_classify_edge_cases[resource6-invalid] | PASSED | 0.001 |
| tests.test_cleanup::test_classify_edge_cases[resource7-invalid] | PASSED | 0.001 |
| tests.test_cleanup::test_exit_codes | PASSED | 0.002 |
| tests.test_gate::test_evaluate[c0-0-3-0-expected0] | PASSED | 0.001 |
| tests.test_gate::test_evaluate[c1-1-3-1-expected1] | PASSED | 0.002 |
| tests.test_gate::test_evaluate[c2-0-3-0-expected2] | PASSED | 0.001 |
| tests.test_gate::test_evaluate[c3-0-4-0-expected3] | PASSED | 0.001 |
| tests.test_gate::test_evaluate[c4-1-1-0-expected4] | PASSED | 0.001 |
| tests.test_gate::test_evaluate[c5-2-1-0-expected5] | PASSED | 0.001 |
| tests.test_gate::test_evaluate[c6-1-1-0-expected6] | PASSED | 0.001 |
| tests.test_gate::test_evaluate[c7-0-1-1-expected7] | PASSED | 0.001 |
| tests.test_gate::test_evaluate[c8-0-0-0-expected8] | PASSED | 0.001 |
| tests.test_gate::test_main_exit_codes | PASSED | 0.003 |
| tests.test_gate::test_count_matches_statuses | PASSED | 0.001 |
| tests.test_image_page::test_screenshot_filename_is_sanitized[Rick Sanchez-Rick_Sanchez-1-] | PASSED | 0.002 |
| tests.test_image_page::test_screenshot_filename_is_sanitized[../../etc/passwd-etc_passwd-1-] | PASSED | 0.002 |
| tests.test_image_page::test_screenshot_filename_is_sanitized[...-character-1-] | PASSED | 0.002 |
| tests.test_image_page::test_screenshot_failure_raises | PASSED | 0.001 |
| tests.test_image_page::test_image_page_local | ERROR | 1.649 |
| tests.test_live::test_positive_api | FAILURE | 1.780 |
| tests.test_live::test_nonexistent_character | FAILURE | 1.777 |
| tests.test_live::test_character_image | ERROR | 0.637 |
| tests.test_summary::test_status[full-0-0-0-GENERATED-&lt;testcase name="ok"/&gt;-PASSED] | PASSED | 0.002 |
| tests.test_summary::test_status[offline-None-0-0-GENERATED-&lt;testcase name="ok"/&gt;-CONDITIONAL] | PASSED | 0.002 |
| tests.test_summary::test_status[full-0-0-0-DISABLED-&lt;testcase name="ok"/&gt;-FAILED] | PASSED | 0.002 |
| tests.test_summary::test_status[full-0-0-0-FAILED-&lt;testcase name="ok"/&gt;-FAILED] | PASSED | 0.002 |
| tests.test_summary::test_status[full-1-0-0-GENERATED-&lt;testcase name="ok"/&gt;-FAILED] | PASSED | 0.002 |
| tests.test_summary::test_status[full-0-1-1-GENERATED-&lt;testcase name="bad"&gt;&lt;failure/&gt;&lt;/testcase&gt;-FAILED] | PASSED | 0.002 |
| tests.test_summary::test_status[full-0-2-0-GENERATED-&lt;testcase name="ok"/&gt;-FAILED] | PASSED | 0.002 |
| tests.test_summary::test_status[full-0-0-0-GENERATED-&lt;testcase name="skip"&gt;&lt;skipped/&gt;&lt;/testcase&gt;-FAILED] | PASSED | 0.002 |
| tests.test_summary::test_status[full-0-0-0-GENERATED-None-FAILED] | PASSED | 0.002 |
| tests.test_summary::test_status[full-0-0-0-GENERATED-&lt;testcase name="err"&gt;&lt;error/&gt;&lt;/testcase&gt;-FAILED] | PASSED | 0.002 |
| tests.test_summary::test_tolerated_failure_is_conditional | PASSED | 0.001 |
| tests.test_unit::test_location[Earth-https://example.test/location/1-True] | PASSED | 0.001 |
| tests.test_unit::test_location[Mars-https://example.test/location/2-False] | PASSED | 0.002 |
| tests.test_unit::test_location[unknown--None] | PASSED | 0.001 |
| tests.test_unit::test_pagination | PASSED | 0.001 |
| tests.test_unit::test_pagination_cycle | PASSED | 0.001 |
| tests.test_unit::test_select_pair | PASSED | 0.001 |
| tests.test_unit::test_no_eligible_episode | PASSED | 0.001 |
| tests.test_unit::test_not_found_mapping | PASSED | 0.001 |
| tests.test_unit::test_batch_order | PASSED | 0.001 |
| tests.test_unit::test_rejects_cross_origin_url | PASSED | 0.001 |
| tests.test_unit::test_episode_schema_errors[page0] | PASSED | 0.001 |
| tests.test_unit::test_episode_schema_errors[page1] | PASSED | 0.001 |
| tests.test_unit::test_episode_schema_errors[page2] | PASSED | 0.001 |
| tests.test_unit::test_episode_schema_errors[page3] | PASSED | 0.001 |
| tests.test_unit::test_batch_rejects_missing_ids | PASSED | 0.001 |
| tests.test_unit::test_invalid_character[change0] | PASSED | 0.001 |
| tests.test_unit::test_invalid_character[change1] | PASSED | 0.001 |
| tests.test_unit::test_invalid_character[change2] | PASSED | 0.001 |
| tests.test_unit::test_invalid_character[change3] | PASSED | 0.001 |
| tests.test_unit::test_invalid_character[change4] | PASSED | 0.001 |
| tests.test_unit::test_invalid_character[change5] | PASSED | 0.001 |
| tests.test_unit::test_character_ids_dedupes_and_skips_malformed | PASSED | 0.001 |
| tests.test_unit::test_report_unknown_location | PASSED | 0.001 |
| tests.test_unit::test_load_config_validation | PASSED | 0.001 |
| tests.test_workflow::test_end_to_end_local | PASSED | 0.508 |

## Artifacts

See `junit.xml`, `pytest.log`, `test-console.log`, `allure-results/`,
`allure-report/` (when generated), `screenshots/` (when captured),
and `workflow-summary.json` in this run directory.
