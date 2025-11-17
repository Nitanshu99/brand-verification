"""
Contains the function for applying the final decision logic
based on all collected data points.

This is the simplified version that BYPASSES the DOM check
and relies only on the multi-lingual LLM.
"""

from utils.setup_logger import logger
from config import settings

# --- Reason Codes (from config/prompts.py and README) ---
REASON_PASS = "Pass: legitimate with cart"
REASON_REDIRECT = "Website redirects"
REASON_UNREACHABLE = "Unreachable website"
REASON_NOT_LEGITIMATE = "Not legitimate brand"
REASON_UNAUTHORIZED = "Unauthorized seller"
REASON_UNSPECIFIED = "Flagged for manual review"
REASON_NO_CART = "No cart functionality"
REASON_LLM_ERROR = "LLM or parsing error"
# REASON_DOM_MISSED (Removed)
# REASON_FAKE_CART (Removed)

def apply_decision_matrix(
    is_unreachable: bool,
    did_redirect: bool,
    # --- FIX: REMOVED dom_found_cart ---
    llm_brand_response: dict,
    llm_cart_response: dict
) -> tuple[int, str]:
    """
    Applies the simplified (LLM-Only) decision matrix.
    
    Args:
        is_unreachable: bool from scrape_website
        did_redirect: bool from scrape_website
        llm_brand_response: Parsed JSON dict from llm_verify_brand
        llm_cart_response: Parsed JSON dict from llm_verify_cart
        
    Returns:
        A tuple of (flag_value, reason_string)
    """
    logger.debug("Applying simplified (LLM-Only) decision matrix...")

    # --- Rule 1: Handle pre-check failures (Unreachable) ---
    if is_unreachable:
        return (1, REASON_UNREACHABLE)

    # --- Rule 2: Handle pre-check failures (Redirects) ---
    if did_redirect:
        return (1, REASON_REDIRECT)

    # --- Check for LLM Errors ---
    if "error" in llm_brand_response or "error" in llm_cart_response:
        logger.warning(f"Flagging due to LLM error. Brand: "
                       f"{llm_brand_response.get('error', 'OK')}, "
                       f"Cart: {llm_cart_response.get('error', 'OK')}")
        return (1, REASON_LLM_ERROR)

    # --- Extract LLM Decisions (using confidence threshold) ---
    threshold = settings.CONFIDENCE_THRESHOLD
    
    llm_confirms_brand = (
        llm_brand_response.get("is_legitimate", False) and
        llm_brand_response.get("confidence", 0) >= threshold
    )
    
    llm_confirms_cart = (
        llm_cart_response.get("has_functional_cart", False) and
        llm_cart_response.get("confidence", 0) >= threshold
    )

    # --- Rule 3: Check Brand Legitimacy ---
    if not llm_confirms_brand:
        reason = REASON_UNAUTHORIZED \
            if llm_brand_response.get("relationship_type") == "unauthorized" \
            else REASON_NOT_LEGITIMATE
        return (1, reason)

    # --- Rule 4: Check Cart (LLM-Only) ---
    if not llm_confirms_cart:
        return (1, REASON_NO_CART)
        
    # --- PASS CONDITION ---
    # If we are here, then:
    # 1. Not unreachable (checked)
    # 2. No redirect (checked)
    # 3. Brand is legitimate (checked)
    # 4. LLM confirmed cart (checked)
    return (0, REASON_PASS)


if __name__ == "__main__":
    # Example for testing
    print("Testing Simplified Decision Matrix (LLM-Only)...")

    # Test 1: Perfect Pass
    res = apply_decision_matrix(
        is_unreachable=False, did_redirect=False,
        llm_brand_response={"is_legitimate": True, "confidence": 0.9},
        llm_cart_response={"has_functional_cart": True, "confidence": 0.9}
    )
    print(f"Test 1 (Pass): {res}")
    assert res == (0, REASON_PASS)

    # Test 2: Redirect
    res = apply_decision_matrix(
        is_unreachable=False, did_redirect=True,
        llm_brand_response={}, llm_cart_response={}
    )
    print(f"Test 2 (Redirect): {res}")
    assert res == (1, REASON_REDIRECT)

    # Test 3: Unreachable
    res = apply_decision_matrix(
        is_unreachable=True, did_redirect=False,
        llm_brand_response={}, llm_cart_response={}
    )
    print(f"Test 3 (Unreachable): {res}")
    assert res == (1, REASON_UNREACHABLE)

    # Test 4: Not Legitimate
    res = apply_decision_matrix(
        is_unreachable=False, did_redirect=False,
        llm_brand_response={"is_legitimate": False, "confidence": 0.9, "relationship_type": "unauthorized"},
        llm_cart_response={"has_functional_cart": True, "confidence": 0.9}
    )
    print(f"Test 4 (Not Legit): {res}")
    assert res == (1, REASON_UNAUTHORIZED)
    
    # Test 5: No Cart
    res = apply_decision_matrix(
        is_unreachable=False, did_redirect=False,
        llm_brand_response={"is_legitimate": True, "confidence": 0.9},
        llm_cart_response={"has_functional_cart": False, "confidence": 0.9}
    )
    print(f"Test 5 (No Cart): {res}")
    assert res == (1, REASON_NO_CART)

    # Test 6: Low Confidence (Brand)
    res = apply_decision_matrix(
        is_unreachable=False, did_redirect=False,
        llm_brand_response={"is_legitimate": True, "confidence": 0.5}, # Fails threshold
        llm_cart_response={"has_functional_cart": True, "confidence": 0.9}
    )
    print(f"Test 8 (Low Brand Confidence): {res}")
    assert res == (1, REASON_NOT_LEGITIMATE)
    
    # Test 7: Low Confidence (Cart)
    res = apply_decision_matrix(
        is_unreachable=False, did_redirect=False,
        llm_brand_response={"is_legitimate": True, "confidence": 0.9},
        llm_cart_response={"has_functional_cart": True, "confidence": 0.5} # Fails threshold
    )
    print(f"Test 9 (Low Cart Confidence): {res}")
    assert res == (1, REASON_NO_CART)

    print("\nAll tests passed.")