import logging
from urllib.parse import urlparse
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

log = logging.getLogger(__name__)
USER_AGENT = 'milestone-rms-automation/0.1'

class ApiError(RuntimeError):
    pass

class NotFound(ApiError):
    pass

class RickMortyClient:
    def __init__(self, base_url, timeout=15):
        self.base = base_url.rstrip('/')
        self.timeout = timeout
        self._origin = self._origin_of(self.base)
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': USER_AGENT, 'Accept': 'application/json'})
        # Bounded retries for idempotent GETs only; honours Retry-After on 429/503.
        retries = Retry(total=2, backoff_factor=0.5, status_forcelist=[429, 502, 503, 504],
                        allowed_methods={'GET'}, raise_on_status=False, respect_retry_after_header=True)
        adapter = HTTPAdapter(max_retries=retries)
        self.session.mount('https://', adapter)
        self.session.mount('http://', adapter)

    @staticmethod
    def _origin_of(url):
        parsed = urlparse(url)
        return parsed.scheme, parsed.netloc

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.session.close()

    def get(self, url):
        # Never follow a server-supplied URL (e.g. `info.next`) to another origin.
        if self._origin_of(url) != self._origin:
            raise ApiError(f'Refusing request to unexpected origin: {url}')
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
            try:
                results, url = data['results'], data['info']['next']
            except (KeyError, TypeError) as exc:
                raise ApiError(f'Unexpected episode page schema: {exc!r}') from exc
            if not isinstance(results, list):
                raise ApiError('Unexpected episode page schema: results is not a list')
            yield from results

    def character(self, character_id):
        return self.get(f'{self.base}/character/{character_id}')

    def characters(self, ids):
        if not ids or len(set(ids)) != len(ids):
            raise ValueError('Expected distinct character IDs')
        result = self.get(f"{self.base}/character/{','.join(map(str, ids))}")
        rows = result if isinstance(result, list) else [result]
        if not all(isinstance(row, dict) and 'id' in row for row in rows):
            raise ApiError('Unexpected character schema')
        by_id = {row['id']: row for row in rows}
        if set(by_id) != set(ids) or len(rows) != len(ids):
            raise ApiError('Unexpected character IDs returned')
        return [by_id[i] for i in ids]
