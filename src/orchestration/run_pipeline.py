"""
Contains the main orchestrator function that runs the
end-to-end brand verification pipeline.
"""

import pandas as pd
import os
import time
from utils.setup_logger import logger
from src.llm.load_model import load_llm_model
from src.excel.read_excel import load_data_from_excel, INTERNAL_URL_COL, INTERNAL_BRAND_COL
from src.excel.write_excel import save_data_to_excel, FLAG_COL, REASON_COL
from src.excel.group_by_brand import group_data_by_brand
from src.orchestration.process_brand_group import process_brand_group

# --- SeleniumBase Imports ---
from src.scraping.driver_manager import get_browser_driver, close_browser_driver


def run_pipeline(input_file_path: str, output_file_path: str):
    """
    Runs the full brand verification pipeline with Auto-Resume and Auto-Save.
    
    1. Loads Resources (LLM + Browser).
    2. Loads Input Data.
    3. Auto-Resumes: If output file exists, merges it into data to skip finished rows.
    4. Groups by Brand.
    5. Processes groups, SAVING after EACH group to prevent data loss.
    """
    start_time = time.time()
    logger.info(f"--- Brand Verification Pipeline Started ---")
    logger.info(f"Input file: {input_file_path}")
    logger.info(f"Output file: {output_file_path}")
    
    try:
        # --- Step 0: Load the LLM Model ---
        logger.info("Loading LLM model...")
        load_llm_model()
        logger.info("LLM model loaded.")

        # --- Step 0.5: Start the Selenium Browser ---
        try:
            get_browser_driver()
        except Exception as e:
            logger.error(f"Could not start Selenium browser: {e}")
            return 

        # --- Step 1: Load Input Data ---
        df = load_data_from_excel(input_file_path)
        if df.empty:
            logger.warning("Input file is empty. Exiting.")
            return

        # Initialize Flag/Reason columns if missing
        if FLAG_COL not in df.columns:
            df[FLAG_COL] = pd.NA
        if REASON_COL not in df.columns:
            df[REASON_COL] = pd.NA

        # --- Step 2: Automatic Resume Logic ---
        if os.path.exists(output_file_path):
            logger.info(f"Found existing output file at {output_file_path}. Attempting to resume...")
            try:
                existing_df = pd.read_excel(output_file_path)
                
                # Basic validation to ensure we are resuming the correct file
                if len(existing_df) == len(df):
                    # We update 'df' with values from 'existing_df'. 
                    # This fills in 'Flag' and 'Reason' for rows we already did.
                    df.update(existing_df)
                    
                    completed_count = existing_df[FLAG_COL].notna().sum()
                    logger.info(f"Successfully resumed. {completed_count} websites already processed.")
                else:
                    logger.warning("Existing output file row count does not match input file. Starting fresh to avoid mismatch.")
            except Exception as e:
                logger.error(f"Failed to read existing output file: {e}. Starting fresh.")

        # --- Step 3: Group by Brand Name ---
        # We group the *updated* df, so it contains the loaded results
        grouped_data = group_data_by_brand(df)
        
        total_groups = grouped_data.ngroups
        processed_count = 0

        # --- Step 4: Process each brand group ---
        for brand_name, brand_group_df in grouped_data:
            processed_count += 1
            
            # --- SKIP LOGIC: Check if this group is already done ---
            # If all rows in this group have a Flag (are not NaN), we skip it.
            if brand_group_df[FLAG_COL].notna().all():
                logger.info(f"[{processed_count}/{total_groups}] Skipping '{brand_name}' (Already Complete).")
                continue

            logger.info(f"[{processed_count}/{total_groups}] Processing Group: '{brand_name}'")

            try:
                # Process the group (Collision + Verification)
                # We pass a copy to process_brand_group, which returns a dataframe with updates
                processed_group_result = process_brand_group(brand_name, brand_group_df.copy())
                
                # --- UPDATE & SAVE ---
                # 1. Update the main DataFrame in memory
                df.update(processed_group_result)
                
                # 2. Save immediately to disk
                # This ensures that if the script stops now, this group is saved.
                save_data_to_excel(df, output_file_path)
                
            except Exception as e:
                logger.error(f"Error processing group '{brand_name}': {e}")
                # We continue to the next group even if one fails, 
                # but we save whatever we have so far.
                save_data_to_excel(df, output_file_path)

        logger.info("All groups processed.")

    except KeyboardInterrupt:
        logger.warning("--- Execution interrupted by user ---")
        logger.warning("Progress has been saved up to the last completed brand.")

    except FileNotFoundError:
        logger.error(f"Critical error: Input file not found at {input_file_path}")
    except Exception as e:
        logger.error(f"A critical error occurred in the main pipeline: {e}", exc_info=True)
    
    finally:
        # --- Step 5: Close the Browser ---
        close_browser_driver()
        
        end_time = time.time()
        logger.info(f"--- Pipeline Finished in {end_time - start_time:.2f} seconds ---")

if __name__ == "__main__":
    # Mock test
    pass