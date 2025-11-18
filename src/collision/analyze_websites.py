"""
Contains the function to gather pre-analysis data from a group of websites
to feed into the brand collision detection model.

This version uses SeleniumBase to perform the scraping.
"""

from utils.setup_logger import logger
from src.excel.read_excel import INTERNAL_URL_COL, INTERNAL_BRAND_COL
from src.scraping.scrape_page import scrape_website
from src.dom.parse_html_structure import parse_structured_data
import pandas as pd
from typing import Dict, Tuple, List, Any

# Define a type alias for the scrape result tuple
ScrapeResult = Tuple[bool, bool, str, str | None]

def analyze_websites_for_collision_data(
    brand_group_df: pd.DataFrame
) -> Tuple[List[dict], Dict[str, ScrapeResult]]:
    """
    Performs a lightweight scrape on a group of websites for a single brand.
    
    Returns:
        A tuple containing:
        1. list[dict]: The analysis data for the LLM.
        2. dict: A cache of the full scrape results {url: (is_reachable, did_redirect, final_url, html)}
           to avoid re-scraping in the next step.
    """
    
    brand_name = brand_group_df[INTERNAL_BRAND_COL].iloc[0]
    
    logger.info(f"Analyzing {len(brand_group_df)} rows for "
                f"brand '{brand_name}' to detect collisions...")
    
    analyzed_data_list = []
    
    # Cache to store the full scrape result for the verification step
    # Key: URL, Value: (is_reachable, did_redirect, final_url, html)
    scraped_cache: Dict[str, ScrapeResult] = {}

    for index, row in brand_group_df.iterrows():
        url = row[INTERNAL_URL_COL]
        analysis_data = {
            "url": url,
            "original_index": index,
            "title": "",
            "description": "",
            "reachable": False
        }
        
        # 1. Scrape or retrieve from cache
        if url in scraped_cache:
            logger.debug(f"Cache hit for {url}. Using previous scrape result.")
            is_reachable, did_redirect, final_url, html = scraped_cache[url]
        else:
            # Scrape the site
            scrape_result = scrape_website(url)
            # Store the full result tuple in the cache
            scraped_cache[url] = scrape_result
            is_reachable, did_redirect, final_url, html = scrape_result
        
        # 2. Check if scraping was successful
        if not is_reachable or not html:
            analyzed_data_list.append(analysis_data)
            continue
            
        # 3. Parse structured data
        structured_data = parse_structured_data(html)
        
        analysis_data["title"] = structured_data.get("title", "")
        analysis_data["description"] = structured_data.get("meta_description", "")
        analysis_data["reachable"] = True
        
        analyzed_data_list.append(analysis_data)

    # Return BOTH the analysis list AND the cache
    return analyzed_data_list, scraped_cache