"""
Utility for downloading the language model from Hugging Face.
"""

import os
from huggingface_hub import hf_hub_download
from config import settings

# This is the specific 13B 8-bit GGUF model we discussed.
# GGUF is the recommended format for running on Apple Silicon.
MODEL_REPO_ID = "bartowski/Meta-Llama-3.1-8B-Instruct-GGUF"
MODEL_FILENAME = "Meta-Llama-3.1-8B-Instruct-Q8_0.gguf"
MODEL_PATH = settings.MODEL_PATH

def download_model_if_not_exists():
    """
    Checks if the model file exists at the path specified in settings.
    If not, it downloads the model from Hugging Face.
    """
    if os.path.exists(MODEL_PATH):
        print(f"Model already exists: {MODEL_PATH}")
        return

    print(f"Model not found. Downloading {MODEL_FILENAME} to {MODEL_PATH}...")
    
    # Ensure the models directory exists
    # os.path.dirname(MODEL_PATH) will give "models"
    models_dir = os.path.dirname(MODEL_PATH)
    if not os.path.exists(models_dir):
        print(f"Creating directory: {models_dir}")
        os.makedirs(models_dir)

    try:
        # Download the file to the target path
        hf_hub_download(
            repo_id=MODEL_REPO_ID,
            filename=MODEL_FILENAME,
            local_dir=models_dir,
            local_dir_use_symlinks=False, # Good practice to copy the file directly
            # GGUF file is large, so we use the non-default etag-based resume
            resume_download=True 
        )
        
        # The download saves to local_dir, but we want our exact path
        # hf_hub_download might save it as models/Meta-Llama-3.1-13B-Instruct-8-Bit.GGUF
        # Let's ensure the file is at the exact MODEL_PATH
        # hf_hub_download should place it correctly, but let's double-check
        
        # After download, the file will be at os.path.join(models_dir, MODEL_FILENAME)
        # which is exactly what MODEL_PATH is set to in settings.py. So no rename is needed.
        
        print(f"Model downloaded successfully: {MODEL_PATH}")
    
    except Exception as e:
        print(f"Error downloading model: {e}")
        print("Please check your internet connection and Hugging Face token.")
        # Clean up partial download? hf_hub_download usually handles this.
        if os.path.exists(MODEL_PATH):
             os.remove(MODEL_PATH) # Remove partial file on error
        raise

if __name__ == "__main__":
    # This allows you to run this file directly to download the model
    # python -m utils.download_model
    print("Running model download check...")
    download_model_if_not_exists()