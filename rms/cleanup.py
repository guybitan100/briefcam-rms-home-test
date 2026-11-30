import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path


def parse_time(value):
    dt = datetime.fromisoformat(value.replace('Z','+00:00'))
    if dt.tzinfo is None:
        raise ValueError('Timezone required')
    return dt.astimezone(timezone.utc)


def classify(resource, now):
    try:
        name = resource['name']
        tags = resource['tags']
        if tags['purpose'] != 'briefcam-rms-test':
            return 'protected', name
        if not all(isinstance(tags[k],str) and tags[k].strip() for k in ('owner','pipeline_run_id')):
            raise ValueError('Missing ownership')
        created = parse_time(tags['creation_time'])
        ttl = int(tags['ttl_hours'])
        if ttl <= 0 or created > now:
            raise ValueError('Invalid TTL or future creation time')
        return ('expired' if now >= created + timedelta(hours=ttl) else 'active'), name
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
        return 'invalid', str(resource.get('name','<unknown>')) if isinstance(resource,dict) else '<unknown>'


def main(argv=None):
    parser = argparse.ArgumentParser(description='Local simulation only; never contacts Azure')
    parser.add_argument('inventory', type=Path)
    parser.add_argument('--apply', action='store_true', help='Explicitly simulate deleting candidates')
    parser.add_argument('--now', help='Override UTC evaluation time for reproducible examples')
    args = parser.parse_args(argv)
    try:
        now = parse_time(args.now) if args.now else datetime.now(timezone.utc)
        resources = json.loads(args.inventory.read_text())
        if not isinstance(resources,list):
            raise ValueError('Expected a JSON array')
    except (OSError,ValueError,TypeError) as exc:
        print(f'ERROR: {exc}')
        return 2
    invalid = False
    for resource in resources:
        status,name = classify(resource,now)
        invalid |= status == 'invalid'
        action = 'SIMULATED_DELETE' if args.apply and status == 'expired' else 'NO_CHANGE'
        print(f'{status.upper():10} {name} {action}')
    return 3 if invalid else 0

if __name__ == '__main__':
    raise SystemExit(main())
