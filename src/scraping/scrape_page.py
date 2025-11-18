"""
Contains the primary website scraping function.

This function uses the SeleniumBase driver to open a page,
handle CAPTCHAs, and extract the final HTML source.
"""

# 1. Standard Library Imports
import time
from socket import timeout as SocketTimeoutError

# 2. Third-Party Imports
# --- FIX: Add all necessary network-level exceptions ---
from urllib3.exceptions import ReadTimeoutError, MaxRetryError, NameResolutionError
from requests.exceptions import ConnectionError
# ----------------------------------------------------
from selenium.common.exceptions import WebDriverException, TimeoutException
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By

# 3. Local Application Imports
from config import settings
from utils.setup_logger import logger
from utils.compare_domains import are_domains_related
from src.scraping.driver_manager import get_browser_driver, close_browser_driver
from utils.format_url import normalize_url


def scrape_website(url: str) -> tuple[bool, bool, str, str | None]:
    """
    Uses SeleniumBase to load a page, handle redirects, click CAPTCHAs,
    and get the final page source.
    
    This one function replaces the old check_reachability, check_redirect, 
    and fetch_html.
    
    Returns:
        A tuple of (is_reachable, did_redirect, final_url, page_html_content)
        - is_reachable (bool): False if the page timed out or connection failed.
        - did_redirect (bool): True if the final URL is on a different domain.
        - final_url (str): The URL of the page after all redirects.
        - page_html_content (str | None): The raw HTML of the page, or None on failure.
    """
    
    driver = None
    try:
        driver = get_browser_driver()
        normalized_url = normalize_url(url)

        # --- BLOCK 1: Initial Page Load ---
        # This block catches fatal errors during the .get() call itself.
        try:
            driver.get(normalized_url)
            time.sleep(settings.REQUEST_DELAY_SECONDS) # Polite wait
        
        # --- UPDATED EXCEPTION HANDLING for driver.get() ---
        except (
            WebDriverException, 
            ReadTimeoutError, 
            SocketTimeoutError, 
            TimeoutException,
            MaxRetryError,      # Catches DNS/Max Retry failures
            ConnectionError,    # Catches failed-to-resolve failures
            NameResolutionError # Catches DNS failures
        ) as e:
            # This block now catches all known fatal connection/driver errors
            logger.error(f"Fatal error during initial page load for {url}: {e}")
            try:
                close_browser_driver()
                logger.warning("Attempted to cleanly close crashed driver session.")
            except Exception as restart_e:
                logger.error(f"Failed to cleanly close driver after critical error: {restart_e}")
            
            return (False, False, url, None) # Unreachable
        # ------------------------------------

        # --- BLOCK 2: CAPTCHA Click (Non-fatal) ---
        try:
            driver.uc_gui_click_captcha()  # type: ignore[attr-defined]
            logger.info(f"Successfully clicked CAPTCHA for {url}. Waiting...")
            time.sleep(2) 
        except Exception:
            pass # No CAPTCHA found, normal case.
        # ------------------------------------

        # --- BLOCK 3: Error Page Check (Immediate Fail) ---
        final_url = driver.current_url
        page_html = ""
        try:
            # Get the page source *after* the CAPTCHA click
            page_html = driver.page_source
        except (WebDriverException, ReadTimeoutError, SocketTimeoutError) as e:
             logger.error(f"Fatal error getting page source for {url}: {e}")
             close_browser_driver()
             return (False, False, url, None) # Unreachable

        if page_html and ("Privacy error" in page_html or "net::ERR_" in page_html or "This site can’t be reached" in page_html or "ERR_CERT_COMMON_NAME_INVALID" in page_html):
            logger.error(f"Detected browser error page for {url}. Flagging as unreachable.")
            return (False, False, url, None) 

        if not page_html:
            logger.warning(f"Selenium got empty page source for {url}")
            return (False, False, url, None) # Unreachable
        # ------------------------------------

        # --- BLOCK 4: Dynamic Content Wait (Non-fatal warning) ---
        try:
            logger.debug(f"Waiting for dynamic content to load for {url}...")
            wait = WebDriverWait(driver, settings.TIMEOUT_SECONDS) 
            wait.until(EC.any_of(
                EC.presence_of_element_located((By.TAG_NAME, "footer")),
                EC.presence_of_element_located((By.TAG_NAME, "main")),
                EC.presence_of_element_located((By.ID, "app")),
                EC.presence_of_element_located((By.ID, "root"))
            ))
            logger.debug(f"Dynamic content (footer, main, or #app) loaded for {url}.")
        except TimeoutException:
            logger.warning(f"Dynamic content wait timed out for {url} after {settings.TIMEOUT_SECONDS} seconds. Page may be incomplete.")
        except (WebDriverException, ReadTimeoutError, SocketTimeoutError) as e:
            # Catch rare case where driver crashes *during* the wait
            logger.error(f"Fatal error during dynamic wait for {url}: {e}")
            close_browser_driver()
            return (False, False, url, None) # Unreachable
        # ------------------------------------
        
        # 7. Check for redirect
        did_redirect = not are_domains_related(url, final_url)
        
        return (True, did_redirect, final_url, page_html)
    
    except Exception as e:
        # A final global catch-all for unexpected errors (e.g., get_browser_driver fails)
        logger.error(f"An unexpected global error occurred in scrape_website for {url}: {e}")
        if driver: # Attempt to close if driver was initialized
            close_browser_driver()
        return (False, False, url, None)