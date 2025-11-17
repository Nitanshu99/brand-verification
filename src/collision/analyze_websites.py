"""
Contains the function to gather pre-analysis data from a group of websites
to feed into the brand collision detection model.

This version uses SeleniumBase to perform the scraping.
"""

from utils.setup_logger import logger
from src.excel.read_excel import INTERNAL_URL_COL, INTERNAL_BRAND_COL
# Import our new SeleniumBase scraper
from src.scraping.scrape_page import scrape_website
from src.dom.parse_html_structure import parse_structured_data
import pandas as pd

def analyze_websites_for_collision_data(brand_group_df: pd.DataFrame) -> list[dict]:
    """
    Performs a lightweight scrape on a group of websites for a single brand
    using the SeleniumBase browser.
    
    This gathers the necessary context (title, meta description)
    for the LLM to perform brand collision detection.
    
    Args:
        brand_group_df: A DataFrame containing all rows for one brand.
        
    Returns:
        A list of dictionaries, where each dict contains the analyzed
        data for one website (url, title, description, and original index).
    """
    
    # --- BUG FIX ---
    # Was incorrectly reading INTERNAL_URL_COL. 
    # Now correctly reads the brand name.
    brand_name = brand_group_df[INTERNAL_BRAND_COL].iloc[0]
    # ---------------
    
    logger.info(f"Analyzing {len(brand_group_df)} websites for "
                f"brand '{brand_name}' to detect collisions...")
    
    analyzed_data_list = []
    
    for index, row in brand_group_df.iterrows():
        url = row[INTERNAL_URL_COL]
        analysis_data = {
            "url": url,
            "original_index": index, # So we can map results back
            "title": "",
            "description": "",
            "reachable": False
        }
        
        # 1. Scrape the site using the SeleniumBase driver
        # This one call replaces all the old 'requests' functions
        is_reachable, did_redirect, final_url, html = scrape_website(url)
        
        # 2. Check if scraping was successful
        if not is_reachable or not html:
            analyzed_data_list.append(analysis_data)
            continue
            
        # 3. Parse structured data (title, meta description)
        structured_data = parse_structured_data(html)
        
        analysis_data["title"] = structured_data.get("title", "")
        analysis_data["description"] = structured_data.get("meta_description", "")
        analysis_data["reachable"] = True
        
        analyzed_data_list.append(analysis_data)
        logger.debug(f"Pre-analyzed {url}: {analysis_data['title'][:50]}...")

    return analyzed_data_list

if __name__ == "__main__":
    # Example for testing
    print("Testing Collision Pre-Analyzer (Mocked)...")
    print("This file requires a running SeleniumBase browser.")
    print("Please import and use this function within the main pipeline.")