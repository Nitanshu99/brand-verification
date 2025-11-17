"""
Utility for formatting and normalizing website URLs.
"""

from urllib.parse import urlparse, urlunparse
from utils.setup_logger import logger

def normalize_url(url: str) -> str:
    """
    Cleans and standardizes a given URL.
    
    - Adds 'https://' if no scheme is present.
    - Strips 'www.' from the netloc/domain for
      consistent comparison.
    - Converts the scheme and netloc to lowercase.
    - Removes trailing slashes from the path.
    """
    if not isinstance(url, str):
        logger.warning(f"Invalid URL type: {type(url)}, returning empty string.")
        return ""
        
    url = url.strip()
    
    # If no scheme is present, default to https.
    # urlparse requires a scheme to properly parse netloc.
    if '://' not in url:
        url = 'https://' + url
        
    try:
        # Parse the URL into its components
        parsed = urlparse(url)
        
        # Convert scheme and netloc to lowercase
        scheme = parsed.scheme.lower()
        netloc = parsed.netloc.lower()
        
        # Remove 'www.' from the netloc for consistency
        if netloc.startswith('www.'):
            netloc = netloc[4:]
            
        # Reconstruct the URL with the normalized components
        # We also strip any trailing slashes from the path
        path = parsed.path.rstrip('/')
        
        # urlunparse expects a tuple of (scheme, netloc, path, params, query, fragment)
        normalized_parts = (
            scheme,
            netloc,
            path or '/', # ensure path is at least '/'
            parsed.params,
            parsed.query,
            parsed.fragment
        )
        
        return urlunparse(normalized_parts)

    except Exception as e:
        logger.error(f"Failed to normalize URL: {url} - Error: {e}")
        # Return the original (but prefixed) URL if parsing fails
        return url

if __name__ == "__main__":
    # Example usage for testing
    test_urls = [
        "nike.com",
        "http://www.apple.com",
        "HTTPS://WWW.GOOGLE.COM/search?q=test",
        "baddomain..com/path",
        "www.sub.domain.com/path/",
        None
    ]
    
    print("Testing URL normalization:")
    for test_url in test_urls:
        print(f"Original: {test_url}\nNormalized: {normalize_url(test_url)}\n---")