"""
Contains the function for parsing structured data from raw HTML.
"""

from bs4 import BeautifulSoup
from utils.setup_logger import logger
import re

def parse_structured_data(html_content: str) -> dict:
    """
    Parses raw HTML to extract specific structured data points.
    
    This data provides richer context for the LLM prompts.
    It looks for:
    - Page Title
    - Meta Description
    - A simple list of potential product names or list items
    
    Returns:
        A dictionary containing the found data.
    """
    if not html_content:
        logger.warning("No HTML content provided to parse_structured_data.")
        return {}

    logger.debug("Parsing HTML for structured data (title, meta)...")
    data = {
        "title": "",
        "meta_description": "",
        "h1": "",
        "products_or_items": [] # A simple list of potential items
    }

    try:
        soup = BeautifulSoup(html_content, 'lxml')

        # 1. Get Page Title
        if soup.title and soup.title.string:
            data["title"] = soup.title.string.strip()

        # 2. Get Meta Description
        meta_desc = soup.find("meta", attrs={"name": "description"})
        if meta_desc and meta_desc.get("content"):
            data["meta_description"] = str(meta_desc["content"]).strip()
            
        # 3. Get first H1 tag
        h1 = soup.find("h1")
        if h1 and h1.string:
            data["h1"] = h1.string.strip()

        # 4. Get a sample of product/list items (simple heuristic)
        # We look for items with "product" in the class name,
        # or common list items.
        product_items = soup.find_all(lambda tag: (
            tag.name == "li" or 
            tag.name == "div" or 
            tag.name == "a"
        ) and "product" in (tag.get("class") or []))
        
        item_texts = []
        if product_items:
            for item in product_items[:10]: # Limit to 10 items
                item_text = item.get_text(separator=' ', strip=True)
                if item_text and len(item_text) < 150: # Avoid huge text blocks
                    item_texts.append(item_text)
        
        data["products_or_items"] = item_texts
        
        logger.debug(f"Parsed structured data. Title: {data['title'][:30]}...")
        return data

    except Exception as e:
        logger.error(f"Failed to parse structured HTML data: {e}")
        return data # Return whatever was found

# --- UPDATED FUNCTION FOR GENERALIZED CART SIGNALS ---
def extract_cart_signals(html_content: str) -> str:
    """
    General function to extract high-confidence HTML snippets likely to contain 
    cart indicators in any language/framework.
    
    Searches for common CSS selectors related to cart, minicart, checkout, etc.
    and combines the raw HTML of found elements.
    
    Returns:
        A formatted string of all found HTML snippets.
    """
    if not html_content:
        return ""
    
    # --- UPDATED SELECTOR LIST FOR BETTER GENERALIZATION ---
    # This list is expanded to catch more variations, including common
    # Shopify, BigCommerce, and other platform class names.
    CART_SELECTORS = [
        # High-Confidence IDs/Data-Attributes
        'div[data-block="minicart"]',  # Magento 2
        'div[id*="cart"]',             # e.g., #cart, #header-cart
        'div[id*="basket"]',           # e.g., #basket
        'button[name="add"]',          # Common Shopify add-to-cart
        
        # High-Confidence Class Names (Cart/Bag/Basket)
        '.minicart',
        '.mini-cart',
        '.shopping-cart',
        '.shopping-bag',
        '.cart-container',
        '.basket-container',
        
        # Links containing cart-related keywords
        'a[href*="/checkout/cart"]',
        'a[href*="/cart"]',
        'a[href*="/checkout"]',
        'a[href*="/basket"]',
        
        # Classes containing cart-related keywords
        '[class*="cart-link"]',
        '[class*="cart-icon"]',
        '[class*="cart-button"]',
        '[class*="basket-link"]',
        '[class*="basket-icon"]',
        '[class*="checkout-button"]',
        
        # Add-to-Cart specific buttons
        'button[id*="add-to-cart"]',
        'button[class*="add-to-cart"]',
        'button[class*="addtocart"]',
    ]
    # ----------------------------------------------------
    
    signal_snippets = []
    
    try:
        soup = BeautifulSoup(html_content, 'lxml')
        
        # We use a set to ensure unique snippets
        unique_snippets = set() 

        for selector in CART_SELECTORS:
            try:
                # soup.select() handles all these CSS selectors natively
                found_elements = soup.select(selector)
                
                for element in found_elements:
                    # Limit snippet size to avoid noise
                    snippet_html = element.prettify(formatter='html').strip()
                    if len(snippet_html) > 1000: # Skip massive container divs
                        continue

                    snippet = f"<{selector} SNIPPET>:\n{snippet_html}"
                    
                    # Simple deduplication
                    if snippet not in unique_snippets:
                        unique_snippets.add(snippet)
            except Exception as e:
                logger.warning(f"Error processing selector '{selector}': {e}")
        
        signal_snippets = list(unique_snippets)

        if not signal_snippets:
             logger.debug("No high-confidence cart signals found.")
             return ""
        
        # Join the first 5 most relevant snippets to avoid overloading the context
        return "\n\n".join(signal_snippets[:5])

    except Exception as e:
        logger.error(f"Failed to extract generalized cart signals: {e}")
        
    return ""

if __name__ == "__main__":
    # Example for testing
    print("Testing Structured HTML Parser...")
    
    dummy_html = """
    <html>
        <head>
            <title>My E-commerce Store</title>
            <meta name="description" content="Buy cool products here.">
        </head>
        <body>
            <h1>Welcome to the Store!</h1>
            <ul>
                <li class="product-item product-1">
                    <a href="/p1">Awesome T-Shirt ($20)</a>
                </li>
                <li class="product-item product-2">
                    <a href="/p2">Cool Hat ($15)</a>
                </li>
                <li>Not a product</li>
            </ul>
        </body>
    </html>
    """
    
    data = parse_structured_data(dummy_html)
    
    print("Parsed Data:\n---")
    print(data)
    print("---")
    
    assert data["title"] == "My E-commerce Store"
    assert data["meta_description"] == "Buy cool products here."
    assert data["h1"] == "Welcome to the Store!"
    assert len(data["products_or_items"]) == 2
    assert data["products_or_items"][0] == "Awesome T-Shirt ($20)"
    
    print("Test passed.")