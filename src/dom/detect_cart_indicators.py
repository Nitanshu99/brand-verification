"""
Contains the function for the DOM-based cart detection.
"""

from utils.setup_logger import logger
import re

# --- E-commerce Keyword Indicators ---
# A list of common phrases. We will search for these in the text.
# We use regex word boundaries (\b) to avoid partial matches
# (e.g., "cart" in "cartoon").
CART_KEYWORD_PATTERNS = [
    r'\badd to cart\b',
    r'\badd to basket\b',
    r'\bshopping cart\b',
    r'\bmy cart\b',
    r'\bview cart\b',
    r'\bcheckout\b',
    r'\bproceed to checkout\b',
    r'\bbuy now\b',
]

# --- E-commerce Platform Signatures ---
# Common footprints left by e-commerce platforms [cite: brand-verification-readme.md]
PLATFORM_SIGNATURE_PATTERNS = [
    r'shopify',             # For "powered by shopify" or shopify.com links
    r'woocommerce',
    r'bigcommerce',
    r'magento',
    r'square\.site',        # Squarespace e-commerce
    r'myshopify\.com'
]

# Compile the regex patterns for efficiency
COMPILED_CART_PATTERNS = [
    re.compile(pattern, re.IGNORECASE) for pattern in CART_KEYWORD_PATTERNS
]
COMPILED_PLATFORM_PATTERNS = [
    re.compile(pattern, re.IGNORECASE) for pattern in PLATFORM_SIGNATURE_PATTERNS
]

def dom_detects_cart(extracted_text: str) -> bool:
    """
    Performs a simple DOM/text-based check for e-commerce indicators.
    
    This is a fast, non-LLM check that searches for common keywords
    and platform signatures.
    
    Returns:
        True if any cart indicator is found, False otherwise.
    """
    if not extracted_text:
        logger.debug("DOM detect: No extracted text provided.")
        return False
        
    # We don't need to lowercase the whole text, since our
    # compiled regex patterns use re.IGNORECASE.
    
    # 1. Check for cart keywords
    for pattern in COMPILED_CART_PATTERNS:
        if pattern.search(extracted_text):
            logger.debug(f"DOM detect: Found cart keyword via pattern: {pattern.pattern}")
            return True
            
    # 2. Check for e-commerce platform signatures
    for pattern in COMPILED_PLATFORM_PATTERNS:
        if pattern.search(extracted_text):
            logger.debug(f"DOM detect: Found platform signature via pattern: {pattern.pattern}")
            return True

    # 3. If nothing is found
    logger.debug("DOM detect: No cart or platform indicators found in text.")
    return False

if __name__ == "__main__":
    # Example for testing
    print("Testing DOM Cart Detector...")
    
    text_with_cart = "Welcome to my store. Product A. Price: $10. Add to Cart!"
    text_with_platform = "This site is powered by Shopify. View our products."
    text_no_cart = "This is a blog about products. Contact us for info."
    text_partial_match = "This cartoon character is named Art."
    
    print(f"Test 1 (Found): {dom_detects_cart(text_with_cart)}") # True
    print(f"Test 2 (Found): {dom_detects_cart(text_with_platform)}") # True
    print(f"Test 3 (Not Found): {dom_detects_cart(text_no_cart)}") # False
    print(f"Test 4 (Partial Match): {dom_detects_cart(text_partial_match)}") # False
    
    assert dom_detects_cart(text_with_cart) == True
    assert dom_detects_cart(text_with_platform) == True
    assert dom_detects_cart(text_no_cart) == False
    assert dom_detects_cart(text_partial_match) == False
    
    print("\nTest passed.")