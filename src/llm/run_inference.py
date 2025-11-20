"""
Contains the function for running a prompt through the LLM.
Supports both LOCAL (llama_cpp) and API (litellm) backends.
"""

import re
import json
import sys
from typing import cast, Dict, Any
from config import settings
from utils.setup_logger import logger

# Imports for Local
from src.llm.load_model import load_llm_model, llm_grammar, llm_model

# Imports for API
try:
    import litellm
    # Mute litellm logger spam
    litellm.suppress_debug_info = True
except ImportError:
    pass # Handle below if missing

def run_llm_inference(prompt: str) -> str | None:
    """
    Runs the provided prompt string through the configured LLM backend.
    
    Args:
        prompt: The full prompt string, typically including "System:" and "User:".
        
    Returns:
        The raw string content of the LLM's response (expected to be JSON),
        or None if inference fails.
    """
    try:
        # 1. Parse the prompt into System/User messages
        # This logic is shared for both backends
        system_match = re.search(r"System: (.*?)\n\nUser:", prompt, re.DOTALL)
        user_match = re.search(r"\n\nUser:(.*)", prompt, re.DOTALL)
        
        if not system_match or not user_match:
            logger.error(f"Failed to parse prompt format.")
            return None
            
        system_content = system_match.group(1).strip()
        user_content = user_match.group(1).strip()
        
        messages = [
            {"role": "system", "content": system_content},
            {"role": "user", "content": user_content}
        ]
        
        # 2. Route based on Backend
        if settings.LLM_BACKEND == "local":
            return _run_local_inference(messages)
        elif settings.LLM_BACKEND == "api":
            return _run_api_inference(messages)
        else:
            logger.error(f"Unknown backend: {settings.LLM_BACKEND}")
            return None

    except Exception as e:
        logger.error(f"An error occurred during LLM inference: {e}", exc_info=True)
        return None


def _run_local_inference(messages: list) -> str | None:
    """Helper for running llama_cpp inference with streaming and limits."""
    # Ensure model is loaded (this returns the singleton if already loaded)
    llm = load_llm_model() 
    
    # FIX: Type check for llm to satisfy Pylance
    if llm is None:
        logger.error("Local LLM model failed to load or is None.")
        return None

    # Import global grammar from load_model module (it was initialized there)
    from src.llm.load_model import llm_grammar
    
    logger.debug("Running LOCAL inference...")
    
    try:
        # --- FIX 1: Enable Streaming and Max Tokens ---
        # This prevents the model from hanging indefinitely or filling RAM
        stream = llm.create_chat_completion(
            messages=messages,
            grammar=llm_grammar, # Enforce JSON
            temperature=0.0,
            max_tokens=1024,    # Limit generation to avoid infinite loops
            stream=True         # Enable streaming to process output in chunks
        )
        
        full_content = ""
        chunk_count = 0
        
        # --- FIX 2: Visual Heartbeat ---
        # Print a dot so you know the script is alive and thinking
        print("LLM Generating...", end="", flush=True)
        
        for chunk in stream:
            chunk = cast(Dict[str, Any], chunk) # Type cast for Pylance
            
            if "choices" in chunk and len(chunk["choices"]) > 0:
                delta = chunk["choices"][0].get("delta", {})
                content = delta.get("content", "")
                if content:
                    full_content += content
                    chunk_count += 1
                    # Print a dot every few tokens
                    if chunk_count % 5 == 0:
                        print(".", end="", flush=True)
        
        print(" Done.") # New line after generation finishes
        
        if full_content:
            return full_content
        return None

    except Exception as e:
        print("") # Ensure newline if crash
        logger.error(f"Local inference failed: {e}")
        return None


def _run_api_inference(messages: list) -> str | None:
    """Helper for running API inference via Litellm."""
    import litellm # Import inside function to avoid crash if not used/installed
    
    provider = settings.LLM_PROVIDER
    model_name = settings.LLM_API_MODEL
    api_key = settings.LLM_API_KEY
    
    # Construct the model string for litellm (e.g., "openai/gpt-4o")
    full_model_string = f"{provider}/{model_name}" if "/" not in model_name else model_name
    
    logger.debug(f"Running API inference on {full_model_string}...")

    try:
        response = litellm.completion(
            model=full_model_string,
            messages=messages,
            api_key=api_key,
            temperature=0.0,
            max_tokens=1024, # Safety limit
            response_format={"type": "json_object"}, # Request JSON mode from API
            drop_params=True # Ignore unsupported params (like grammar)
        )
        
        # FIX: Cast response to Dict[str, Any] to satisfy Pylance
        response = cast(Dict[str, Any], response)
        
        if (response and "choices" in response and len(response["choices"]) > 0):
            content = response["choices"][0]["message"]["content"]
            return content
        return None
        
    except Exception as e:
        logger.error(f"API inference failed ({full_model_string}): {e}")
        return None