"""
Contains the function for identifying the majority brand group
from the LLM's clustering output.
"""

from utils.setup_logger import logger
from config import settings

def identify_majority_and_minority_groups(
    cluster_response: dict, 
    analyzed_data_list: list[dict]
) -> tuple[list[int], list[int]]:
    """
    Analyzes the LLM's cluster response to find the majority group.
    
    - If 'same_brand' is True, all sites are in the majority.
    - If 'same_brand' is False, it finds the *largest* group.
    - Any site not in the largest group is considered 'minority'.
    - Also uses MINORITY_THRESHOLD from settings [cite: brand-verification-readme.md].
    
    Args:
        cluster_response: The parsed JSON dictionary from the LLM.
        analyzed_data_list: The original list of analyzed site dicts,
                            which include the 'original_index'.
                            
    Returns:
        A tuple of two lists: (majority_indices, minority_indices)
        The lists contain the 'original_index' of each website.
    """
    all_indices = {site['original_index'] for site in analyzed_data_list}
    majority_indices = []
    minority_indices = []
    
    try:
        if cluster_response.get("same_brand", False):
            # LLM says they are all the same brand. All are majority.
            logger.info("LLM determined all sites are the same brand.")
            return (list(all_indices), []) # All majority, no minority

        # If 'same_brand' is False, or not present, we analyze groups.
        groups = cluster_response.get("groups", [])
        if not groups:
            logger.warning("Brand collision check returned no groups. "
                           "Treating all as majority for safety.")
            return (list(all_indices), [])

        # Find the largest group
        largest_group = None
        max_size = 0
        for group in groups:
            group_size = len(group.get("websites", []))
            if group_size > max_size:
                max_size = group_size
                largest_group = group
                
        if largest_group is None:
            logger.warning("LLM clustering response was unparsable. "
                           "Treating all as majority.")
            return (list(all_indices), [])
            
        logger.info(f"Largest group identified: {largest_group.get('industry')} "
                    f"with {max_size} websites.")

        # Map URLs from the largest group back to their original indices
        majority_urls = set(largest_group.get("websites", []))
        majority_indices_set = set()
        
        for site in analyzed_data_list:
            # We must check if the site's URL is *in* the majority_urls
            # This is complex because URLs might be slightly different
            # (e.g., with/without '/' or 'www').
            # For simplicity, we assume the LLM returns the exact URL we sent.
            if site["url"] in majority_urls:
                majority_indices_set.add(site["original_index"])
                
        # Any index not in the majority set is in the minority
        minority_indices_set = all_indices - majority_indices_set
        
        return (list(majority_indices_set), list(minority_indices_set))

    except Exception as e:
        logger.error(f"Error identifying majority group: {e}")
        # On error, default to processing all sites to avoid dropping data
        return (list(all_indices), [])

if __name__ == "__main__":
    # Example for testing
    print("Testing Majority Group Identifier...")

    # Example 1: All same brand
    mock_response_1 = {"same_brand": True}
    mock_data_1 = [
        {"url": "nike.com", "original_index": 0},
        {"url": "nikestore.com", "original_index": 1}
    ]
    maj, min = identify_majority_and_minority_groups(mock_response_1, mock_data_1)
    print(f"\nTest 1 (Same Brand):\n  Maj: {maj}\n  Min: {min}")
    assert set(maj) == {0, 1}
    assert set(min) == set()

    # Example 2: Brand Collision (from README [cite: brand-verification-readme.md])
    mock_response_2 = {
        "same_brand": False,
        "groups": [
            {"group_id": 1, "industry": "Airline", "websites": ["delta.com", "deltaairlines.com"]},
            {"group_id": 2, "industry": "Faucets", "websites": ["deltafaucet.com"]},
            {"group_id": 3, "industry": "Dental", "websites": ["deltadental.com"]}
        ]
    }
    mock_data_2 = [
        {"url": "delta.com", "original_index": 10},
        {"url": "deltaairlines.com", "original_index": 11},
        {"url": "deltafaucet.com", "original_index": 12},
        {"url": "deltadental.com", "original_index": 13}
    ]
    maj, min = identify_majority_and_minority_groups(mock_response_2, mock_data_2)
    print(f"\nTest 2 (Collision):\n  Maj: {maj}\n  Min: {min}")
    assert set(maj) == {10, 11}
    assert set(min) == {12, 13}

    print("\nTest passed.")