import logging
import os
import random
from pathlib import Path
from .api import RickMortyClient
from .models import Character, same_location

log = logging.getLogger(__name__)

def select_pair(client, minimum=30, rng=None):
    if minimum < 2:
        raise ValueError('Minimum must be at least 2')
    rng = rng if rng is not None else random.Random()
    eligible = []
    for episode in client.episodes():
        ids = list(dict.fromkeys(int(url.rstrip('/').split('/')[-1]) for url in episode['characters']))
        if len(ids) >= minimum:
            eligible.append((episode, ids))
    if not eligible:
        raise ValueError(f'No episode has at least {minimum} characters')
    episode, ids = rng.choice(eligible)
    selected = rng.sample(ids, 2)
    log.info('Episode %s; character IDs %s', episode['id'], selected)
    return episode, [Character.from_api(row) for row in client.characters(selected)]


def main():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    try:
        out = Path(os.getenv('ARTIFACT_DIR', 'artifacts'))
        out.mkdir(parents=True, exist_ok=True)
        seed = os.getenv('RANDOM_SEED')
        with RickMortyClient(os.getenv('API_BASE_URL', 'https://rickandmortyapi.com/api'), float(os.getenv('API_TIMEOUT', '15'))) as client:
            episode, (a, b) = select_pair(client, int(os.getenv('MIN_CHARACTERS', '30')), random.Random(int(seed)) if seed else None)
        result = same_location(a, b)
        report = f"Episode: {episode['name']} (ID {episode['id']})\n{a.introduce()}\n{b.introduce()}\nSame location: { {True:'yes', False:'no', None:'unknown'}[result]}\n"
        (out / 'characters_introduction.txt').write_text(report, encoding='utf-8')
        print(report)
        return 0
    except Exception:
        log.exception('Character workflow failed')
        return 1

if __name__ == '__main__':
    raise SystemExit(main())
