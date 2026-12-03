"""Fail-closed quality gate over a single JUnit report.

The same `evaluate` rule is reused by `rms.summary`, so the CI exit code and the
published workflow summary can never disagree about whether the gate passed.
"""
import argparse
import xml.etree.ElementTree as ET

STATUSES = ('passed', 'failure', 'error', 'skipped')


def read_cases(path):
    root = ET.parse(path).getroot()
    if root.tag not in ('testsuites', 'testsuite'):
        raise ValueError('Expected JUnit testsuites or testsuite')
    cases = []
    for case in root.iter('testcase'):
        status = next((name for name in ('error', 'failure', 'skipped')
                       if case.find(name) is not None), 'passed')
        detail = case.find(status) if status != 'passed' else None
        cases.append({'name': f"{case.get('classname', '')}::{case.get('name', '')}",
                      'status': status, 'seconds': case.get('time', '0'),
                      'message': (detail.get('message') or '') if detail is not None else ''})
    return cases


def count(cases):
    return {name: sum(c['status'] == name for c in cases) for name in STATUSES}


def executed(counts):
    return sum(counts.values()) - counts['skipped']


def evaluate(counts, *, pytest_exit, min_tests, max_failures):
    """Return a list of human-readable reasons the gate fails; empty means PASS."""
    ran = executed(counts)
    reasons = []
    if min_tests <= 0 or max_failures < 0:
        reasons.append('invalid gate configuration')
    if pytest_exit not in (0, 1):
        reasons.append(f'pytest exit {pytest_exit} (collection, usage or internal error)')
    if counts['error']:
        reasons.append(f"{counts['error']} test error(s)")
    if ran < min_tests:
        reasons.append(f'{ran} executed < minimum {min_tests}')
    if counts['failure'] > max_failures:
        reasons.append(f"{counts['failure']} failure(s) > allowed {max_failures}")
    # Exit code and report must agree; a mismatch means the evidence is unreliable.
    if pytest_exit == 1 and not counts['failure']:
        reasons.append('pytest reported failure but JUnit has none')
    if pytest_exit == 0 and counts['failure']:
        reasons.append('JUnit has failures but pytest exited 0')
    return reasons


def main(argv=None):
    p = argparse.ArgumentParser(description='Evaluate the JUnit quality gate')
    p.add_argument('report')
    p.add_argument('--max-failures', type=int, default=0)
    p.add_argument('--min-tests', type=int, default=1)
    p.add_argument('--pytest-exit', type=int, required=True)
    args = p.parse_args(argv)
    try:
        counts = count(read_cases(args.report))
    except (OSError, ET.ParseError, ValueError) as exc:
        print(f'Invalid report: {exc}')
        return 2
    reasons = evaluate(counts, pytest_exit=args.pytest_exit,
                       min_tests=args.min_tests, max_failures=args.max_failures)
    print(f"executed={executed(counts)} failures={counts['failure']} errors={counts['error']} "
          f"skipped={counts['skipped']}; gate={'FAIL' if reasons else 'PASS'}")
    for reason in reasons:
        print(f'  - {reason}')
    return 1 if reasons else 0


if __name__ == '__main__':
    raise SystemExit(main())
