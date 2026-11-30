from datetime import datetime, timezone
import json
from rms.cleanup import classify, main

NOW = datetime(2026, 11, 30, tzinfo=timezone.utc)

def item(created='2026-11-29T00:00:00Z',ttl='24',purpose='briefcam-rms-test'):
    return {'name':'test','tags':{'creation_time':created,'ttl_hours':ttl,'purpose':purpose,'owner':'team','pipeline_run_id':'42'}}

def test_expired_at_boundary():
    assert classify(item(), NOW)[0] == 'expired'

def test_active():
    assert classify(item(ttl='25'), NOW)[0] == 'active'

def test_invalid_and_protected():
    assert classify(item(ttl='bad'),NOW)[0] == 'invalid'
    assert classify(item(purpose='production'),NOW)[0] == 'protected'

def test_dry_run_and_apply(tmp_path,capsys):
    inventory = tmp_path/'data.json'
    inventory.write_text(json.dumps([item()]))
    args = [str(inventory),'--now',NOW.isoformat()]
    assert main(args) == 0
    assert 'NO_CHANGE' in capsys.readouterr().out
    assert main(args+['--apply']) == 0
    assert 'SIMULATED_DELETE' in capsys.readouterr().out
    assert json.loads(inventory.read_text()) == [item()]


import pytest
from rms.cleanup import parse_ttl


@pytest.mark.parametrize('value,expected', [('24', 24), (' 6 ', 6), (3, 3)])
def test_parse_ttl_valid(value, expected):
    assert parse_ttl(value) == expected


@pytest.mark.parametrize('value', ['1.9', 1.9, True, 0, '-1', '', None, '6h'])
def test_parse_ttl_rejects_non_integers(value):
    with pytest.raises(ValueError):
        parse_ttl(value)


@pytest.mark.parametrize('resource,status', [
    ({'name': 'untagged'}, 'protected'),
    ({'name': 'other', 'tags': {'env': 'prod'}}, 'protected'),
    ({'name': 'x', 'tags': 'purpose=briefcam-rms-test'}, 'invalid'),
    ('not-an-object', 'invalid'),
    (dict(item(), tags=dict(item()['tags'], owner=' ')), 'invalid'),
    (item(created='2026-12-01T00:00:00Z'), 'invalid'),
    (item(created='2026-11-29T00:00:00'), 'invalid'),
    (item(ttl='1.9'), 'invalid'),
])
def test_classify_edge_cases(resource, status):
    assert classify(resource, NOW)[0] == status


def test_exit_codes(tmp_path, capsys):
    inventory = tmp_path / 'data.json'
    inventory.write_text(json.dumps([item(), item(ttl='bad'), {'name': 'prod', 'tags': {}}]))
    assert main([str(inventory), '--now', NOW.isoformat()]) == 3
    out = capsys.readouterr().out
    assert 'SUMMARY mode=dry-run total=3 expired=1 active=0 protected=1 invalid=1' in out
    inventory.write_text('{"not": "a list"}')
    assert main([str(inventory)]) == 2
    assert main([str(tmp_path / 'missing.json')]) == 2
    assert main([str(inventory), '--now', '2026-11-30T00:00:00']) == 2
