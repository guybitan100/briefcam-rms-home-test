from pathlib import Path
from datetime import datetime, timezone
import re
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

IMAGE_LOADED = 'return arguments[0].complete && arguments[0].naturalWidth > 0 && arguments[0].naturalHeight > 0'


def screenshot_path(out, character, suffix='.png'):
    """`CHARACTER_NAME-ID-TIMESTAMP.png`, with the name made filesystem-safe."""
    safe = re.sub(r'[^\w.-]+', '_', character.name).strip('._') or 'character'
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    return Path(out) / f'{safe}-{character.id}-{stamp}{suffix}'


class ImagePage:
    def __init__(self, driver, timeout=15):
        self.driver = driver
        self.wait = WebDriverWait(driver, timeout)

    def open_image(self, url):
        """Navigate to the image and wait until it is displayed and decoded."""
        self.driver.get(url)

        def loaded(driver):
            for image in driver.find_elements(By.TAG_NAME, 'img'):
                if image.is_displayed() and driver.execute_script(IMAGE_LOADED, image):
                    return image
            return False
        return self.wait.until(loaded)

    def screenshot(self, image, character, out):
        path = screenshot_path(out, character)
        path.parent.mkdir(parents=True, exist_ok=True)
        if not image.screenshot(str(path)):
            raise RuntimeError('Screenshot failed')
        return path
