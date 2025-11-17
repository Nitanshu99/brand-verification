"""
Contains the function for flagging all websites identified as
belonging to a minority brand group.
"""

import pandas as pd
from utils.setup_logger import logger
# Import the column names from the excel writer
from src.excel.write_excel import FLAG_COL, REASON_COL

# The reason code from the README [cite: brand-verification-readme.md]
MINORITY_REASON = "Different brand entity"

def flag_minority_websites(
    df: pd.DataFrame, 
    minority_indices: list[int]
) -> pd.DataFrame:
    """
    Updates the main DataFrame to flag all rows identified
    as belonging to a minority brand group.
    
    It sets Flag = 1 and Reason = "Different brand entity" for
    each index in the minority_indices list.
    """
    if not minority_indices:
        logger.info("No minority websites to flag.")
        return df
        
    logger.info(f"Flagging {len(minority_indices)} minority websites "
                f"with reason: '{MINORITY_REASON}'")

    try:
        # Use .loc to update the DataFrame in place for the specified indices
        df.loc[minority_indices, FLAG_COL] = 1
        df.loc[minority_indices, REASON_COL] = MINORITY_REASON
        
        return df
        
    except KeyError as e:
        logger.error(f"Failed to flag minority websites. "
                       f"Index not found: {e}")
        # This shouldn't happen if indices come from the same DataFrame
        return df
    except Exception as e:
        logger.error(f"An error occurred while flagging minority sites: {e}")
        return df

if __name__ == "__main__":
    # Example for testing
    print("Testing Minority Flagger...")
    try:
        from src.excel.read_excel import INTERNAL_URL_COL, INTERNAL_BRAND_COL
        
        # Create a dummy DataFrame
        dummy_data = {
            INTERNAL_URL_COL: ["d.com", "d-air.com", "d-faucet.com", "d-dental.com"],
            INTERNAL_BRAND_COL: ["Delta", "Delta", "Delta", "Delta"],
            FLAG_COL: [None, None, None, None], # Start with no flags
            REASON_COL: [None, None, None, None]
        }
        dummy_df = pd.DataFrame(dummy_data)
        
        # Indices 2 and 3 are the minority (from 'identify_majority' test)
        minority_indices_to_flag = [2, 3]
        
        print("\nOriginal DataFrame:")
        print(dummy_df)
        
        flagged_df = flag_minority_websites(dummy_df, minority_indices_to_flag)
        
        print("\nFlagged DataFrame:")
        print(flagged_df)
        
        # Check that rows 2 and 3 are flagged
        assert flagged_df.loc[2, FLAG_COL] == 1
        assert flagged_df.loc[2, REASON_COL] == MINORITY_REASON
        assert flagged_df.loc[3, FLAG_COL] == 1
        assert flagged_df.loc[3, REASON_COL] == MINORITY_REASON
        
        # Check that rows 0 and 1 are untouched
        assert pd.isna(flagged_df.loc[0, FLAG_COL])
        assert pd.isna(flagged_df.loc[1, REASON_COL])
        
        print("\nTest passed.")
        
    except Exception as e:
        print(f"Test failed: {e}")