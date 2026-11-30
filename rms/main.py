import logging
import os
import random
from pathlib import Path
from .api import RickMortyClient
from .models import Character, same_location

log = logging.getLogger(__name__)

DEFAULT_BASE_URL = 'https://rickandmortyapi.com/api'
LOCATION_VERDICT = {True: 'yes', False: 'no', None: 'unknown'}


def character_ids(episode):
    """Distinct character IDs of an episode, in API order; malformed URLs are skipped."""
    ids = []
    for url in episode.get('characters') or []:
        tail = str(url).rstrip('/').rsplit('/', 1)[-1]
        if tail.isdecimal():
            ids.append(int(tail))
        else:
            log.warning('Episode %s: ignoring malformed character URL %r', episode.get('id'), url)
    return list(dict.fromkeys(ids))


def select_pair(client, minimum=30, rng=None):
    if minimum < 2:
        raise ValueError('Minimum must be at least 2')
    rng = rng if rng is not None else random.Random()
    eligible = []
    for episode in client.episodes():
        ids = character_ids(episode)
        if len(ids) >= minimum:
            eligible.append((episode, ids))
    if not eligible:
        raise ValueError(f'No episode has at least {minimum} characters')
    log.info('%d eligible episode(s) with >= %d distinct characters', len(eligible), minimum)
    episode, ids = rng.choice(eligible)
    selected = rng.sample(ids, 2)
    log.info('Episode %s; character IDs %s', episode['id'], selected)
    return episode, [Character.from_api(row) for row in client.characters(selected)]


def format_report(episode, a, b):
    return '\n'.join([
        f"Episode: {episode['name']} (ID {episode['id']})",
        a.introduce(),
        b.introduce(),
        f'Same location: {LOCATION_VERDICT[same_location(a, b)]}',
    ]) + '\n'


def load_config(env=os.environ):
    """Read and validate configuration so a typo fails fast with a clear message."""
    def number(name, default, kind):
        raw = env.get(name, default)
        try:
            return kind(raw)
        except ValueError:
            raise ValueError(f'{name} must be {kind.__name__}, got {raw!r}') from None

    config = {
        'base_url': env.get('API_BASE_URL', DEFAULT_BASE_URL),
        'timeout': number('API_TIMEOUT', '15', float),
        'minimum': number('MIN_CHARACTERS', '30', int),
        'seed': number('RANDOM_SEED', env['RANDOM_SEED'], int) if env.get('RANDOM_SEED') else None,
        'out': Path(env.get('ARTIFACT_DIR', 'artifacts')),
    }
    if config['timeout'] <= 0:
        raise ValueError('API_TIMEOUT must be positive')
    return config


def main():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    try:
        config = load_config()
        config['out'].mkdir(parents=True, exist_ok=True)
        rng = random.Random(config['seed']) if config['seed'] is not None else None
        with RickMortyClient(config['base_url'], config['timeout']) as client:
            episode, (a, b) = select_pair(client, config['minimum'], rng)
        report = format_report(episode, a, b)
        (config['out'] / 'characters_introduction.txt').write_text(report, encoding='utf-8')
        print(report)
        return 0
    except Exception:
        log.exception('Character workflow failed')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
