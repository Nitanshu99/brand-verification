"""
Main entry point for the Brand Verification System.

This script initializes the application, parses command-line arguments,
downloads the model if necessary, and starts the verification pipeline
for all Excel files in the input directory.

Usage:
    python main.py
    python main.py --input_dir path/to/my/input --output_dir path/to/my/output
    python main.py --resume (or 'pause', 'continue')
    python main.py update
"""

import argparse
import os
import sys

# --- Setup Imports ---
# Set up the logger *before* any other application imports
# so that all modules use the same configured logger.
from utils.setup_logger import setup_logging, logger
from utils.download_model import download_model_if_not_exists

# --- Main Application Import ---
from src.orchestration.run_pipeline import run_pipeline

def main():
    """
    Main execution function.
    """
    # 1. Setup Logger
    setup_logging()

    # 2. Parse Command-Line Arguments
    parser = argparse.ArgumentParser(
        description="Brand Verification System (Batch Mode)"
    )
    parser.add_argument(
        "--input_dir",
        type=str,
        default="data/input/",
        help="Path to the directory containing input Excel files (default: data/input/)."
    )
    parser.add_argument(
        "--output_dir",
        type=str,
        default="data/output/",
        help="Path to the directory to save output results (default: data/output/)."
    )
    # NEW ARGUMENT FOR RESUMPTION/CONTINUE
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Resume processing from the last saved state in the output file."
    )
    parser.add_argument(
        "action",
        nargs='?',
        type=str.lower,
        default="run",
        help="Optional action: 'run' (default), 'resume'/'continue'/'pause', or 'update'."
    )
    args = parser.parse_args()
    
    input_dir = args.input_dir
    output_dir = args.output_dir
    
    # Determine if update mode should be active
    update_mode = args.action == 'update'
    
    # Determine if resume mode should be active based on flags/actions
    resume_mode = args.resume or args.action in ['resume', 'continue', 'pause']

    # If update mode is active, it overrides resume mode (start fresh)
    if update_mode:
        resume_mode = False

    logger.info(f"Input directory set to: {input_dir}")
    logger.info(f"Output directory set to: {output_dir}")
    logger.info(f"Resume Mode: {resume_mode}")
    logger.info(f"Update Mode: {update_mode}")

    try:
        if args.action == 'pause':
            logger.info("Action is 'pause'. Exiting pipeline after initialization check.")
            sys.exit(0)
            
        # 3. Download Model (if necessary)
        logger.info("Checking for model file...")
        download_model_if_not_exists()
        logger.info("Model check complete.")

        # 4. Find and process all Excel files
        logger.info(f"Scanning for Excel files in: {input_dir}")
        
        # Ensure output directory exists
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            logger.info(f"Created output directory: {output_dir}")
            
        # Find .xlsx and .xls files, ignore temporary lock files (starting with ~)
        files_to_process = [
            f for f in os.listdir(input_dir) 
            if f.endswith(('.xlsx', '.xls')) and not f.startswith('~')
        ]
        
        if not files_to_process:
            logger.warning(f"No Excel files (.xlsx, .xls) found in {input_dir}. Exiting.")
            sys.exit(0)
            
        logger.info(f"Found {len(files_to_process)} files to process: {files_to_process}")

        # 5. Run the Pipeline for each file
        for filename in files_to_process:
            input_path = os.path.join(input_dir, filename)
            
            # Create the corresponding output path
            base, ext = os.path.splitext(filename)
            output_filename = f"{base}_results{ext}"
            output_path = os.path.join(output_dir, output_filename)
            output_path = os.path.normpath(output_path) # Clean up path

            logger.info(f"--- Starting pipeline for: {filename} ---")
            
            # Run the pipeline for this single file, passing both flags
            # This line now correctly matches the run_pipeline signature:
            run_pipeline(input_path, output_path, resume=resume_mode, update=update_mode) 
            
            logger.info(f"--- Pipeline complete for: {filename}. Results saved to: {output_path} ---")

        logger.info("All files processed successfully.")
        
    except FileNotFoundError:
        logger.error(f"Error: Input directory not found at {input_dir}")
        logger.error("Please check that your --input_dir path is correct.")
        sys.exit(1)
    except Exception as e:
        logger.error(f"An unhandled error occurred: {e}", exc_info=True)
        logger.error("The pipeline failed. See the log file for details.")
        sys.exit(1)

if __name__ == "__main__":
    main()