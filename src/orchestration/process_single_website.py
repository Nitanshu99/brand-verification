"""
Contains the function for processing a single, individual website
through the full verification pipeline using SeleniumBase.
"""

import os
from urllib.parse import urlparse
from utils.setup_logger import logger

# --- NEW SeleniumBase Scraper ---
from src.scraping.scrape_page import scrape_website
from src.scraping.extract_content import extract_relevant_text
from src.dom.parse_html_structure import extract_cart_signals
from src.llm.verify_brand import llm_verify_brand_legitimacy
from src.llm.verify_cart import llm_verify_cart_functionality
from src.llm.parse_llm_output import parse_llm_json_response

from src.decision.apply_decision_matrix import apply_decision_matrix, REASON_LLM_ERROR
from src.decision.generate_reason import finalize_reason
from src.excel.read_excel import INTERNAL_URL_COL, INTERNAL_BRAND_COL

HTML_DEBUG_DIR = "logs/html_debug"
os.makedirs(HTML_DEBUG_DIR, exist_ok=True)

def _save_html_for_debugging(url: str, html_content: str):
    """Saves the raw HTML content to a debug file."""
    try:
        import re
        safe_filename = re.sub(r'[^a-zA-Z0-9_-]', '_', url) + ".html"
        filepath = os.path.join(HTML_DEBUG_DIR, safe_filename)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html_content)
    except Exception:
        pass

def process_single_website(
    row: dict,
    official_domains: list[str] | None = None,
    cached_scrape_result: tuple | None = None # --- FIX: Accept cached result
) -> tuple[int, str]:
    """
    Runs a single URL through the entire verification pipeline.
    Uses cached_scrape_result if provided to avoid re-scraping.
    """
    
    url = row[INTERNAL_URL_COL]
    brand_name = row[INTERNAL_BRAND_COL]
    
    logger.info(f"Processing website: {url}")

    is_unreachable = False
    did_redirect = False
    llm_brand_response = {"error": "Not run"}
    llm_cart_response = {"error": "Not run"}

    try:
        # --- Step 1: Get Scraping Data (Cache or New) ---
        if cached_scrape_result:
            logger.info(f"Using cached scrape result for {url}")
            is_reachable, did_redirect, final_url, html_content = cached_scrape_result
        else:
            logger.info(f"No cache found. Scraping {url}...")
            is_reachable, did_redirect, final_url, html_content = scrape_website(url)
        
        # Check for scraping failures
        if not is_reachable:
            is_unreachable = True
            flag, reason = apply_decision_matrix(
                is_unreachable=is_unreachable, did_redirect=did_redirect,
                llm_brand_response=llm_brand_response,
                llm_cart_response=llm_cart_response
            )
            return (flag, finalize_reason(reason))

        # Check for redirects
        if did_redirect:
            flag, reason = apply_decision_matrix(
                is_unreachable=is_unreachable, did_redirect=did_redirect,
                llm_brand_response=llm_brand_response,
                llm_cart_response=llm_cart_response
            )
            return (flag, finalize_reason(reason))
            
        # --- Step 2: Extract Text & Cart Signals ---
        extracted_text = extract_relevant_text(html_content or "")
        cart_signals_html = extract_cart_signals(html_content or "")

        if html_content:
            _save_html_for_debugging(url, html_content)

        # --- Step 3: LLM Context Augmentation ---
        augmented_cart_content = ""
        if cart_signals_html:
             augmented_cart_content = f"HIGH_CONFIDENCE_CART_HTML_SNIPPETS:\n{cart_signals_html}\n\nREMAINING_PAGE_CONTENT_TEXT:\n{extracted_text}"
        else:
             augmented_cart_content = extracted_text

        # --- Step 4: LLM Verification (Brand) ---
        final_domain = urlparse(final_url).netloc
        
        brand_llm_json_str = llm_verify_brand_legitimacy(
            brand_name=brand_name,
            url=final_url,
            domain=final_domain,
            content=extracted_text, 
            official_domains=official_domains
        )
        llm_brand_response = parse_llm_json_response(brand_llm_json_str, final_url)
        
        # --- Step 5: LLM Verification (Cart) ---
        cart_llm_json_str = llm_verify_cart_functionality(
            url=final_url,
            content=augmented_cart_content 
        )
        llm_cart_response = parse_llm_json_response(cart_llm_json_str, final_url)

        # --- Step 6: Apply Decision Matrix ---
        flag, reason = apply_decision_matrix(
            is_unreachable=is_unreachable,
            did_redirect=did_redirect,
            llm_brand_response=llm_brand_response,
            llm_cart_response=llm_cart_response
        )

    except Exception as e:
        logger.error(f"A critical error occurred while processing {url}: {e}", exc_info=True)
        flag = 1
        reason = REASON_LLM_ERROR
    
    # --- Step 7: Finalize Reason ---
    final_reason = finalize_reason(reason)
    logger.info(f"Result for {url}: Flag={flag}, Reason='{final_reason}'")
    
    return (flag, final_reason)