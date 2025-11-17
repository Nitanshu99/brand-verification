"""
Contains the function for grouping the loaded data by Brand Name.
"""

import pandas as pd
from pandas.api.types import is_string_dtype # type: ignore
from utils.setup_logger import logger
from typing import Any
from src.excel.read_excel import INTERNAL_BRAND_COL
def group_data_by_brand(df: pd.DataFrame) -> Any:
    """
    Groups the DataFrame by the internal brand name column.
    
    This is Step 2 of the processing flow [cite: brand-verification-readme.md], 
    allowing for processing
    websites in batches corresponding to each brand.
    """
    logger.info("Grouping %d rows by '%s'...", len(df), INTERNAL_BRAND_COL)
    
    if INTERNAL_BRAND_COL not in df.columns:
        logger.error("Cannot group by brand. Column '%s' not found.", INTERNAL_BRAND_COL)
        raise KeyError(f"Missing required column: {INTERNAL_BRAND_COL}")
        
    # Optional: Clean up brand names (e.g., strip whitespace)
    if is_string_dtype(df[INTERNAL_BRAND_COL]):
        df[INTERNAL_BRAND_COL] = df[INTERNAL_BRAND_COL].str.strip()
        
    # Group the DataFrame
    grouped_data = df.groupby(INTERNAL_BRAND_COL)
    
    logger.info("Data grouped into %d unique brands.", grouped_data.ngroups)
    
    return grouped_data

if __name__ == "__main__":
    # Example for testing
    print("Testing brand grouper...")
    try:
        from src.excel.read_excel import INTERNAL_URL_COL
        
        # Create a dummy DataFrame
        dummy_data = {
            INTERNAL_URL_COL: ["n.com", "a.com", "d.com", "n2.com", "a2.com"],
            INTERNAL_BRAND_COL: ["  Nike  ", "Apple", "Delta", "Nike", "  Apple  "],
            "Other Data": ["A", "B", "C", "D", "E"]
        }
        dummy_df = pd.DataFrame(dummy_data)
        
        print("Original DataFrame:")
        print(dummy_df)
        
        grouped = group_data_by_brand(dummy_df)
        
        print(f"\nSuccessfully grouped into {grouped.ngroups} brands.")
        
        # Check the groups
        for brand_name, brand_group_df in grouped:
            print(f"\n--- Brand: '{brand_name}' ---")
            print(brand_group_df)
            
        assert grouped.ngroups == 3
        assert len(grouped.get_group("Nike")) == 2
        assert len(grouped.get_group("Apple")) == 2
        assert len(grouped.get_group("Delta")) == 1
        
        print("\nTest passed. Groups are correct.")
        
    except (KeyError, AssertionError) as e:
        print("Test failed: %s" % e)