"""
Contains the main orchestrator function that runs the
end-to-end brand verification pipeline.
"""

import pandas as pd
from utils.setup_logger import logger
from src.llm.load_model import load_llm_model
from src.excel.read_excel import load_data_from_excel
from src.excel.group_by_brand import group_data_by_brand
from src.excel.write_excel import save_data_to_excel
from src.orchestration.process_brand_group import process_brand_group
import time

# --- NEW Imports for SeleniumBase ---
from src.scraping.driver_manager import get_browser_driver, close_browser_driver


def run_pipeline(input_file_path: str, output_file_path: str):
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
    
    try:
        # --- Step 0: Load the LLM Model ---
        # We do this *before* loading data to ensure the
        # large model is in memory first.
        logger.info("Loading LLM model (this may take a moment)...")
        load_llm_model()
        logger.info("LLM model loaded successfully.")

        # --- NEW: Step 0.5: Start the Selenium Browser ---
        # We start it here so all processes share one browser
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

        # --- Step 2: Group by Brand Name ---
        grouped_data = group_data_by_brand(df)
        
        # --- Step 3: Process each brand group ---
        processed_groups = []
        
        for brand_name, brand_group_df in grouped_data:
            # We pass a copy to avoid pandas SettingWithCopyWarning
            processed_group = process_brand_group(brand_name, brand_group_df.copy())
            processed_groups.append(processed_group)
            
        if not processed_groups:
            logger.warning("No data was processed. Output file will be empty.")
            return

        # --- Step 4: Combine Results ---
        final_df = pd.concat(processed_groups)
        
        # Re-sort by original index to maintain the input file's order
        final_df.sort_index(inplace=True)
        
        # --- Step 5: Write Results to Excel ---
        save_data_to_excel(final_df, output_file_path)

    except FileNotFoundError:
        logger.error(f"Critical error: Input file not found at {input_file_path}")
    except Exception as e:
        logger.error(f"A critical error occurred in the main pipeline: {e}", exc_info=True)
    
    finally:
        # --- NEW: Step 6: Close the Browser ---
        # Always close the browser when the script finishes or crashes.
        close_browser_driver()
        
        end_time = time.time()
        logger.info(f"--- Pipeline Finished in {end_time - start_time:.2f} seconds ---")

if __name__ == "__main__":
    # Example for testing
    print("Testing Pipeline (Mocked)...")
    print("This function is intended to be called from main.py.")