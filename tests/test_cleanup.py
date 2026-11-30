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
