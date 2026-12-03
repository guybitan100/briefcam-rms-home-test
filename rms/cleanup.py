"""TTL cleanup simulation for tagged test resources. Never contacts Azure."""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys

PURPOSE = 'milestone-rms-test'
OWNERSHIP_TAGS = ('owner', 'pipeline_run_id')


def parse_time(value):
    if not isinstance(value, str):
        raise ValueError('Timestamp must be a string')
    dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if dt.tzinfo is None:
        raise ValueError('Timezone required')
    return dt.astimezone(timezone.utc)


def parse_ttl(value):
    """Accept only a positive whole number of hours (int or decimal-digit string).

    `int()` alone would silently truncate 1.9 -> 1 and accept True -> 1.
    """
    if isinstance(value, bool):
        raise ValueError('TTL must be an integer')
    if isinstance(value, str) and value.strip().isdecimal():
        value = int(value.strip())
    if not isinstance(value, int) or value <= 0:
        raise ValueError('TTL must be a positive integer')
    return value


def classify(resource, now):
    """Return (status, name, reason). Status: expired | active | protected | invalid."""
    if not isinstance(resource, dict):
        return 'invalid', '<unknown>', 'record is not an object'
    name = str(resource.get('name') or '<unknown>')
    tags = resource.get('tags')
    if tags is not None and not isinstance(tags, dict):
        return 'invalid', name, 'tags is not an object'
    # Anything not explicitly tagged as ours is protected: never a deletion candidate.
    if not tags or tags.get('purpose') != PURPOSE:
        return 'protected', name, 'not tagged as test resource'
    try:
        if not isinstance(resource.get('name'), str) or not resource['name'].strip():
            raise ValueError('missing name')
        missing = [k for k in OWNERSHIP_TAGS if not (isinstance(tags.get(k), str) and tags[k].strip())]
        if missing:
            raise ValueError(f"missing ownership tag(s): {', '.join(missing)}")
        created = parse_time(tags.get('creation_time'))
        ttl = parse_ttl(tags.get('ttl_hours'))
        if created > now:
            raise ValueError('creation time is in the future')
        expires = created + timedelta(hours=ttl)
    except (TypeError, ValueError, OverflowError) as exc:
        return 'invalid', name, str(exc)
    if now >= expires:
        return 'expired', name, f'expired at {expires.isoformat()}'
    return 'active', name, f'expires at {expires.isoformat()}'


def main(argv=None):
    parser = argparse.ArgumentParser(description='Local simulation only; never contacts Azure')
    parser.add_argument('inventory', type=Path)
    parser.add_argument('--apply', action='store_true', help='Explicitly simulate deleting candidates')
    parser.add_argument('--now', help='Override UTC evaluation time for reproducible examples')
    args = parser.parse_args(argv)
    try:
        now = parse_time(args.now) if args.now else datetime.now(timezone.utc)
        resources = json.loads(args.inventory.read_text(encoding='utf-8'))
        if not isinstance(resources, list):
            raise ValueError('Expected a JSON array')
    except (OSError, ValueError, TypeError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 2
    totals = Counter()
    for resource in resources:
        status, name, reason = classify(resource, now)
        totals[status] += 1
        action = 'SIMULATED_DELETE' if args.apply and status == 'expired' else 'NO_CHANGE'
        print(f'{status.upper():10} {name} {action} ({reason})')
    mode = 'apply (simulated)' if args.apply else 'dry-run'
    print(f"SUMMARY mode={mode} total={len(resources)} expired={totals['expired']} "
          f"active={totals['active']} protected={totals['protected']} invalid={totals['invalid']}")
    return 3 if totals['invalid'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
