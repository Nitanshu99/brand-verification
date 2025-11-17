"""
Contains the primary website scraping function.

This function uses the SeleniumBase driver to open a page,
handle CAPTCHAs, and extract the final HTML source.
"""

import time
from selenium.common.exceptions import WebDriverException, TimeoutException
from config import settings
from utils.setup_logger import logger
from utils.compare_domains import are_domains_related
from src.scraping.driver_manager import get_browser_driver

# --- NEW IMPORT ---
# We must import the function that adds "https://""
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
    try:
        driver = get_browser_driver()
        
        # --- THIS IS THE FIX ---
        # We must normalize the URL to add "https://""
        # This solves the "invalid argument" error.
        normalized_url = normalize_url(url)
        # -----------------------

        # 1. Open the URL (using the normalized version)
        driver.get(normalized_url)
        
        # 2. Be "polite" and wait (as per your report's "resilience" section)
        time.sleep(settings.REQUEST_DELAY_SECONDS)
        
        # 3. Handle Active Challenges (Cloudflare Turnstile)
        # As per your report, this clicks the "Verify you are human" box.
        # It will only work if headless=False (set in settings.py)
        try:
            # uc_gui_click_captcha() will raise an exception if it can't
            # find the CAPTCHA, so we wrap it in a try...pass.
            driver.uc_gui_click_captcha()  # type: ignore[attr-defined]
            logger.info(f"Successfully clicked CAPTCHA for {url}. Waiting...")
            # Give the browser time to solve the challenge
            time.sleep(settings.REQUEST_DELAY_SECONDS + 2)
        except Exception:
            pass # No CAPTCHA found, which is the normal case.
        
        # 4. Get final URL and page source
        final_url = driver.current_url
        page_html = driver.page_source
        
        if not page_html:
            logger.warning(f"Selenium got empty page source for {url}")
            return (False, False, url, None) # Unreachable
            
        # 5. Check if it was an unrelated redirect
        # We compare the *original* non-normalized URL to the final one
        did_redirect = not are_domains_related(url, final_url)
        
        return (True, did_redirect, final_url, page_html)

    except TimeoutException:
        logger.warning(f"Selenium page load timed out for: {url}")
        return (False, False, url, None) # Unreachable
        
    except WebDriverException as e:
        # This catches "net::ERR_CONNECTION_REFUSED", "net::ERR_NAME_NOT_RESOLVED" etc.
        # This also catches "invalid argument" if the URL is bad.
        logger.error(f"Selenium error processing {url}: {e}")
        return (False, False, url, None) # Unreachable