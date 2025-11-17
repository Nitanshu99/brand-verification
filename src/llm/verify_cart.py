"""
Contains the function for running the e-commerce cart
verification check using the LLM.
"""

from config.prompts import format_cart_verification_prompt
from src.llm.run_inference import run_llm_inference
from utils.setup_logger import logger

def llm_verify_cart_functionality(
    url: str, 
    content: str
) -> str | None:
    """
    Uses the LLM to independently verify if a website has a
    functional shopping cart.
    
    (This function no longer uses the DOM result)
    
    Args:
        url: The full URL of the website.
        content: The extracted text content from the website.
                          
    Returns:
        The raw JSON string response from the LLM, or None on failure.
    """
    logger.debug(f"LLM verifying cart functionality for: {url}")
    
    try:
        # 1. Format the prompt (using the new function signature)
        prompt = format_cart_verification_prompt(
            url=url,
            content=content
        )
        
        # 2. Run the LLM inference
        llm_response_str = run_llm_inference(prompt)
        
        if not llm_response_str:
            logger.warning(f"LLM provided no response for cart verification of {url}")
            return None
            
        return llm_response_str

    except Exception as e:
        logger.error(f"An error occurred during cart verification for {url}: {e}")
        return None

if __name__ == "__main__":
    # Example for testing
    print("Testing LLM Cart Verifier (Mocked)...")
    print("This file requires a running LLM to test fully.")
    print("Please import and use this function within the main pipeline.")