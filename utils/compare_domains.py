"""
Utility for comparing website domains to detect redirects.
"""

from urllib.parse import urlparse
from utils.format_url import normalize_url
from utils.setup_logger import logger

def are_domains_related(url1: str, url2: str) -> bool:
    """
    Compares two URLs to see if they share the same root domain.
    
    This implements the logic from the README [cite: brand-verification-readme.md]:
    - "www." is normalized by normalize_url.
    - Subdomains are considered related (e.g., shop.nike.com is related to nike.com).
    - Different root domains are not related (e.g., nike.com is not related to nikestore.com).
    
    Args:
        url1: The first URL (e.g., the original URL).
        url2: The second URL (e.g., the final redirected URL).
        
    Returns:
        True if the domains are considered related, False otherwise.
    """
    try:
        # Step 1: Normalize both URLs to handle 'www.', schemes, etc.
        norm_url1 = normalize_url(url1)
        norm_url2 = normalize_url(url2)
        
        # Step 2: Parse the normalized URLs to get the netloc (domain)
        domain1 = urlparse(norm_url1).netloc
        domain2 = urlparse(norm_url2).netloc
        
        if not domain1 or not domain2:
            logger.warning(f"Could not parse domain: {url1} or {url2}")
            return False

        # Step 3: Compare the domains
        # They are related if they are identical...
        if domain1 == domain2:
            return True
        
        # ...or if one is a subdomain of the other.
        # We add a '.' to the beginning to ensure we match whole subdomains
        # e.g., "shop.nike.com" ends with ".nike.com" (True)
        # but "nikestore.com" does NOT end with ".nike.com" (False)
        if domain1.endswith(f".{domain2}") or domain2.endswith(f".{domain1}"):
            return True
            
        # If neither, they are unrelated
        return False
        
    except Exception as e:
        logger.error(f"Error comparing domains {url1} and {url2}: {e}")
        return False

if __name__ == "__main__":
    # Test cases based on README examples [cite: brand-verification-readme.md]
    print("Testing Domain Comparison Logic:")
    
    # Example 1: www normalization (should be True)
    url_a = "https://www.nike.com/products"
    url_b = "https://nike.com/products"
    print(f"Test 1 (www): {are_domains_related(url_a, url_b)}") # True

    # Example 2: Subdomain (should be True)
    url_c = "https://nike.com"
    url_d = "https://shop.nike.com"
    print(f"Test 2 (Subdomain): {are_domains_related(url_c, url_d)}") # True

    # Example 3: Different Domains (should be False)
    url_e = "https://nike.com"
    url_f = "https://nikestore.com"
    print(f"Test 3 (Different): {are_domains_related(url_e, url_f)}") # False

    # Example 4: Protocol change (should be True)
    url_g = "http://nike.com"
    url_h = "httpsS://nike.com"
    print(f"Test 4 (Protocol): {are_domains_related(url_g, url_h)}") # True