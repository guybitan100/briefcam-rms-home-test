import os
from pathlib import Path
import pytest
from rms.api import RickMortyClient

@pytest.fixture
def client():
    with RickMortyClient(os.getenv('API_BASE_URL', 'https://rickandmortyapi.com/api'), float(os.getenv('API_TIMEOUT','15'))) as c:
        yield c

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
    import json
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
