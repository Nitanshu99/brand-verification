"""
Configuration settings for the brand verification system.

This file contains constants and settings referenced in the README,
such as model paths, processing thresholds, and redirect rules.
Values can be overridden by environment variables.
"""

import os
from dotenv import load_dotenv

# --- Load .env file immediately ---
load_dotenv() 
# ----------------------------------

# --- LLM Backend Configuration ---
# Options: "local" or "api"
LLM_BACKEND = os.getenv("LLM_BACKEND", "local").lower()

# --- 1. Local LLM Settings (GGUF) ---
# These are used if LLM_BACKEND="local"
# Default: The 8B model we were using
DEFAULT_HF_REPO = "bartowski/Meta-Llama-3.1-8B-Instruct-GGUF"
DEFAULT_MODEL_FILE = "Meta-Llama-3.1-8B-Instruct-Q8_0.gguf"

HF_REPO_ID = os.getenv("HF_REPO_ID", DEFAULT_HF_REPO)
HF_MODEL_FILENAME = os.getenv("HF_MODEL_FILENAME", DEFAULT_MODEL_FILE)

# Where to store/find the model locally
MODELS_DIR = "models"
LOCAL_MODEL_PATH = os.path.join(MODELS_DIR, HF_MODEL_FILENAME)

# Performance settings for Local
N_GPU_LAYERS = int(os.getenv("N_GPU_LAYERS", -1)) # -1 = all layers to GPU
N_CTX = int(os.getenv("N_CTX", 8192))


# --- 2. API LLM Settings ---
# These are used if LLM_BACKEND="api"
# Provider examples: "openai", "anthropic", "deepseek", "gemini", "groq"
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")
# Model examples: "gpt-4o", "claude-3-5-sonnet-20240620", "deepseek-chat"
LLM_API_MODEL = os.getenv("LLM_MODEL_NAME", "gpt-4o")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")


# --- SeleniumBase Configuration ---
HEADLESS = os.getenv("HEADLESS", "False").lower() == "true"
REQUEST_DELAY_SECONDS = int(os.getenv("REQUEST_DELAY_SECONDS", 2))
TIMEOUT_SECONDS = int(os.getenv("TIMEOUT_SECONDS", 30))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", 3))

# --- Decision Thresholds ---
MINORITY_THRESHOLD = float(os.getenv("MINORITY_THRESHOLD", 0.3))
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", 0.8))

# --- Logging Configuration ---
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = os.getenv("LOG_FILE", "logs/app.log")