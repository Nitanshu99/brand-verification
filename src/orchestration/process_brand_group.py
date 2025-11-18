"""
Contains the function for orchestrating the full processing
of a single brand group (collision check + individual verification).
"""

import pandas as pd
from utils.setup_logger import logger
from src.excel.read_excel import INTERNAL_BRAND_COL, INTERNAL_URL_COL
from src.excel.write_excel import FLAG_COL, REASON_COL

# --- Collision Imports ---
from src.collision.analyze_websites import analyze_websites_for_collision_data
from src.collision.cluster_by_brand import cluster_websites_by_industry
from src.collision.identify_majority import identify_majority_and_minority_groups
from src.collision.flag_minority import flag_minority_websites

# --- Individual Processing Import ---
from src.orchestration.process_single_website import process_single_website 


def process_brand_group(brand_name: str, brand_group_df: pd.DataFrame) -> pd.DataFrame:
    """
    Orchestrates the entire processing for a single brand, including
    collision detection and verification of the majority group.
    
    This function implements Step 3 (A, B, and C) from the README's
    Processing Flow.
    
    Args:
        brand_name: The name of the brand.
        brand_group_df: A DataFrame containing all rows for this brand.
                        This is a *copy* of the group.
                        
    Returns:
        The processed DataFrame group with updated Flag and Reason columns.
    """
    logger.info(f"--- Processing Brand Group: {brand_name} ({len(brand_group_df)} sites) ---")
    
    # Initialize Flag/Reason columns if they don't exist
    if FLAG_COL not in brand_group_df:
        brand_group_df[FLAG_COL] = pd.NA
    if REASON_COL not in brand_group_df:
        brand_group_df[REASON_COL] = pd.NA

    # --- Steps 3A & 3B: Collision Detection & Flagging Minority ---
    majority_indices = list(brand_group_df.index)
    official_domains = [] # No official domains by default

    # --- FIX: Initialize cache to None, updated by analyze_websites later ---
    scraping_cache = {} 
    
    # Only run collision detection if there's more than one site
    if len(brand_group_df) > 1:
        # A. Get pre-analysis data (titles, descriptions) using SeleniumBase
        # --- FIX: Unpack tuple including the scraping cache ---
        analyzed_data, scraping_cache = analyze_websites_for_collision_data(brand_group_df)
        
        # B. Run LLM clustering
        cluster_response = cluster_websites_by_industry(brand_name, analyzed_data)
        
        # C. Identify majority/minority
        majority_indices, minority_indices = identify_majority_and_minority_groups(
            cluster_response, analyzed_data
        )
        
        # D. Try to get the list of "official" domains from the majority group
        # This helps the LLM know which sites are the "main" ones.
        official_domains = [
            site["url"] for site in analyzed_data 
            if site["original_index"] in majority_indices
        ]
        
        # E. Flag minority websites
        if minority_indices:
            # We update the DataFrame directly using the indices
            brand_group_df = flag_minority_websites(brand_group_df, minority_indices)
    else:
        # If only one site, it's the "majority" by default
        logger.debug(f"Only one site for {brand_name}, skipping collision check.")

    # --- Step 3C: Verify Majority Group ---
    logger.info(f"Processing {len(majority_indices)} majority sites for {brand_name}.")
    
    for index in majority_indices:
        
        # --- THIS IS THE FIX ---
        # We use .at[] for an explicit *scalar* lookup to get a single
        # value for the if-statement. This clears the Pylance error.
        existing_flag = brand_group_df.at[index, FLAG_COL]
        
        # Skip if this row was *already* flagged (e.g., as minority)
        if pd.notna(existing_flag):
            url_to_skip = brand_group_df.at[index, INTERNAL_URL_COL]
            logger.debug(f"Skipping {url_to_skip} (already flagged).")
            continue
        # -----------------------

        # Get the full row as a Series, then convert to a dict
        # to pass to the processing function.
        row_series = brand_group_df.loc[index]
        
        # --- FIX: Explicitly cast to str to clear the Pylance warning/error ---
        url = str(row_series[INTERNAL_URL_COL]) 
        
        # --- FIX: Retrieve cached result using the correctly cast str URL ---
        cached_result = scraping_cache.get(url) 
            
        # Process the single website.
        flag, reason = process_single_website(
            row=row_series.to_dict(),
            official_domains=official_domains,
            cached_scrape_result=cached_result # Pass the cache result (or None)
        )
        
        # Update the DataFrame with the result
        brand_group_df.loc[index, FLAG_COL] = flag
        brand_group_df.loc[index, REASON_COL] = reason

    logger.info(f"--- Finished Processing Brand Group: {brand_name} ---")
    return brand_group_df