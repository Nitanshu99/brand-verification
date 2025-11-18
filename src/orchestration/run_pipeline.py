"""
Contains the main orchestrator function that runs the
end-to-end brand verification pipeline.
"""

import pandas as pd
import os
from utils.setup_logger import logger
from src.llm.load_model import load_llm_model
from src.excel.read_excel import load_data_from_excel, INTERNAL_URL_COL, INTERNAL_BRAND_COL
from src.excel.write_excel import save_data_to_excel, FLAG_COL, REASON_COL
from src.orchestration.process_brand_group import process_brand_group
from typing import Any # Import Any for grouped data typing
import time

# --- NEW Imports for SeleniumBase ---
from src.scraping.driver_manager import get_browser_driver, close_browser_driver

# --- Function to check existing results for resumption ---
def _load_existing_results(output_file_path: str) -> pd.DataFrame | None:
    """Loads a previous results file if it exists and is valid."""
    if os.path.exists(output_file_path):
        try:
            # We need all columns, including original ones, so read entire file
            existing_df = pd.read_excel(output_file_path, header=0)
            
            if FLAG_COL not in existing_df.columns:
                 logger.warning(f"Existing file {output_file_path} is missing required column '{FLAG_COL}'. Starting fresh.")
                 return None
                 
            logger.info(f"Loaded {len(existing_df)} rows of existing results from {output_file_path}.")
            return existing_df
        except Exception as e:
            logger.error(f"Failed to load existing results file {output_file_path}: {e}. Starting fresh.")
            return None
    return None

def run_pipeline(input_file_path: str, output_file_path: str, resume: bool = False, update: bool = False):
    """
    Runs the full brand verification pipeline.
    
    1. Loads the LLM model (once).
    1.5. Starts the SeleniumBase browser (once).
    2. Reads the input Excel file.
    3. Groups websites by brand name.
    4. Processes each brand group (collision + verification).
    5. Combines results and saves to the output Excel file.
    6. Shuts down the browser.
    """
    start_time = time.time()
    logger.info(f"--- Brand Verification Pipeline Started ---")
    logger.info(f"Input file: {input_file_path}")
    logger.info(f"Output file: {output_file_path}")
    logger.info(f"Resume Mode: {resume}")
    logger.info(f"Update Mode: {update}")
    
    try:
        # --- Step 0: Load the LLM Model ---
        logger.info("Loading LLM model (this may take a moment)...")
        load_llm_model()
        logger.info("LLM model loaded successfully.")

        # --- NEW: Step 0.5: Start the Selenium Browser ---
        try:
            get_browser_driver()
        except Exception as e:
            logger.error(f"Could not start Selenium browser. Exiting. Error: {e}")
            logger.error("Please ensure Google Chrome is installed.")
            return # Exit if browser fails

        # --- Step 1: Read Excel File ---
        df = load_data_from_excel(input_file_path)
        if df.empty:
            logger.warning("Input file is empty. Exiting pipeline.")
            return

        # --- Step 1.5: Handle Resumption/Update ---
        existing_df = None
        brands_to_skip = set()
        
        # Only attempt to resume if explicit resume flag is set AND update is NOT set
        if resume and not update:
            existing_df = _load_existing_results(output_file_path)
            
        if existing_df is not None:
             # Find all unique brands that have all their sites processed (all rows filled)
            total_rows_per_brand = df.groupby(INTERNAL_BRAND_COL).size()
            
            if FLAG_COL in existing_df.columns:
                processed_rows_per_brand = existing_df.dropna(subset=[FLAG_COL]).groupby(INTERNAL_BRAND_COL).size()
                
                # Identify brands where the count of processed rows matches the total expected rows
                for brand_name, total_count in total_rows_per_brand.items():
                    if processed_rows_per_brand.get(brand_name, 0) == total_count:
                        brands_to_skip.add(brand_name)
                    
            logger.info(f"Found {len(brands_to_skip)} brands already completed. Resuming...")
            
            # --- FIX: Merge the existing results back into the main dataframe ---
            # We use .loc to update, preserving the original df's structure
            # and only overwriting rows/columns present in existing_df
            
            # Ensure index matches for update to work
            existing_df.set_index(df.index[:len(existing_df)], inplace=True) 
            df.update(existing_df, overwrite=True)
            logger.debug("Merged existing data into main DataFrame.")
            
        elif update:
            logger.info("Update mode is active. Overwriting all previous results (No resume).")
            
        # --- Step 2: Group by Brand Name ---
        grouped_data = df.groupby(INTERNAL_BRAND_COL)
        
        # --- Step 3: Process each brand group ---
        # --- FIX: We no longer use 'processed_groups' list ---
        
        total_groups = grouped_data.ngroups
        for i, (brand_name_raw, brand_group_df) in enumerate(grouped_data):
            
            brand_name = str(brand_name_raw) 
            
            # Skip if we are in resume mode AND this brand is marked as completed
            if brand_name in brands_to_skip:
                logger.info(f"Skipping completed brand: {brand_name} ({i+1}/{total_groups})")
                continue
                
            logger.info(f"--- Processing Brand Group: {brand_name} ({len(brand_group_df)} sites) ({i+1}/{total_groups}) ---")
            
            # Process the group
            processed_group = process_brand_group(brand_name, brand_group_df.copy())
            
            # --- FIX: Update the main DataFrame 'df' with the results from this group ---
            # This ensures 'df' always contains ALL data (old and new)
            df.update(processed_group, overwrite=True)
            
            # --- Robustness: Save the *entire* updated DataFrame after each group ---
            save_data_to_excel(df, output_file_path)
            logger.info(f"Intermediate results saved for {brand_name}.")
            # --------------------------------------------------------------------
            
        # --- Step 4: Combine Results (No longer necessary) ---
        # final_df = pd.concat(processed_groups)
        
        # --- Step 5: Write Final Results to Excel ---
        # This is now a final confirmation save, as the file has been saved all along.
        df.sort_index(inplace=True)
        save_data_to_excel(df, output_file_path)

    # --- FIX: Add KeyboardInterrupt exception handling ---
    except KeyboardInterrupt:
        logger.warning("--- KeyboardInterrupt detected by user ---")
        logger.warning("Pipeline is pausing. All completed brand groups have been saved.")
        # The finally block will still execute to close the browser.
    
    except FileNotFoundError:
        logger.error(f"Critical error: Input file not found at {input_file_path}")
    except Exception as e:
        # If the pipeline crashes, the intermediate results saved in step 3 will be used on resume.
        logger.error(f"A critical error occurred in the main pipeline: {e}", exc_info=True)
    
    finally:
        # --- Step 6: Close the Browser ---
        close_browser_driver()
        
        end_time = time.time()
        logger.info(f"--- Pipeline Finished in {end_time - start_time:.2f} seconds ---")