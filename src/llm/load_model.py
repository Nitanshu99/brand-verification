"""
Contains the function for loading the GGUF model into memory
using llama-cpp-python, optimized for Apple Silicon (M4).
"""

import os
from llama_cpp import Llama, LlamaGrammar
from config import settings
from utils.setup_logger import logger
# --- Global Model Singleton ---
# We keep the model and grammar in global variables so they are
# only loaded into memory *once*.
llm_model: Llama | None = None
llm_grammar: LlamaGrammar | None = None
# ------------------------------

# This is the standard, well-documented GBNF grammar for JSON.
# This is the "fool proof" way to ensure JSON output.
JSON_GBNF_GRAMMAR = r'''
root   ::= object
object ::= "{" ws ( string ":" ws value ( "," ws string ":" ws value )* )? "}" ws
array  ::= "[" ws ( value ( "," ws value )* )? "]" ws
value  ::= object | array | string | number | "true" | "false" | "null"
string ::= "\"" (
  [^"\\\x00-\x1F] |
  "\\" ( "\"" | "\\" | "/" | "b" | "f" | "n" | "r" | "t" | "u" [0-9a-fA-F]{4} )
)* "\"" ws
number ::= ("-"? ( "0" | [1-9] [0-9]* ) ( "." [0-9]+ )? ( [eE] [+-]? [0-9]+ )?) ws
ws     ::= ([ \t\n]*)
'''

def load_llm_model() -> Llama:
    """
    Loads the GGUF model specified in settings.py using llama-cpp-python.
    
    It offloads all layers to the GPU (Metal) for M4 performance.
    
    If the model is already loaded, it returns the existing instance.
    """
    global llm_model, llm_grammar
    
    # 1. Check if model is already loaded
    if llm_model is not None:
        logger.debug("LLM model is already loaded. Returning existing instance.")
        return llm_model
        
    # 2. Check if model file exists
    model_path = settings.MODEL_PATH
    if not os.path.exists(model_path):
        logger.error(f"Model file not found at: {model_path}")
        logger.error("Please run 'python -m utils.download_model' to download it.")
        raise FileNotFoundError(f"Model file not found: {model_path}")

    # 3. Load the model
    logger.info(f"Loading LLM model from: {model_path}")
    logger.info("This may take a minute or two...")
    
    try:
        llm_model = Llama(
            model_path=model_path,
            
            # --- Performance settings for M4 Mac ---
            n_gpu_layers=-1, # Offload *all* layers to the GPU (Metal)
            n_ctx=8192,      # 8k context window, handles long web content
            
            # --- Other settings ---
            n_batch=512,     # Batch size
            verbose=True     # Show llama.cpp logs
        )
        
        # 4. Compile and load the JSON grammar
        logger.info("Compiling JSON grammar...")
        llm_grammar = LlamaGrammar.from_string(JSON_GBNF_GRAMMAR)
        
        logger.info("LLM model and JSON grammar loaded successfully.")
        return llm_model
        
    except Exception as e:
        logger.error(f"Failed to load the LLM model: {e}")
        logger.error("Ensure you have 'llama-cpp-python' installed correctly.")
        logger.error("You might need to reinstall it with Metal support.")
        raise