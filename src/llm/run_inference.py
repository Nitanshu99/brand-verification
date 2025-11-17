"""
Contains the function for running a prompt through the loaded LLM
and getting a response.
"""

import re
from src.llm.load_model import load_llm_model, llm_grammar
from utils.setup_logger import logger
from llama_cpp import Llama, ChatCompletionRequestMessage

def run_llm_inference(prompt: str) -> str | None:
    """
    Runs the provided prompt string through the loaded LLM.
    
    This function parses the System/User prompt format and uses
    create_chat_completion to get a structured JSON response.
    
    Args:
        prompt: The full prompt string, including "System:" and "User:".
        
    Returns:
        The string content of the LLM's response (expected to be JSON),
        or None if inference fails.
    """
    try:
        # 1. Load the model (gets the singleton instance)
        llm: Llama = load_llm_model()
        
        # 2. Parse the prompt into system and user messages
        # We expect the format from config/prompts.py
        system_match = re.search(r"System: (.*?)\n\nUser:", prompt, re.DOTALL)
        user_match = re.search(r"\n\nUser:(.*)", prompt, re.DOTALL)
        
        if not system_match or not user_match:
            logger.error(f"Failed to parse prompt format: {prompt[:100]}...")
            return None
            
        system_content = system_match.group(1).strip()
        user_content = user_match.group(1).strip()
        
        messages: list[ChatCompletionRequestMessage] = [
            {"role": "system", "content": system_content},
            {"role": "user", "content": user_content}
        ]
        
        logger.debug(f"Running LLM inference for prompt: {user_content[:50]}...")
        
        # 3. Run the inference
        # This is the "fool proof" solution from the documentation.
        # We REMOVE the "response_format" argument and
        # ADD the "grammar" argument, which is loaded from load_model.py.
        response = llm.create_chat_completion(
            messages=messages,
            grammar=llm_grammar, # Use the pre-compiled grammar
            temperature=0.0, # Low temp for deterministic JSON output
            stream=False      # Explicitly tell the type-checker we want a dict
        )
        # This assert statement FIXES the static type-checking error.
        assert isinstance(response, dict)
        
        # 4. Correctly parse the dictionary response
        # The response is a single 'dict', not an iterator
        if (
            response
            and "choices" in response
            and response["choices"]
            and "message" in response["choices"][0]
            and "content" in response["choices"][0]["message"]
        ):
            response_text = response["choices"][0]["message"]["content"]
            logger.debug(f"LLM raw response: {response_text}")
            return response_text
        else:
            logger.error("LLM returned no content in response.")
            return None
            
    except Exception as e:
        logger.error(f"An error occurred during LLM inference: {e}", exc_info=True)
        return None

if __name__ == "__main__":
    # Example for testing
    print("Testing LLM Inference (Mocked)...")
    print("This file requires a loaded model (from load_model.py) to run.")
    print("Please run 'python -m utils.download_model' first.")
    print("\nTo test, you would run a function that calls this, e.g.:")
    print("  python -m src.collision.cluster_by_brand")