"""
Contains a utility function for safely parsing the JSON
output from the LLM.
"""

import json
import re
from utils.setup_logger import logger

def parse_llm_json_response(
    llm_response_str: str | None, 
    log_context: str = "LLM"
) -> dict:
    """
    Safely parses a raw JSON string response from the LLM.
    
    This regex looks for the first complete JSON object or array
    (starting with { or [ and ending with } or ]).
    It handles nested objects.
    """
    if not llm_response_str:
        logger.warning(f"No LLM response provided for parsing ({log_context}).")
        return {"error": "No LLM response"}

    try:
        # This regex finds the first { or [ and matches until the
        # corresponding } or ]. This is more robust than find()
        # and rfind() and will ignore extra text.
        match = re.search(
            r'(\{.*\}|\[.*\])', 
            llm_response_str, 
            re.DOTALL
        )
        
        if not match:
            logger.error(f"LLM response did not contain valid JSON "
                         f"({log_context}): {llm_response_str}")
            return {"error": "LLM response was not valid JSON"}
            
        json_str = match.group(0)
        parsed_response = json.loads(json_str)
        
        return parsed_response
        
    except json.JSONDecodeError as e:
        logger.error(f"Failed to decode LLM JSON ({log_context}): {e}")
        logger.debug(f"LLM raw response: {llm_response_str}")
        logger.debug(f"Attempted to parse: {json_str}")
        return {"error": "Failed to decode LLM JSON", "response": llm_response_str}
    except Exception as e:
        logger.error(f"Unexpected error parsing LLM response ({log_context}): {e}")
        return {"error": str(e)}

if __name__ == "__main__":
    # Example for testing
    print("Testing LLM JSON Parser...")

    # Test 1: Valid JSON
    test_json_1 = 'Here is the JSON: {"has_functional_cart": true, "confidence": 0.9} That is all.'
    parsed_1 = parse_llm_json_response(test_json_1, "Test 1")
    print(f"\nTest 1 (Valid with extra text):\n{parsed_1}")
    assert parsed_1.get("has_functional_cart") == True

    # Test 2: Invalid JSON
    test_json_2 = '{"key": "value",}'
    parsed_2 = parse_llm_json_response(test_json_2, "Test 2")
    print(f"\nTest 2 (Invalid JSON):\n{parsed_2}")
    assert "error" in parsed_2

    # Test 3: No JSON
    test_json_3 = "I am not sure."
    parsed_3 = parse_llm_json_response(test_json_3, "Test 3")
    print(f"\nTest 3 (No JSON):\n{parsed_3}")
    assert parsed_3.get("error") == "LLM response was not valid JSON"

    # Test 4: Array
    test_json_4 = '... [1, 2, 3] ...'
    parsed_4 = parse_llm_json_response(test_json_4, "Test 4")
    print(f"\nTest 4 (Valid Array):\n{parsed_4}")
    assert parsed_4[0] == 1
    
    print("\nTest passed.")