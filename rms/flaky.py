"""Reliability report across many runs: which tests are flaky, and why runs fail.

Reads the JUnit reports of N past executions (for example, the last 30 nightly
runs downloaded from CI) and answers the B8 questions with data:

* run failure rate: how often a whole run went red;
* per-test classification: stable, flaky (passed and failed on the same code
  path across runs) or consistently failing;
* failure signatures: failure messages normalised (numbers, hex, URLs, ports
  removed) and grouped, so one infrastructure cause failing *different* tests
  shows up as one large group instead of many unrelated failures.

Exit codes: 0 within thresholds, 1 threshold breached (alert), 2 bad input.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from .gate import read_cases

BAD = ('failure', 'error')
_NOISE = [
    (re.compile(r'https?://\S+'), '<url>'),
    (re.compile(r'0x[0-9a-fA-F]+'), '<hex>'),
    (re.compile(r'\d+(\.\d+)?'), '<n>'),
]


def signature(message):
    """First line of a failure message with run-specific values removed."""
    text = (message or '').strip().splitlines()[0] if message and message.strip() else '<no message>'
    for pattern, token in _NOISE:
        text = pattern.sub(token, text)
    return text[:160]


def analyse(runs):
    """`runs` maps a run label to its list of JUnit cases (see gate.read_cases)."""
    history = defaultdict(Counter)
    signatures = defaultdict(set)
    red_runs = 0
    for label, cases in runs.items():
        red = False
        for case in cases:
            history[case['name']][case['status']] += 1
            if case['status'] in BAD:
                red = True
                signatures[signature(case.get('message'))].add((label, case['name']))
        red_runs += red
    tests = {}
    for name, c in history.items():
        bad = c['failure'] + c['error']
        ran = bad + c['passed']
        if not bad:
            kind = 'stable'
        elif c['passed']:
            kind = 'flaky'
        else:
            kind = 'failing'
        tests[name] = {'kind': kind, 'runs': ran, 'bad': bad,
                       'fail_rate': round(bad / ran, 3) if ran else 0.0}
    total = len(runs)
    groups = sorted(({'signature': sig, 'occurrences': len(hits),
                      'tests': len({t for _, t in hits}), 'runs': len({r for r, _ in hits})}
                     for sig, hits in signatures.items()),
                    key=lambda g: (-g['occurrences'], g['signature']))
    return {
        'runs': total,
        'red_runs': red_runs,
        'run_failure_rate': round(red_runs / total, 3) if total else 0.0,
        'flaky': sorted((n for n, t in tests.items() if t['kind'] == 'flaky'),
                        key=lambda n: -tests[n]['fail_rate']),
        'failing': sorted(n for n, t in tests.items() if t['kind'] == 'failing'),
        'signatures': groups,
        'tests': tests,
    }


def render(result, max_run_failure_rate):
    lines = [f"Runs analysed: {result['runs']}; red runs: {result['red_runs']} "
             f"({result['run_failure_rate']:.0%}, threshold {max_run_failure_rate:.0%})",
             f"Flaky tests: {len(result['flaky'])}; consistently failing: {len(result['failing'])}"]
    for name in result['flaky'][:10]:
        t = result['tests'][name]
        lines.append(f"  flaky   {t['fail_rate']:>5.0%}  {name}")
    for name in result['failing']:
        lines.append(f"  failing  100%  {name}")
    if result['signatures']:
        lines.append('Top failure signatures (one signature across many tests suggests a shared infrastructure cause):')
        for g in result['signatures'][:5]:
            lines.append(f"  {g['occurrences']:>3}x in {g['runs']} run(s), {g['tests']} test(s): {g['signature']}")
    return '\n'.join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description='Flakiness and run-reliability report over many JUnit files')
    p.add_argument('reports', nargs='+', help='junit.xml files, one per run')
    p.add_argument('--max-run-failure-rate', type=float, default=0.05,
                   help='Alert when more than this fraction of runs is red (default 0.05)')
    p.add_argument('--json', help='Also write the full result to this path')
    args = p.parse_args(argv)
    if not 0 <= args.max_run_failure_rate <= 1:
        print('--max-run-failure-rate must be between 0 and 1')
        return 2
    runs = {}
    try:
        for report in args.reports:
            runs[str(Path(report).resolve())] = read_cases(report)
    except (OSError, ET.ParseError, ValueError) as exc:
        print(f'Invalid report: {exc}')
        return 2
    result = analyse(runs)
    print(render(result, args.max_run_failure_rate))
    if args.json:
        Path(args.json).write_text(json.dumps(result, indent=2))
    breached = result['run_failure_rate'] > args.max_run_failure_rate or result['failing']
    return 1 if breached else 0


if __name__ == '__main__':
    raise SystemExit(main())
