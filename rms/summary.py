"""Create machine-readable and human-readable evidence from a single JUnit run."""
import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET


def read_cases(path):
    root = ET.parse(path).getroot()
    if root.tag not in ('testsuites', 'testsuite'):
        raise ValueError('Expected JUnit testsuites or testsuite')
    cases = []
    for case in root.iter('testcase'):
        status = next((name for name in ('error', 'failure', 'skipped')
                       if case.find(name) is not None), 'passed')
        cases.append({'name': f"{case.get('classname', '')}::{case.get('name', '')}",
                      'status': status, 'seconds': case.get('time', '0')})
    return cases


def build_summary(out, *, mode, app_exit, pytest_exit, gate_exit, report_status,
                  min_tests, max_failures, revision='unknown', run_id='local'):
    error = None
    try:
        cases = read_cases(out / 'junit.xml')
    except (OSError, ET.ParseError, ValueError) as exc:
        cases = []
        error = str(exc)
    counts = {name: sum(c['status'] == name for c in cases)
              for name in ('passed', 'failure', 'error', 'skipped')}
    selected = len(cases)
    executed = selected - counts['skipped']
    metadata = {}
    try:
        metadata = json.loads((out / 'pytest-metadata.json').read_text())
    except (OSError, ValueError):
        pass
    if not isinstance(metadata, dict):
        metadata = {}
    # An absent or malformed result is never a successful run.
    passed = (error is None and gate_exit == 0 and app_exit in (None, 0)
              and (mode == 'offline' or app_exit == 0)
              and pytest_exit in (0, 1) and min_tests > 0 and max_failures >= 0
              and executed >= min_tests and counts['error'] == 0
              and counts['failure'] <= max_failures
              and (pytest_exit == 0 or counts['failure'] > 0)
              and (pytest_exit != 0 or counts['failure'] == 0))
    if not passed or report_status == 'FAILED' or (mode == 'full' and report_status == 'DISABLED'):
        status = 'FAILED'
    elif mode == 'offline' or report_status != 'GENERATED' or counts['failure']:
        status = 'CONDITIONAL'
    else:
        status = 'PASSED'
    return {'workflow_status': status, 'mode': mode, 'revision': revision,
            'run_id': run_id, 'application_exit': app_exit, 'pytest_exit': pytest_exit,
            'quality_gate_exit': gate_exit, 'allure_status': report_status,
            'min_tests': min_tests, 'max_failures': max_failures,
            'junit_error': error, 'selected_results': selected, 'executed': executed,
            'deselected': metadata.get('deselected'), 'counts': counts,
            'pass_rate_pct': round(100 * counts['passed'] / executed, 2) if executed else None,
            'cases': cases}


def cell(value):
    return str(value if value is not None else 'Not available').replace('|', r'\|').replace('\n', ' ').replace('<', '&lt;').replace('>', '&gt;')


def render_markdown(data):
    c = data['counts']
    rows = [('Workflow status', data['workflow_status']), ('Validation scope', data['mode']),
            ('Git revision', data['revision']), ('Run ID', data['run_id']),
            ('Application exit', data['application_exit']), ('Pytest exit', data['pytest_exit']),
            ('Quality gate', 'PASS' if data['quality_gate_exit'] == 0 else 'FAIL / NOT RUN'),
            ('Allure 3 report', data['allure_status']), ('Selected results', data['selected_results']),
            ('Executed', data['executed']), ('Passed', c['passed']), ('Failed', c['failure']),
            ('Errors', c['error']), ('Skipped', c['skipped']), ('Deselected', data['deselected']),
            ('Pass rate (executed)', f"{data['pass_rate_pct']}%" if data['pass_rate_pct'] is not None else None),
            ('Gate minimum / max failures', f"{data['min_tests']} / {data['max_failures']}")]
    lines = ['# BriefCam RMS | Workflow Summary', '', '| Metric | Result |', '|---|---|']
    lines += [f'| {cell(k)} | {cell(v)} |' for k, v in rows]
    if data['mode'] == 'offline':
        lines += ['', '**Offline only:** public API, browser and application workflow were not validated live.']
    if data['junit_error']:
        lines += ['', f"**JUnit unavailable:** {cell(data['junit_error'])}"]
    lines += ['', '## Individual test results', '', '| Test | Status | Seconds |', '|---|---|---:|']
    lines += [f"| {cell(t['name'])} | {cell(t['status'].upper())} | {cell(t['seconds'])} |" for t in data['cases']]
    lines += ['', '## Artifacts', '', 'See `junit.xml`, `pytest.log`, `test-console.log`, `allure-results/`,',
              '`allure-report/` (when generated), `screenshots/` (when captured),',
              'and `workflow-summary.json` in this run directory.', '']
    return '\n'.join(lines)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('out', type=Path)
    p.add_argument('--mode', choices=('offline', 'full'), required=True)
    p.add_argument('--app-exit', type=int)
    p.add_argument('--pytest-exit', type=int, required=True)
    p.add_argument('--gate-exit', type=int, required=True)
    p.add_argument('--report-status', choices=('GENERATED', 'FAILED', 'DISABLED'), required=True)
    p.add_argument('--min-tests', type=int, required=True)
    p.add_argument('--max-failures', type=int, required=True)
    p.add_argument('--revision', default='unknown')
    p.add_argument('--run-id', default='local')
    args = p.parse_args()
    data = build_summary(**vars(args))
    (args.out / 'workflow-summary.json').write_text(json.dumps(data, indent=2) + '\n')
    (args.out / 'workflow-summary.md').write_text(render_markdown(data))
    print(f"Workflow: {data['workflow_status']}; Allure: {data['allure_status']}")
    return 1 if data['workflow_status'] == 'FAILED' else 0


if __name__ == '__main__':
    raise SystemExit(main())
