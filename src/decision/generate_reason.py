"""
Contains the function for finalizing the reason string
to meet output requirements.
"""
from utils.setup_logger import logger
from typing import Optional

# A default reason if something goes wrong
REASON_UNSPECIFIED = "Flagged for manual review"
def finalize_reason(reason_string: Optional[str]) -> str:
    """
    Finalizes the reason string to ensure it meets the
    output requirements (e.g., max 5 words from README [cite: brand-verification-readme.md]).
    
    Args:
        reason_string: The reason string from apply_decision_matrix.
        
    Returns:
        A formatted reason string, truncated to 5 words if necessary.
    """
    if not reason_string or not isinstance(reason_string, str):
        logger.warning(f"Invalid reason provided: {reason_string}. "
                       f"Defaulting to '{REASON_UNSPECIFIED}'")
        reason_string = REASON_UNSPECIFIED
        
    words = reason_string.split()
    
    # Enforce the 5-word limit from the README
    if len(words) > 5:
        final_reason = " ".join(words[:5])
        logger.debug(f"Truncating reason: '{reason_string}' -> '{final_reason}'")
        return final_reason
        
    return reason_string

if __name__ == "__main__":
    # Example for testing
    print("Testing Reason Finalizer...")
    
    # Test 1: Valid reason (under 5 words)
    r1 = "Pass: legitimate with cart"
    print(f"Test 1: {finalize_reason(r1)}")
    assert finalize_reason(r1) == "Pass: legitimate with cart"

    # Test 2: Valid reason (at 5 words)
    r2 = "Website redirects to different domain"
    # This is 5 words, should be fine.
    # Ah, my `apply_decision_matrix` has "Website redirects" (2 words).
    # Let's test a different 5-word one.
    r2_test = "This is a 5 word reason"
    print(f"Test 2: {finalize_reason(r2_test)}")
    assert finalize_reason(r2_test) == "This is a 5 word reason"
    
    # Test 3: Too long
    r3 = "This reason is definitely too long, it must be truncated"
    print(f"Test 3: {finalize_reason(r3)}")
    assert finalize_reason(r3) == "This reason is definitely too"

    # Test 4: Empty or None
    r4 = None
    print(f"Test 4: {finalize_reason(r4)}")
    assert finalize_reason(r4) == REASON_UNSPECIFIED

    print("\nTest passed.")