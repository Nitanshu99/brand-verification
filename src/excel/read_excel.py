"""
Contains the function for reading and loading data from the input Excel file.
"""

import pandas as pd
from utils.setup_logger import logger

# Standard column names we will use throughout the application
# This avoids issues if the user's file has slightly different header names.
INTERNAL_URL_COL = "Website URL"
INTERNAL_BRAND_COL = "Brand Name"

def load_data_from_excel(file_path: str) -> pd.DataFrame:
    """
    Loads data from the specified Excel file.
    
    It reads the file, assumes Column A is the URL and Column E is the
    Brand Name, and renames them to
    internal standard names for consistent processing.
    
    All other columns are preserved.
    """
    logger.info(f"Loading data from Excel file: {file_path}")
    
    try:
        df = pd.read_excel(file_path, header=0) # Assume first row is headers
        
        if df.empty:
            logger.warning(f"The file is empty: {file_path}")
            return df
            
        if len(df.columns) < 5:
            logger.error(f"File must have at least 5 columns to read URL from A and Brand Name from E. Found: {len(df.columns)}")
            raise ValueError("Insufficient columns in Excel file.")
            
        # Get the original names of the required columns (A and E)
        original_url_col = df.columns[0]
        original_brand_col = df.columns[4]
        
        # Rename them for internal consistency
        df.rename(columns={
            original_url_col: INTERNAL_URL_COL,
            original_brand_col: INTERNAL_BRAND_COL
        }, inplace=True)
        
        logger.info(f"Successfully loaded {len(df)} rows.")
        logger.debug(f"Renamed '{original_url_col}' to '{INTERNAL_URL_COL}'")
        logger.debug(f"Renamed '{original_brand_col}' to '{INTERNAL_BRAND_COL}'")
        
        return df

    except FileNotFoundError:
        logger.error(f"Input file not found: {file_path}")
        raise
    except Exception as e:
        logger.error(f"Failed to read Excel file {file_path}: {e}")
        raise

if __name__ == "__main__":
    # Example for testing (assumes a dummy file exists)
    # You would need to create a 'dummy_input.xlsx' for this to run.
    print("Testing Excel reader...")
    try:
        # Create a dummy file for testing
        dummy_data = {
            "URL Col A": ["nike.com", "apple.com", "http://www.delta.com"],
            "Col B": ["B1", "B2", "B3"],
            "Col C": ["C1", "C2", "C3"],
            "Col D": ["D1", "D2", "D3"],
            "Brand Col E": ["Nike", "Apple", "Delta"]
        }

        dummy_df = pd.DataFrame(dummy_data)
        dummy_df.to_excel("dummy_input.xlsx", index=False)
        
        df = load_data_from_excel("dummy_input.xlsx")
        print("File loaded. DataFrame head:")
        print(df.head())
        print("\nColumns:")
        print(df.columns)
        
        # Check if internal names are present
        assert INTERNAL_URL_COL in df.columns
        assert INTERNAL_BRAND_COL in df.columns
        assert "Col B" in df.columns # Check another column is preserved
        print("\nTest passed.")
        
        import os
        os.remove("dummy_input.xlsx")
        
    except Exception as e:
        print(f"Test failed (this might be expected if pandas isn't installed): {e}")