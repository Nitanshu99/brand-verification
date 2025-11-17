"""
Manages the SeleniumBase driver instance for the application.

This file initializes (starts) and closes (stops) the
"stealth" browser (using Undetected-Chromedriver) that
the rest of the application will use for scraping.
"""

from selenium.webdriver.remote.webdriver import WebDriver
from seleniumbase import Driver
from config import settings
from utils.setup_logger import logger

# --- Global Browser Singleton ---
# We keep the driver in a global variable so it's only loaded
# into memory *once*.
#
# FIX: We use the base 'WebDriver' class from selenium for type hinting.
browser_driver: WebDriver | None = None
# --------------------------------

def get_browser_driver() -> WebDriver:
    """
    Initializes and returns a single, shared SeleniumBase Driver instance.
    
    If the driver is already running, returns the existing one.
    
    - uc=True: Activates "Undetected-Chromedriver" mode for stealth.
    - headless=False: Opens a visible browser, which your report
      noted is required for the CAPTCHA clicker to work.
    """
    global browser_driver
    if browser_driver is not None:
        return browser_driver

    logger.info("Initializing SeleniumBase browser driver in UC mode...")
    
    try:
        # This will automatically download and cache the correct driver
        # We CALL the 'Driver' function from seleniumbase here:
        browser_driver = Driver(
            uc=True, 
            headless=settings.HEADLESS,
            page_load_strategy="eager" # Doesn't wait for all images/css
        )
        
        # This assert statement proves to Pylance that browser_driver
        # is no longer None, fixing the "reportOptionalMemberAccess" error.
        assert browser_driver is not None

        # Set a page load timeout.
        browser_driver.set_page_load_timeout(settings.TIMEOUT_SECONDS)
        
        logger.info("SeleniumBase driver initialized successfully.")
        return browser_driver
        
    except Exception as e:
        logger.error(f"Failed to initialize SeleniumBase driver: {e}")
        logger.error("Please ensure Google Chrome is installed on this machine.")
        raise

def close_browser_driver():
    """
    Closes the global browser driver instance if it's open.
    """
    global browser_driver
    if browser_driver is not None:
        logger.info("Shutting down SeleniumBase browser driver...")
        browser_driver.quit()
        browser_driver = None