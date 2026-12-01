"""Browser-based end-to-end checks for the score service."""

import logging
import re
import sys

from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

LOGGER = logging.getLogger(__name__)
WAIT_SECONDS = 10
APPLICATION_URL = "http://localhost:8777"


def test_scores_service(application_url):
    """Return whether the score service displays a whole number from 1 to 1000."""
    if not isinstance(application_url, str) or not application_url.strip():
        LOGGER.error("The application URL must be a non-empty string.")
        return False

    driver = None
    passed = False
    try:
        driver = webdriver.Chrome()
        driver.set_page_load_timeout(WAIT_SECONDS)
        driver.get(application_url)
        score_element = WebDriverWait(driver, WAIT_SECONDS).until(
            EC.presence_of_element_located((By.ID, "score"))
        )
        score_text = score_element.text.strip()
        if re.fullmatch(r"[0-9]+", score_text) is None:
            LOGGER.error("The score element does not contain a whole number.")
        else:
            try:
                score = int(score_text)
            except ValueError:
                LOGGER.error("The score element does not contain a valid score.")
            else:
                passed = 1 <= score <= 1000
                if not passed:
                    LOGGER.error("The score is outside the range 1 to 1000.")
    except TimeoutException:
        LOGGER.error("The score page or score element did not load in time.")
    except WebDriverException:
        LOGGER.error("Could not navigate to or inspect the score service.")
    finally:
        if driver is not None:
            try:
                driver.quit()
            except WebDriverException:
                LOGGER.error("Could not close the browser after the score check.")
                passed = False

    return passed


def main_function():
    """Run the score-service check and exit with a success or failure status."""
    try:
        passed = test_scores_service(APPLICATION_URL)
    except Exception:
        LOGGER.exception("The score-service check failed unexpectedly.")
        sys.exit(-1)

    sys.exit(0 if passed else -1)


if __name__ == "__main__":
    main_function()
