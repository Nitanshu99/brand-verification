"""
Utility for downloading the language model from Hugging Face.
"""

import os
from huggingface_hub import hf_hub_download
from config import settings
from utils.setup_logger import logger

def download_model_if_not_exists():
    """
    Checks if the local model file exists based on settings.
    If not, it downloads it using the Repo ID and Filename from settings.
    """
    # Only relevant for Local backend
    if settings.LLM_BACKEND != "local":
        logger.info(f"Backend is set to '{settings.LLM_BACKEND}'. Skipping local model download.")
        return

    model_path = settings.LOCAL_MODEL_PATH
    repo_id = settings.HF_REPO_ID
    filename = settings.HF_MODEL_FILENAME
    
    if os.path.exists(model_path):
        logger.info(f"Local model already exists at: {model_path}")
        return

    logger.info(f"Model not found at {model_path}.")
    logger.info(f"Downloading {filename} from {repo_id}...")
    
    # Ensure the models directory exists
    models_dir = os.path.dirname(model_path)
    if not os.path.exists(models_dir):
        logger.info(f"Creating directory: {models_dir}")
        os.makedirs(models_dir)

    try:
        # --- FIX: Removed deprecated 'resume_download' and 'local_dir_use_symlinks' ---
        hf_hub_download(
            repo_id=repo_id,
            filename=filename,
            local_dir=models_dir
        )
        logger.info(f"Model downloaded successfully: {model_path}")
    
    except Exception as e:
        logger.error(f"Error downloading model: {e}")
        logger.error("Please check your .env configuration (HF_REPO_ID, HF_MODEL_FILENAME).")
        # Clean up partial download on error
        if os.path.exists(model_path):
             os.remove(model_path)
        raise

if __name__ == "__main__":
    # python -m utils.download_model
    from utils.setup_logger import setup_logging
    setup_logging()
    download_model_if_not_exists()