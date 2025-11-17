"""
Configuration settings for the brand verification system.

This file contains constants and settings referenced in the README,
such as model paths, processing thresholds, and redirect rules.
Values can be overridden by environment variables.
"""

import os

# --- Model Configuration ---
# Based on our discussion for a 16GB M4 Mac, we are defaulting to a
# 13B 8-bit model.
#
# !!! IMPORTANT !!!
# You must download this model and update the path below.
# This path is now updated to point to the specific file our
# download_model.py script will fetch.
DEFAULT_MODEL_PATH = "models/Meta-Llama-3.1-8B-Instruct-Q8_0.gguf"
MODEL_PATH = os.getenv("MODEL_PATH", DEFAULT_MODEL_PATH)

# Set quantization to 8-bit for the 13B model.
# Options from README: "8bit", "4bit", None [cite: brand-verification-readme.md]
QUANTIZATION = os.getenv("QUANTIZATION", "8bit")


# --- SeleniumBase Configuration ---
# Per your report, HEADLESS must be False to allow the 
# CAPTCHA clicker (driver.uc_gui_click_captcha()) to function.
# You can override this by setting HEADLESS="True" in your .env file
# if you want to run without a visible browser.
HEADLESS = os.getenv("HEADLESS", "False").lower() == "true"

# Polite delay between scraping attempts (from your report on resilience)
REQUEST_DELAY_SECONDS = int(os.getenv("REQUEST_DELAY_SECONDS", 2))

# Timeout for website page loads
TIMEOUT_SECONDS = int(os.getenv("TIMEOUT_SECONDS", 30))

# Max retries for failed website scrapes
MAX_RETRIES = int(os.getenv("MAX_RETRIES", 3))


# --- Old/Unused 'requests' library settings ---
# BATCH_SIZE = int(os.getenv("BATCH_SIZE", 10))
# ALLOW_REDIRECTS = os.getenv("ALLOW_REDIRECTS", "True").lower() == "true"
# MAX_REDIRECTS = int(os.getenv("MAX_REDIRECTS", 5))
# FLAG_ALL_REDIRECTS = os.getenv("FLAG_ALL_REDIRECTS", "True").lower() == "true"


# --- Decision Thresholds ---
# Thresholds from README [cite: brand-verification-readme.md]
MINORITY_THRESHOLD = float(os.getenv("MINORITY_THRESHOLD", 0.3))
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", 0.8))

# --- Logging Configuration ---
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = os.getenv("LOG_FILE", "logs/app.log")