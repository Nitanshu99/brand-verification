"""
Contains the function for the DOM-based cart detection and signal extraction.
Implements the 4-Level Cart Detection Strategy:
1. Standard (IDs/Classes)
2. Accessible (ARIA/Text)
3. Platform (Signatures)
4. Dynamic (JS/Window objects)
"""

from bs4 import BeautifulSoup
from utils.setup_logger import logger
import re

# --- Level 2 & 3: Keywords & Platforms ---
CART_KEYWORD_PATTERNS = [
    r'\badd to cart\b', r'\badd to basket\b', r'\bshopping cart\b', r'\bmy cart\b', 
    r'\bview cart\b', r'\bcheckout\b', r'\bbuy now\b',
    r'\bmon panier\b', r'\bajouter au panier\b', r'\bvoir le panier\b', r'\bcommander\b',
    r'\bwarenkorb\b', r'\bin den warenkorb\b', r'\bkasse\b',
    r'\bmi cesta\b', r'\bcarrello\b', r'\bcarrinho\b', r'\bcomprar\b',
    r'\bostoskori\b', r'\blisää ostoskoriin\b', # Finnish
    r'\btill kassan\b', r'\bvarukorg\b', # Swedish
    r'\bbasket\b', r'\bbag\b'
]

PLATFORM_SIGNATURE_PATTERNS = [
    r'shopify', r'woocommerce', r'bigcommerce', r'magento',
    r'square\.site', r'myshopify\.com', r'jetshop', r'prestashop',
    r'salesforce', r'vtex', r'wix'
]

# --- Level 4: Deep/Dynamic Patterns (New) ---
# Regex to find common e-commerce JS objects and events
JS_CART_PATTERNS = [
    r'window\.Shopify\.cart',
    r'window\.woocommerce_params',
    r'drupalSettings\.commerce',
    r'fbq\([\'"]track[\'"],\s*[\'"]AddToCart[\'"]\)', # Facebook Pixel AddToCart
    r'gtag\([\'"]event[\'"],\s*[\'"]add_to_cart[\'"]\)', # Google Analytics AddToCart
    r'cart\s*[:=]\s*\{',   # Generic JS cart object
    r'items\s*:\s*\[',     # Common JSON cart structure
    r'["\']cart["\']\s*:', # JSON key
    r'productLists'        # Jetshop specific (from 24shop.fi analysis)
]

# Regex for "Add to Cart" URL parameters
URL_ACTION_PATTERNS = [
    r'[?&]add-to-cart=',
    r'[?&]action=add',
    r'/cart/add',
    r'/checkout/cart/add'
]

# Compile regex for efficiency
COMPILED_CART_KEYWORDS = [re.compile(p, re.IGNORECASE) for p in CART_KEYWORD_PATTERNS]
COMPILED_PLATFORMS = [re.compile(p, re.IGNORECASE) for p in PLATFORM_SIGNATURE_PATTERNS]
COMPILED_JS_PATTERNS = [re.compile(p, re.IGNORECASE) for p in JS_CART_PATTERNS]
COMPILED_URL_ACTIONS = [re.compile(p, re.IGNORECASE) for p in URL_ACTION_PATTERNS]


def extract_cart_signals(html_content: str) -> str:
    """
    Scans HTML for all 4 levels of cart evidence and returns a readable summary.
    """
    if not html_content:
        return ""
    
    evidence = []
    seen_evidence = set()

    try:
        soup = BeautifulSoup(html_content, 'lxml')
        
        # --- Level 1: Standard HTML Selectors (IDs/Classes) ---
        # Expanded list of high-confidence selectors
        L1_SELECTORS = [
            'div[data-block="minicart"]', '#minicart', '.minicart', 
            '#cart', '.cart', '#shopping-cart', '.shopping-cart',
            '#bag', '.bag', '.header-cart', '.cart-trigger',
            '.showcart', '.cart-icon', '.basket-icon',
            'button[name="add"]', '.add-to-cart', '.btn-cart',
            '[data-testid*="cart"]', '[data-drawer-trigger="cart"]'
        ]
        
        for selector in L1_SELECTORS:
            elements = soup.select(selector)
            if elements:
                # Just capture the first one to avoid noise
                tag_str = str(elements[0]).split('>')[0] + '>'
                msg = f"L1 (HTML): Found element matching '{selector}': {tag_str}"
                if msg not in seen_evidence:
                    evidence.append(msg)
                    seen_evidence.add(msg)

        # --- Level 2: Text & Accessibility (ARIA) ---
        # Check aria-labels
        aria_carts = soup.find_all(attrs={"aria-label": re.compile(r"cart|basket|panier|kori|bag", re.I)})
        for el in aria_carts[:3]:
            msg = f"L2 (ARIA): Found aria-label='{el['aria-label']}'"
            if msg not in seen_evidence:
                evidence.append(msg)
                seen_evidence.add(msg)
        
        # Check link HREFs
        cart_links = soup.find_all('a', href=re.compile(r"/(cart|checkout|basket|panier)", re.I))
        if cart_links:
            evidence.append(f"L2 (Link): Found {len(cart_links)} links pointing to /cart or /checkout")

        # --- Level 3: Platform Signatures ---
        text_content = soup.get_text(" ", strip=True)
        for pattern in COMPILED_PLATFORMS:
            if pattern.search(text_content):
                evidence.append(f"L3 (Platform): Detected platform signature '{pattern.pattern}'")
                break # One platform is enough

        # --- Level 4: Deep/Dynamic (JS & URL Actions) ---
        # Check Scripts
        scripts = soup.find_all('script')
        for script in scripts:
            if script.string:
                for pattern in COMPILED_JS_PATTERNS:
                    if pattern.search(script.string):
                        evidence.append(f"L4 (JS): Found dynamic cart code '{pattern.pattern}'")
                        break # Don't spam same pattern
        
        # Check for Action URLs in HTML (e.g. forms or links)
        # We check the raw HTML string for speed on these patterns
        for pattern in COMPILED_URL_ACTIONS:
            if pattern.search(html_content):
                 evidence.append(f"L4 (Action): Found direct add-to-cart URL pattern '{pattern.pattern}'")
                 break

    except Exception as e:
        logger.error(f"Error extracting cart signals: {e}")
        return ""

    if not evidence:
        return ""

    return "\n".join(evidence[:15]) # Return top 15 signals max