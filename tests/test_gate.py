import pytest
from rms.gate import count, evaluate, main


def counts(passed=0, failure=0, error=0, skipped=0):
    return {'passed': passed, 'failure': failure, 'error': error, 'skipped': skipped}


@pytest.mark.parametrize('c,rc,min_tests,max_failures,expected', [
    (counts(passed=3), 0, 3, 0, []),
    (counts(passed=2, failure=1), 1, 3, 1, []),
    (counts(passed=2), 0, 3, 0, ['2 executed < minimum 3']),
    (counts(passed=3, skipped=5), 0, 4, 0, ['3 executed < minimum 4']),
    (counts(passed=3, error=1), 1, 1, 0, ['1 test error(s)', 'pytest reported failure but JUnit has none']),
    (counts(passed=3), 2, 1, 0, ['pytest exit 2 (collection, usage or internal error)']),
    (counts(passed=3), 1, 1, 0, ['pytest reported failure but JUnit has none']),
    (counts(passed=3, failure=1), 0, 1, 1, ['JUnit has failures but pytest exited 0']),
    (counts(passed=3), 0, 0, 0, ['invalid gate configuration']),
])
def test_evaluate(c, rc, min_tests, max_failures, expected):
    assert evaluate(c, pytest_exit=rc, min_tests=min_tests, max_failures=max_failures) == expected


def test_main_exit_codes(tmp_path, capsys):
    report = tmp_path / 'junit.xml'
    report.write_text('<testsuites><testsuite><testcase name="a"/><testcase name="b"><failure/></testcase></testsuite></testsuites>')
    assert main([str(report), '--pytest-exit', '1', '--min-tests', '2', '--max-failures', '1']) == 0
    assert main([str(report), '--pytest-exit', '1', '--min-tests', '2']) == 1
    assert '1 failure(s) > allowed 0' in capsys.readouterr().out
    assert main([str(tmp_path / 'missing.xml'), '--pytest-exit', '0']) == 2
    report.write_text('<html/>')
    assert main([str(report), '--pytest-exit', '0']) == 2


def test_count_matches_statuses():
    assert count([{'status': 'passed'}, {'status': 'skipped'}]) == counts(passed=1, skipped=1)
