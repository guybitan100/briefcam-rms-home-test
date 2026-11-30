from pathlib import Path
from datetime import datetime, timezone
import re
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

class ImagePage:
    def __init__(self, driver, timeout=15):
        self.driver = driver
        self.timeout = timeout

    @property
    def wait(self):
        return WebDriverWait(self.driver, self.timeout)

    def open_image(self, url):
        self.driver.get(url)
        def loaded(driver):
            for image in driver.find_elements(By.TAG_NAME, 'img'):
                if image.is_displayed() and driver.execute_script('return arguments[0].complete && arguments[0].naturalWidth > 0 && arguments[0].naturalHeight > 0', image):
                    return image
            return False
        return self.wait.until(loaded)

    def screenshot(self, image, character, out):
        safe = re.sub(r'[^\w.-]+', '_', character.name).strip('._') or 'character'
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        path = Path(out) / f'{safe}-{character.id}-{stamp}.png'
        path.parent.mkdir(parents=True, exist_ok=True)
        if not image.screenshot(str(path)):
            raise RuntimeError('Screenshot failed')
        return path
