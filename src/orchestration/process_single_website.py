"""
Contains the function for processing a single, individual website
through the full verification pipeline using SeleniumBase.
"""

import os
import re
from urllib.parse import urlparse
from utils.setup_logger import logger

from src.scraping.scrape_page import scrape_website
from src.scraping.extract_content import extract_relevant_text

# --- FIX: Import the upgraded extraction function ---
from src.dom.detect_cart_indicators import extract_cart_signals
# --------------------------------------------------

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
        safe_filename = re.sub(r'[^a-zA-Z0-9_-]', '_', url) + ".html"
        filepath = os.path.join(HTML_DEBUG_DIR, safe_filename)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html_content)
        logger.debug(f"Saved debug HTML for {url} to {filepath}")
    except Exception as e:
        logger.error(f"Failed to save debug HTML for {url}: {e}")


def process_single_website(
    row: dict,
    official_domains: list[str] | None = None,
    cached_scrape_result: tuple | None = None 
) -> tuple[int, str]:
    """
    Runs a single URL through the entire verification pipeline.
    """
    
    url = row[INTERNAL_URL_COL]
    brand_name = row[INTERNAL_BRAND_COL]
    
    logger.info(f"Processing website: {url}")

    is_unreachable = False
    did_redirect = False
    llm_brand_response = {"error": "Not run"}
    llm_cart_response = {"error": "Not run"}

    try:
        # --- Step 1: Scrape (Cache or New) ---
        if cached_scrape_result:
            logger.info(f"Using cached scrape result for {url}")
            is_reachable, did_redirect, final_url, html_content = cached_scrape_result
        else:
            is_reachable, did_redirect, final_url, html_content = scrape_website(url)
        
        if not is_reachable:
            is_unreachable = True
            flag, reason = apply_decision_matrix(
                is_unreachable=is_unreachable, did_redirect=did_redirect,
                llm_brand_response=llm_brand_response,
                llm_cart_response=llm_cart_response
            )
            return (flag, finalize_reason(reason))

        if did_redirect:
            flag, reason = apply_decision_matrix(
                is_unreachable=is_unreachable, did_redirect=did_redirect,
                llm_brand_response=llm_brand_response,
                llm_cart_response=llm_cart_response
            )
            return (flag, finalize_reason(reason))
            
        # --- Step 2: Extract Text & Signals ---
        extracted_text = extract_relevant_text(html_content or "")
        
        # --- FIX: Run the 4-Level Cart Detection ---
        cart_evidence = extract_cart_signals(html_content or "")
        
        if html_content:
            _save_html_for_debugging(url, html_content)

        # --- Step 3: Augment Cart Content for LLM ---
        # This now includes the specific "L1", "L2", "L3", "L4" evidence logs
        augmented_cart_content = ""
        if cart_evidence:
             augmented_cart_content = (
                 f"SYSTEM_DETECTED_CART_EVIDENCE:\n{cart_evidence}\n\n"
                 f"PAGE_TEXT_CONTENT:\n{extracted_text}"
             )
        else:
             augmented_cart_content = extracted_text

        # --- Step 4: LLM Verification (Brand) ---
        final_domain = urlparse(final_url).netloc
        
        brand_llm_json_str = llm_verify_brand_legitimacy(
            brand_name=brand_name,
            url=final_url,
            domain=final_domain,
            content=extracted_text, # Brand check uses clean text
            official_domains=official_domains
        )
        llm_brand_response = parse_llm_json_response(brand_llm_json_str, final_url)
        
        # --- Step 5: LLM Verification (Cart) ---
        cart_llm_json_str = llm_verify_cart_functionality(
            url=final_url,
            content=augmented_cart_content # Cart check uses augmented evidence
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
    
    final_reason = finalize_reason(reason)
    logger.info(f"Result for {url}: Flag={flag}, Reason='{final_reason}'")
    
    return (flag, final_reason)