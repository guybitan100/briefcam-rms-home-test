import json
import pytest
from rms.flaky import analyse, main, signature


def case(name, status='passed', message=''):
    return {'name': name, 'status': status, 'message': message}


def junit(path, *cases):
    body = ''.join(
        f'<testcase classname="t" name="{n}">' + (f'<{s} message="{m}"/>' if s != 'passed' else '') + '</testcase>'
        for n, s, m in cases)
    path.write_text(f'<testsuites><testsuite>{body}</testsuite></testsuites>')
    return str(path)


@pytest.mark.parametrize('a,b', [
    ('ReadTimeout: host 10.0.0.4 port 443 after 15.0s', 'ReadTimeout: host 10.0.0.7 port 443 after 30.5s'),
    ('GET failed: https://x/api/character/1,2: 429', 'GET failed: https://y/api/character/9: 429'),
    ('Session 0xdeadbeef crashed\nstack...', 'Session 0x1234 crashed'),
])
def test_signature_ignores_run_specific_values(a, b):
    assert signature(a) == signature(b)


def test_signature_handles_empty_message():
    assert signature('') == signature(None) == '<no message>'


def test_classifies_stable_flaky_and_failing():
    result = analyse({
        'r1': [case('a'), case('b', 'failure', 'Timeout 1'), case('c', 'failure', 'assert 1 == 2')],
        'r2': [case('a'), case('b'), case('c', 'error', 'assert 1 == 2')],
        'r3': [case('a'), case('b'), case('c', 'failure', 'assert 1 == 2'), case('d', 'skipped')],
    })
    assert result['tests']['a']['kind'] == 'stable'
    assert result['tests']['b'] == {'kind': 'flaky', 'runs': 3, 'bad': 1, 'fail_rate': 0.333}
    assert result['failing'] == ['c']
    assert result['tests']['d']['runs'] == 0  # skipped is never counted as a pass
    assert result['run_failure_rate'] == 1.0


def test_shared_cause_across_different_tests_is_one_signature():
    """The B8 pattern: a different test fails each night, but for the same reason."""
    runs = {f'r{i}': [case(f'test_{j}', 'failure' if i == j else 'passed',
                           f'ConnectionError: port {4000 + i} refused') for j in range(5)]
            for i in range(5)}
    runs.update({f'g{i}': [case(f'test_{j}') for j in range(5)] for i in range(20)})
    result = analyse(runs)
    assert result['run_failure_rate'] == 0.2
    assert len(result['flaky']) == 5 and not result['failing']
    top = result['signatures'][0]
    assert top == {'signature': 'ConnectionError: port <n> refused', 'occurrences': 5, 'tests': 5, 'runs': 5}


def test_main_exit_codes_and_json(tmp_path, capsys):
    good = junit(tmp_path / 'r1.xml', ('a', 'passed', ''), ('b', 'passed', ''))
    red = junit(tmp_path / 'r2.xml', ('a', 'passed', ''), ('b', 'failure', 'Timeout'))
    out = tmp_path / 'result.json'
    assert main([good, red, '--max-run-failure-rate', '0.5', '--json', str(out)]) == 0
    assert json.loads(out.read_text())['flaky'] == ['t::b']
    assert main([good, red, '--max-run-failure-rate', '0.2']) == 1
    assert 'red runs: 1 (50%, threshold 20%)' in capsys.readouterr().out
    assert main([red]) == 1  # consistently failing test always alerts
    assert main([str(tmp_path / 'missing.xml')]) == 2
    assert main([good, '--max-run-failure-rate', '2']) == 2
