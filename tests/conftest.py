from contextlib import ExitStack, contextmanager
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
from threading import Thread
import pytest
from rms.api import RickMortyClient
from rms.main import load_config


@pytest.fixture
def client():
    config = load_config()
    with RickMortyClient(config['base_url'], config['timeout']) as c:
        yield c


@contextmanager
def _serving(handler):
    server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f'http://127.0.0.1:{server.server_port}'
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


@pytest.fixture
def serve():
    """Start a loopback HTTP server for a handler class; returns its base URL. Always shut down."""
    with ExitStack() as stack:
        yield lambda handler: stack.enter_context(_serving(handler))

@pytest.fixture
def character_data():
    return {'id': 1, 'name': 'Example Character', 'status': 'Alive', 'species': 'Human', 'location': {'name':'Earth', 'url':'https://example.test/location/1'}, 'image':'https://example.test/image.png'}

@pytest.fixture
def browser():
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service
    options = webdriver.ChromeOptions()
    if os.getenv('HEADLESS','true').lower() == 'true':
        options.add_argument('--headless=new')
    options.add_argument('--disable-dev-shm-usage')
    if os.getenv('CHROME_NO_SANDBOX','false').lower() == 'true':
        options.add_argument('--no-sandbox')
    if os.getenv('CHROME_BINARY'):
        options.binary_location = os.environ['CHROME_BINARY']
    service = Service(os.environ['CHROMEDRIVER']) if os.getenv('CHROMEDRIVER') else Service()
    driver = webdriver.Chrome(service=service, options=options)
    try:
        driver.set_page_load_timeout(30)
        yield driver
    finally:
        driver.quit()

@pytest.fixture
def artifact_dir():
    path = Path(os.getenv('ARTIFACT_DIR','artifacts')) / 'screenshots'
    path.mkdir(parents=True, exist_ok=True)
    return path


def pytest_deselected(items):
    # Capture deselection independently of JUnit (which only lists selected cases).
    if items:
        config = items[0].config
        config._rms_deselected = getattr(config, '_rms_deselected', 0) + len(items)


def pytest_sessionfinish(session, exitstatus):
    path = os.getenv('RMS_RUN_METADATA')
    if path:
        Path(path).write_text(json.dumps({'deselected': getattr(session.config, '_rms_deselected', 0),
                                        'pytest_exit': int(exitstatus)}) + '\n')


@pytest.fixture(autouse=True)
def _allure_suite(request):
    """Group results in the Allure report by dependency: offline, live API or live UI."""
    try:
        import allure
    except ImportError:
        yield  # Explicit no-Allure validation mode.
        return
    node = request.node
    if node.get_closest_marker('live'):
        scope = 'Live UI' if node.get_closest_marker('ui') else 'Live API'
    elif node.get_closest_marker('ui'):
        scope = 'Local UI'
    else:
        scope = 'Offline'
    allure.dynamic.parent_suite(scope)
    allure.dynamic.suite(node.module.__name__.removeprefix('tests.'))
    yield
