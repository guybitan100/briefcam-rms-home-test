import logging
from urllib.parse import urlparse
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

log = logging.getLogger(__name__)

class ApiError(RuntimeError):
    pass

class NotFound(ApiError):
    pass

class RickMortyClient:
    def __init__(self, base_url, timeout=15):
        self.base = base_url.rstrip('/')
        self.timeout = timeout
        self.session = requests.Session()
        retries = Retry(total=2, backoff_factor=0.5, status_forcelist=[429, 502, 503, 504], allowed_methods={'GET'}, raise_on_status=False)
        self.session.mount('https://', HTTPAdapter(max_retries=retries))
        self.session.mount('http://', HTTPAdapter(max_retries=retries))

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.session.close()

    def get(self, url):
        if urlparse(url).netloc != urlparse(self.base).netloc or urlparse(url).scheme != urlparse(self.base).scheme:
            raise ApiError('Unexpected pagination host')
        try:
            response = self.session.get(url, timeout=self.timeout)
            if response.status_code == 404:
                raise NotFound(f'Not found: {url}')
            response.raise_for_status()
            return response.json()
        except (requests.RequestException, ValueError) as exc:
            raise ApiError(f'GET failed: {url}: {exc}') from exc

    def episodes(self):
        url = f'{self.base}/episode'
        seen = set()
        while url:
            if url in seen:
                raise ApiError('Pagination cycle detected')
            seen.add(url)
            data = self.get(url)
            yield from data['results']
            url = data['info']['next']

    def character(self, character_id):
        return self.get(f'{self.base}/character/{character_id}')

    def characters(self, ids):
        if not ids or len(set(ids)) != len(ids):
            raise ValueError('Expected distinct character IDs')
        result = self.get(f"{self.base}/character/{','.join(map(str, ids))}")
        rows = result if isinstance(result, list) else [result]
        by_id = {row['id']: row for row in rows}
        if set(by_id) != set(ids) or len(rows) != len(ids):
            raise ApiError('Unexpected character IDs returned')
        return [by_id[i] for i in ids]
