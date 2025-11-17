"""
Contains the function for extracting clean text content from raw HTML.
"""

from bs4 import BeautifulSoup
from utils.setup_logger import logger

def extract_relevant_text(html_content: str) -> str:
    """
    Parses raw HTML and extracts clean, human-readable text.
    
    This text is used for both DOM analysis and as context for the LLM.
    
    - Uses BeautifulSoup to parse the HTML.
    - Removes <script> and <style> tags, as they contain no
      useful content for this analysis.
    - Extracts all remaining text.
    - Joins the text with spaces and cleans up excessive whitespace.
    """
    if not html_content:
        logger.warning("No HTML content provided to extract_relevant_text.")
        return ""
        
    logger.debug("Parsing HTML to extract relevant text...")
    
    try:
        soup = BeautifulSoup(html_content, 'lxml')
        
        # Remove all script and style elements
        for script_or_style in soup(["script", "style"]):
            script_or_style.decompose() # Remove it from the tree
            
        # Get all the text from the modified tree
        # ' ' separator ensures words from different tags are not jammed together
        text = soup.get_text(separator=' ', strip=True)
        
        # Clean up whitespace
        # 1. Replace multiple spaces/newlines with a single space
        clean_text = ' '.join(text.split())
        
        logger.debug(f"Extracted {len(clean_text)} characters of text.")
        
        return clean_text

    except Exception as e:
        logger.error(f"Failed to parse HTML and extract text: {e}")
        return "" # Return empty string on failure

if __name__ == "__main__":
    # Example for testing
    print("Testing HTML Text Extractor...")
    
    dummy_html = """
    <html>
        <head>
            <title>Test Page</title>
            <style>.blue { color: blue; }</style>
        </head>
        <body>
            <h1>Welcome</h1>
            <p>This is a test product.</p>
            <script>console.log("you should not see this");</script>
            <div>
                <span>Price: $99</span>
                <a href="/cart">Add to Cart</a>
            </div>
            <p>
                Another
                line
                of text.
            </p>
        </body>
    </html>
    """
    
    extracted = extract_relevant_text(dummy_html)
    
    print("Extracted Text:\n---")
    print(extracted)
    print("---")
    
    # Check if script/style content is gone and text is joined
    expected_text = "Test Page Welcome This is a test product. Price: $99 Add to Cart Another line of text."
    
    assert "you should not see this" not in extracted
    assert ".blue" not in extracted
    assert extracted == expected_text
    
    print("Test passed.")