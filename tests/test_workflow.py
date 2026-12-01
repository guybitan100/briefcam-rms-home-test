import json
from http.server import BaseHTTPRequestHandler
from rms.main import main


def test_end_to_end_local(tmp_path, monkeypatch, character_data, serve):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            base = f'http://127.0.0.1:{self.server.server_port}/api'
            if self.path == '/api/episode':
                result = {'results': [{'id': 1, 'name': 'Fixture episode', 'characters': [f'{base}/character/{i}' for i in range(1, 31)]}],
                          'info': {'next': f'{base}/episode?page=2'}}
            elif self.path == '/api/episode?page=2':
                result = {'results': [], 'info': {'next': None}}
            else:
                result = [dict(character_data, id=int(i), name=f'Fixture {i}') for i in self.path.rsplit('/', 1)[-1].split(',')]
            body = json.dumps(result).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    monkeypatch.setenv('API_BASE_URL', f'{serve(Handler)}/api')
    monkeypatch.setenv('ARTIFACT_DIR', str(tmp_path))
    monkeypatch.setenv('RANDOM_SEED', '42')
    assert main() == 0
    text = (tmp_path / 'characters_introduction.txt').read_text()
    assert 'Episode: Fixture episode' in text and 'Same location: yes' in text
    assert text.count('I am Fixture') == 2
