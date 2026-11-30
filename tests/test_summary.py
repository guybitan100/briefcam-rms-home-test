import json
import pytest
from rms.summary import build_summary, render_markdown


@pytest.mark.parametrize('mode,app,pytest_rc,gate,report,xml,status', [
    ('full', 0, 0, 0, 'GENERATED', '<testcase name="ok"/>', 'PASSED'),
    ('offline', None, 0, 0, 'GENERATED', '<testcase name="ok"/>', 'CONDITIONAL'),
    ('full', 0, 0, 0, 'DISABLED', '<testcase name="ok"/>', 'FAILED'),
    ('full', 0, 0, 0, 'FAILED', '<testcase name="ok"/>', 'FAILED'),
    ('full', 1, 0, 0, 'GENERATED', '<testcase name="ok"/>', 'FAILED'),
    ('full', 0, 1, 1, 'GENERATED', '<testcase name="bad"><failure/></testcase>', 'FAILED'),
    ('full', 0, 2, 0, 'GENERATED', '<testcase name="ok"/>', 'FAILED'),
    ('full', 0, 0, 0, 'GENERATED', '<testcase name="skip"><skipped/></testcase>', 'FAILED'),
    ('full', 0, 0, 0, 'GENERATED', None, 'FAILED'),
    ('full', 0, 0, 0, 'GENERATED', '<testcase name="err"><error/></testcase>', 'FAILED'),
])
def test_status(tmp_path, mode, app, pytest_rc, gate, report, xml, status):
    if xml is not None:
        (tmp_path / 'junit.xml').write_text(f'<testsuite>{xml}</testsuite>')
    (tmp_path / 'pytest-metadata.json').write_text(json.dumps({'deselected': 3}))
    result = build_summary(tmp_path, mode=mode, app_exit=app, pytest_exit=pytest_rc,
                           gate_exit=gate, report_status=report, min_tests=1, max_failures=0)
    assert result['workflow_status'] == status
    assert result['deselected'] == 3
    assert status in render_markdown(result)


def test_tolerated_failure_is_conditional(tmp_path):
    (tmp_path / 'junit.xml').write_text('<testsuite><testcase name="ok"/><testcase name="bad"><failure/></testcase></testsuite>')
    data = build_summary(tmp_path, mode='full', app_exit=0, pytest_exit=1, gate_exit=0,
                         report_status='GENERATED', min_tests=2, max_failures=1)
    assert data['workflow_status'] == 'CONDITIONAL'
    assert data['pass_rate_pct'] == 50.0
    assert data['counts'] == {'passed': 1, 'failure': 1, 'error': 0, 'skipped': 0}
