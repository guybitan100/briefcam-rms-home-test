"""ImagePage checks that need no public network.

The `ui` test drives real Chrome against a loopback server so the browser
synchronisation and screenshot logic is verified even when the public API is down.
"""
from functools import partial
from http.server import SimpleHTTPRequestHandler
import struct
import zlib
import pytest
from rms.image_page import ImagePage
from rms.models import Character


def png(width=8, height=8):
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    rows = b''.join(b'\x00' + b'\x30\x90\xe0' * width for _ in range(height))
    header = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header) + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b'')


class FakeElement:
    def __init__(self, ok=True):
        self.ok = ok

    def screenshot(self, path):
        if self.ok:
            open(path, 'wb').write(png())
        return self.ok


@pytest.mark.parametrize('name,prefix', [('Rick Sanchez', 'Rick_Sanchez-1-'), ('../../etc/passwd', 'etc_passwd-1-'), ('...', 'character-1-')])
def test_screenshot_filename_is_sanitized(tmp_path, character_data, name, prefix):
    character = Character.from_api(dict(character_data, name=name))
    path = ImagePage(driver=None).screenshot(FakeElement(), character, tmp_path / 'shots')
    assert path.parent == tmp_path / 'shots'
    assert path.name.startswith(prefix) and path.name.endswith('Z.png')
    assert path.stat().st_size > 0


def test_screenshot_failure_raises(tmp_path, character_data):
    with pytest.raises(RuntimeError):
        ImagePage(driver=None).screenshot(FakeElement(ok=False), Character.from_api(character_data), tmp_path)


@pytest.mark.ui
def test_image_page_local(browser, tmp_path, character_data, serve):
    (tmp_path / 'avatar.png').write_bytes(png(32, 32))
    base = serve(partial(SimpleHTTPRequestHandler, directory=str(tmp_path)))
    page = ImagePage(browser, timeout=10)
    image = page.open_image(f'{base}/avatar.png')
    assert browser.execute_script('return arguments[0].naturalWidth', image) == 32
    path = page.screenshot(image, Character.from_api(character_data), tmp_path / 'shots')
    assert path.read_bytes().startswith(b'\x89PNG')
