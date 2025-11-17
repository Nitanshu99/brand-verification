"""
Contains the function for running the brand legitimacy
verification check using the LLM.
"""

from config.prompts import format_brand_verification_prompt
from src.llm.run_inference import run_llm_inference
from utils.setup_logger import logger

def llm_verify_brand_legitimacy(
    brand_name: str, 
    url: str, 
    domain: str, 
    content: str,
    official_domains: list[str] | None = None
) -> str | None:
    """
    Uses the LLM to verify if a website is a legitimate
    representative of the brand.
    
    Args:
        brand_name: The brand being checked (e.g., "Nike").
        url: The full URL of the website.
        domain: The root domain of the website.
        content: The extracted text content from the website.
        official_domains: A list of known official domains for this
                          brand, if available (from clustering).
                          
    Returns:
        The raw JSON string response from the LLM, or None on failure.
    """
    logger.debug(f"LLM verifying brand legitimacy for: {url}")
    
    if official_domains is None:
        official_domains = []

    try:
        # 1. Format the prompt
        prompt = format_brand_verification_prompt(
            brand_name=brand_name,
            url=url,
            domain=domain,
            content=content,
            official_domains=official_domains
        )
        
        # 2. Run the LLM inference
        llm_response_str = run_llm_inference(prompt)
        
        if not llm_response_str:
            logger.warning(f"LLM provided no response for brand verification of {url}")
            return None
            
        return llm_response_str

    except Exception as e:
        logger.error(f"An error occurred during brand verification for {url}: {e}")
        return None

if __name__ == "__main__":
    # Example for testing
    print("Testing LLM Brand Verifier (Mocked)...")
    print("This file requires a running LLM to test fully.")
    print("Please import and use this function within the main pipeline.")