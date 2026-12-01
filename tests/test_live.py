import logging
import os
import pytest
from rms.api import NotFound
from rms.models import Character

@pytest.mark.live
def test_positive_api(client):
    character = Character.from_api(client.character(1))
    assert character.id == 1
    assert character.name and character.status and character.species and character.location
    assert character.image_url.startswith('https://')

@pytest.mark.live
def test_nonexistent_character(client):
    with pytest.raises(NotFound):
        client.character(999999999)

def attach_screenshot(path):
    try:
        import allure
    except ImportError:
        return  # Explicit no-Allure validation mode.
    allure.attach.file(str(path), name=path.name, attachment_type=allure.attachment_type.PNG)


@pytest.mark.live
@pytest.mark.ui
def test_character_image(client, browser, artifact_dir):
    from rms.image_page import ImagePage, screenshot_path
    character = Character.from_api(client.character(int(os.getenv('UI_CHARACTER_ID','1'))))
    page = ImagePage(browser)
    try:
        image = page.open_image(character.image_url)
        path = page.screenshot(image,character,artifact_dir)
        assert path.stat().st_size > 0
        attach_screenshot(path)
    except Exception:
        # Best effort: never let a screenshot error mask the original failure.
        try:
            failure = screenshot_path(artifact_dir, character, '-failure.png')
            if browser.save_screenshot(str(failure)):
                attach_screenshot(failure)
        except Exception:
            logging.exception('Could not capture failure screenshot')
        raise
