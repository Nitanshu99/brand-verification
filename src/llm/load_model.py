"""
Contains the function for preparing the LLM backend.

- For LOCAL: It loads the GGUF model into memory.
- For API: It configures the API client settings.
"""

import os
import sys
from llama_cpp import Llama, LlamaGrammar
from config import settings
from utils.setup_logger import logger
from utils.download_model import download_model_if_not_exists

# Global Singleton for Local Model
llm_model: Llama | None = None
llm_grammar: LlamaGrammar | None = None

# Standard GBNF Grammar for JSON (Used for Local only)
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

def load_llm_model():
    """
    Prepares the LLM for inference.
    
    - If BACKEND='local': Checks for file, downloads if missing, loads model into RAM/VRAM.
    - If BACKEND='api': Checks if API Key is set.
    """
    global llm_model, llm_grammar

    mode = settings.LLM_BACKEND
    
    if mode == "local":
        # 1. Local Mode Logic
        if llm_model is not None:
            return llm_model # Already loaded

        logger.info(f"Initializing LOCAL LLM backend using {settings.HF_MODEL_FILENAME}...")
        
        # Ensure model exists (Auto-Download)
        download_model_if_not_exists()
        
        model_path = settings.LOCAL_MODEL_PATH
        if not os.path.exists(model_path):
            logger.critical(f"Model file missing after download attempt: {model_path}")
            sys.exit(1)

        try:
            logger.info(f"Loading model into memory (n_ctx={settings.N_CTX}, n_gpu_layers={settings.N_GPU_LAYERS})...")
            llm_model = Llama(
                model_path=model_path,
                n_gpu_layers=settings.N_GPU_LAYERS,
                n_ctx=settings.N_CTX,
                n_batch=512,
                verbose=True
            )
            logger.info("Compiling JSON grammar...")
            llm_grammar = LlamaGrammar.from_string(JSON_GBNF_GRAMMAR)
            logger.info("Local LLM loaded successfully.")
            return llm_model

        except Exception as e:
            logger.error(f"Failed to load Local LLM: {e}")
            raise

    elif mode == "api":
        # 2. API Mode Logic
        logger.info(f"Initializing API LLM backend (Provider: {settings.LLM_PROVIDER})...")
        
        if not settings.LLM_API_KEY:
            logger.critical("LLM_BACKEND is 'api' but LLM_API_KEY is missing in settings/env.")
            sys.exit(1)
            
        # We don't "load" anything heavy here. Just confirming config is good.
        logger.info(f"API Backend ready. Target model: {settings.LLM_API_MODEL}")
        return None
    
    else:
        logger.error(f"Invalid LLM_BACKEND setting: {mode}. Use 'local' or 'api'.")
        sys.exit(1)