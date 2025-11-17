"""
Contains the function for clustering websites by their actual brand/industry
using an LLM.
"""

import json
from src.llm.parse_llm_output import parse_llm_json_response
from config.prompts import format_collision_prompt
from utils.setup_logger import logger
from src.llm.run_inference import run_llm_inference

def cluster_websites_by_industry(brand_name: str, analyzed_data_list: list[dict]) -> dict:
    """
    Uses the LLM to analyze a list of websites for a given brand and
    cluster them by their actual industry/business.
    
    This is the core of the "Brand Collision Detection" step.
    
    Args:
        brand_name: The ambiguous brand name (e.g., "Delta").
        analyzed_data_list: The list of pre-analyzed data from
                            analyze_websites.py.
                            
    Returns:
        A dictionary containing the parsed JSON response from the LLM.
        Returns an error dictionary if clustering fails.
    """
    logger.info("Clustering %d websites for brand '%s' using LLM...", len(analyzed_data_list), brand_name)

    # 1. Format the website data for the prompt
    # We'll use the title and description we scraped.
    websites_data_for_prompt = [
        {
            "url": site["url"],
            "industry": site["title"], # Use title as proxy for industry
            "products": site["description"] # Use description as proxy for products
        }
        for site in analyzed_data_list if site["reachable"]
    ]
    
    if not websites_data_for_prompt:
        logger.warning("No reachable websites to send to LLM for clustering.")
        return {"error": "No reachable websites"}

    # 2. Create the prompt
    prompt = format_collision_prompt(brand_name, websites_data_for_prompt)
    
    # 3. Run the LLM inference (duplicate line removed)
    llm_response_str = run_llm_inference(prompt)
    
    if not llm_response_str:
        logger.error("LLM provided no response for collision detection.")
        return {"error": "LLM provided no response"}
    # 4. Parse the JSON response
    parsed_response = parse_llm_json_response(llm_response_str, f"Collision Detection for {brand_name}")
    parsed_response = parse_llm_json_response(llm_response_str, f"Collision Detection for {brand_name}")
    if "error" not in parsed_response:
        logger.info("LLM clustering complete for '%s'.", brand_name)
    return parsed_response
if __name__ == "__main__":
    # Example for testing
    print("Testing Brand Clusterer (Mocked)...")
    # This test cannot run without a real LLM,
    # so we can only show the intent.
    
    print("This file requires a running LLM to test fully.")
    print("Please import and use this function within the main pipeline.")
    
    # Mock data example
    mock_data = [
        {'url': 'delta.com', 'original_index': 0, 'title': 'Delta Air Lines', 'description': 'Book a flight', 'reachable': True},
        {'url': 'deltafaucet.com', 'original_index': 1, 'title': 'Delta Faucet', 'description': 'Kitchen & bath faucets', 'reachable': True}
    ]
    
    print(f"\nMock data for 'Delta':\n{mock_data}")
    
    print("\nThis would be sent to format_collision_prompt, then to the LLM.")