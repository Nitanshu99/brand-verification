"""
Contains the function for writing the processed DataFrame to an output Excel file.
"""

import pandas as pd
import os
from utils.setup_logger import logger
# Import the internal column names from read_excel.py for consistency
from src.excel.read_excel import INTERNAL_URL_COL, INTERNAL_BRAND_COL

# Define the new output columns as specified in the README
FLAG_COL = "Flag"
REASON_COL = "Reason"

def save_data_to_excel(df: pd.DataFrame, output_path: str):
    """
    Saves the processed DataFrame to a new Excel file.
    
    It ensures the column order matches the README:
    [Website URL], [Brand Name], [Flag], [Reason], ...[all other columns]
    """
    logger.info(f"Saving processed data to: {output_path}")
    
    try:
        # Ensure the output directory exists
        output_dir = os.path.dirname(output_path)
        if not os.path.exists(output_dir) and output_dir:
            os.makedirs(output_dir)
            logger.debug(f"Created output directory: {output_dir}")
            
        # Define the desired column order
        # Start with the 4 key columns
        final_columns = [INTERNAL_URL_COL, INTERNAL_BRAND_COL, FLAG_COL, REASON_COL]
        
        # Add all other columns from the original DataFrame,
        # ensuring we don't duplicate the 4 we just added.
        for col in df.columns:
            if col not in final_columns:
                final_columns.append(col)
        
        # Filter the DataFrame to only include columns that actually exist
        # This prevents errors if a column is missing (e.g., 'Other Data')
        existing_columns = [col for col in final_columns if col in df.columns]
        
        # Re-order the DataFrame
        df_to_save = df[existing_columns]
        
        # Save to Excel
        df_to_save.to_excel(output_path, index=False, engine='openpyxl')
        
        logger.info(f"Successfully saved {len(df)} rows to {output_path}")
        
    except PermissionError:
        logger.error(f"Permission denied. Could not write to: {output_path}")
        logger.error("Please close the file if it is open in another program.")
        raise
    except Exception as e:
        logger.error(f"Failed to save Excel file {output_path}: {e}")
        raise

if __name__ == "__main__":
    # Example for testing
    print("Testing Excel writer...")
    try:
        # Create a dummy DataFrame that mimics processed data
        dummy_data = {
            "Other Data": ["A", "B", "C"],
            INTERNAL_URL_COL: ["nike.com", "apple.com", "http://www.delta.com"],
            INTERNAL_BRAND_COL: ["Nike", "Apple", "Delta"],
            FLAG_COL: [0, 1, 1],
            REASON_COL: ["Pass: legitimate with cart", "Fake brand site", "Website redirects"]
        }
        dummy_df = pd.DataFrame(dummy_data)
        
        output_file = "dummy_output.xlsx"
        save_data_to_excel(dummy_df, output_file)
        
        # Read the file back to check column order
        print(f"File '{output_file}' saved. Reading back to verify...")
        df_check = pd.read_excel(output_file)
        
        print("Columns in saved file:")
        print(list(df_check.columns))
        
        # Check if the first 4 columns are correct
        assert list(df_check.columns)[:4] == [INTERNAL_URL_COL, INTERNAL_BRAND_COL, FLAG_COL, REASON_COL]
        assert "Other Data" in df_check.columns
        print("\nTest passed. Column order is correct.")
        
        import os
        os.remove(output_file)
        
    except Exception as e:
        print(f"Test failed: {e}")