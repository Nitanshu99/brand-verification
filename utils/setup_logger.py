"""
Utility for setting up the application logger.
"""

import logging
import os
from config import settings

def setup_logging():
    """
    Configures and returns a logger that writes to both console and file.
    
    The log level and file path are read from the config/settings.py file.
    It creates the log directory if it doesn't exist.
    """
    # Get the root logger
    logger = logging.getLogger("brand_verification")
    
    # Set the logging level from settings
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
    logger.setLevel(log_level)

    # Prevent duplicate handlers if this is called multiple times
    if logger.hasHandlers():
        return logger

    # --- Create File Handler ---
    
    # Ensure the log directory exists
    log_dir = os.path.dirname(settings.LOG_FILE)
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    # Create file handler
    file_handler = logging.FileHandler(settings.LOG_FILE, mode='a')
    file_handler.setLevel(log_level)

    # --- Create Console Handler ---
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)

    # --- Create Formatter ---
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Set formatter for both handlers
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    # Add handlers to the logger
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    logger.info("Logging configured successfully.")
    
    return logger

# You can create a global logger instance for easy import in other modules
logger = setup_logging()