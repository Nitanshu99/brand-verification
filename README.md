# Brand Verification System

A Python-based system that verifies website legitimacy and e-commerce functionality for brands. The system processes Excel files containing brand names and website URLs, then flags websites that are either illegitimate, lack shopping cart functionality, redirect to other domains, or belong to different brands with the same name.

This project runs 100% locally, using a local GGUF model for all AI analysis and a local "stealth" browser (SeleniumBase) to perform web scraping.

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Decision Logic](#decision-logic)
- [Input/Output Format](#inputoutput-format)
- [Processing Flow](#processing-flow)
- [Examples](#examples)
- [Troubleshooting](#troubleshooting)
- [Performance](#performance)
- [Requirements](#requirements)

## Overview

This system automates the verification of brand-affiliated websites by:

- **Redirect Detection** - Flags websites that redirect to different domains.
- **Brand Name Collision Detection** - Uses an LLM to identify when multiple distinct brands share the same name (e.g., "Delta" airlines vs. "Delta" faucets).
- **Brand Legitimacy Verification** - Uses an LLM to confirm websites belong to the claimed brand (official or authorized).
- **E-commerce Functionality Check** - Uses an LLM to validate the presence of a functional, multi-language shopping cart.
- **Automated Flagging** - Flags problematic websites with clear reasons.

## Features

✅ **Redirect Detection** - Automatically flags websites that redirect to unrelated domains.

✅ **AI-Powered Brand Collision** - Groups sites by industry to find brand name collisions.

✅ **Stealth Scraping** - Uses a fortified browser (SeleniumBase in UC mode) to bypass bot-detection, execute JavaScript, and solve CAPTCHAs locally.

✅ **AI-Powered Verification** - Trusts the local LLM to analyze brand and cart functionality, removing brittle, English-only DOM checks.

✅ **Local-First** - All processing, from the 8B LLM to the "stealth" browser, runs on your local machine. No API keys are required.

✅ **Excel/CSV Processing** - Reads all .xlsx or .csv files from an input folder and writes new results to an output folder.

✅ **Resilient Framework** - Built to handle scraping errors, timeouts, and JSON parsing errors, and then shut down cleanly.

## Project Structure

```
brand-verification/
├── .venv/
├── config/
│   ├── __init__.py
│   ├── prompts.py           # Contains all LLM prompt templates
│   └── settings.py          # Main configuration file (paths, thresholds)
├── data/
│   ├── input/
│   │   └── brands.xlsx      # Your input file(s) go here
│   └── output/
│       └── brands_results.xlsx # Processed output files
├── logs/
│   ├── app.log              # Main application log
│   └── html_debug/          # Raw HTML of scraped sites is saved here
├── models/
│   └── Meta-Llama-3.1-8B-Instruct-Q8_0.gguf # The local LLM
├── src/
│   ├── __init__.py
│   ├── collision/
│   │   ├── __init__.py
│   │   ├── analyze_websites.py
│   │   ├── cluster_by_brand.py
│   │   ├── flag_minority.py
│   │   └── identify_majority.py
│   ├── decision/
│   │   ├── __init__.py
│   │   ├── apply_decision_matrix.py # The CORE logic (LLM-Only)
│   │   └── generate_reason.py
│   ├── dom/
│   │   ├── __init__.py
│   │   └── parse_html_structure.py # Extracts title/meta for collision check
│   ├── excel/
│   │   ├── __init__.py
│   │   ├── group_by_brand.py
│   │   ├── read_excel.py
│   │   └── write_excel.py
│   ├── llm/
│   │   ├── __init__.py
│   │   ├── load_model.py
│   │   ├── parse_llm_output.py
│   │   ├── run_inference.py
│   │   ├── verify_brand.py
│   │   └── verify_cart.py
│   ├── orchestration/
│   │   ├── __init__.py
│   │   ├── process_brand_group.py
│   │   ├── process_single_website.py
│   │   └── run_pipeline.py
│   └── scraping/
│       ├── __init__.py
│       ├── driver_manager.py     # Manages the SeleniumBase driver
│       ├── scrape_page.py        # Main scraping function
│       └── extract_content.py    # Extracts text from HTML (using BeautifulSoup)
├── utils/
│   ├── __init__.py
│   ├── compare_domains.py
│   ├── download_model.py
│   ├── format_url.py
│   └── setup_logger.py
├── .gitignore
├── main.py                    # Main entry point
└── requirements.txt           # Python dependencies
```

## Installation

### Prerequisites

- Python 3.10+
- Google Chrome (or Chromium) Browser installed on your system.
- 16GB+ RAM (Tested on 16GB RAM MacBook M4)
- Apple Silicon GPU (M-series) recommended for performance

### Steps

1. **Clone the repository**

```bash
git clone [your-repo-url]
cd brand-verification
```

2. **Create a virtual environment**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

3. **Install dependencies**

This will install llama-cpp-python, seleniumbase, pandas, and other requirements.

```bash
pip install -r requirements.txt
```

4. **Download the LLM model**

The application will download the model automatically when you first run main.py. Or, you can run this manually:

```bash
python -m utils.download_model
# Model will be saved to: models/Meta-Llama-3.1-8B-Instruct-Q8_0.gguf
```

## Configuration

All settings are in `config/settings.py` and can be overridden by environment variables.

```python
# --- Model Configuration ---
MODEL_PATH = "models/Meta-Llama-3.1-8B-Instruct-Q8_0.gguf"
QUANTIZATION = "8bit"

# --- SeleniumBase Configuration ---
# Set to "False" to see the browser in action and to
# allow the CAPTCHA clicker to work (as per report)
HEADLESS = False

# Polite delay between scraping attempts
REQUEST_DELAY_SECONDS = 2
TIMEOUT_SECONDS = 30
MAX_RETRIES = 3

# --- Decision Thresholds ---
MINORITY_THRESHOLD = 0.3
CONFIDENCE_THRESHOLD = 0.8
```

## Usage

This script runs in batch mode. It will process all `.xlsx` and `.csv` files found in the `data/input/` directory.

1. Place your Excel file(s) (e.g., `Platform_Name-QS-2-Workingfile1.xlsx`) in the `data/input/` folder.

2. Run the script:

```bash
python main.py
```

3. The script will create a corresponding `_results.xlsx` file in the `data/output/` folder.

To specify different directories, use the optional arguments:

```bash
python main.py --input_dir path/to/my/input --output_dir path/to/my/output
```

## Decision Logic

This system relies 100% on the LLM to make decisions, bypassing the old, brittle, English-only DOM checks.

### Pass (Flag=0) ONLY if ALL true:

- Website is reachable (does not time out or error).
- Website does not redirect to an unrelated domain.
- LLM confirms the brand is legitimate (official, authorized, etc.).
- LLM confirms the site has a functional, multi-language shopping cart.

### Fail (Flag=1) if ANY:

- Website is unreachable (Reason: Unreachable website).
- Website redirects to an unrelated domain (Reason: Website redirects).
- LLM flags the brand as not legitimate (Reason: Not legitimate brand).
- LLM finds no functional cart (Reason: No cart functionality).
- An LLM or parsing error occurs (Reason: LLM or parsing error).

## Input/Output Format

### Input (data/input/brands.xlsx)

The script requires an Excel/CSV file where:

- **Column A (index 0)**: Contains the website URL (e.g., `1001pneus.be`)
- **Column E (index 4)**: Contains the brand name (e.g., `1001pneus`)

All other columns are preserved but not used, except for `store_status` (if it exists), which is used by the `apply_decision_matrix` logic.

### Output (data/output/brands_results.xlsx)

The script outputs a new file with the original data plus two new columns:

- **Flag**: `0` (Pass) or `1` (Fail).
- **Reason**: A human-readable explanation for the flag.

## Processing Flow

1. `main.py` starts `run_pipeline`.
2. `run_pipeline` loads the LLM (`load_llm_model`) and starts the SeleniumBase browser (`get_browser_driver`).
3. `run_pipeline` loads the Excel data (`load_data_from_excel`) and groups it by brand (`group_data_by_brand`).
4. `run_pipeline` loops through each brand and calls `process_brand_group`.
5. `process_brand_group` calls `analyze_websites_for_collision_data` (which uses `scrape_website`) to gather titles and descriptions for all sites in the group.
   - This data is sent to the LLM (`cluster_websites_by_industry`) to find the majority and minority groups.
   - Minority sites are flagged `Different brand entity` by `flag_minority_websites`.
6. `process_brand_group` then loops through the majority sites and calls `process_single_website` for each one.
7. `process_single_website`:
   - a. Calls `scrape_website` to get the full, "stealth"-scraped HTML.
   - b. Calls `extract_relevant_text` to clean the HTML.
   - c. Saves the HTML to `logs/html_debug/`.
   - d. Calls `llm_verify_brand_legitimacy` (LLM Check 1).
   - e. Calls `llm_verify_cart_functionality` (LLM Check 2).
   - f. Calls `apply_decision_matrix` to get the final (flag, reason).
8. The loop finishes, `run_pipeline` saves the final Excel file, and `close_browser_driver` shuts down the browser.

## Examples

### Example 1: Legitimate E-commerce Site

**1001pneus.fr** for brand **1001pneus**.

- Scrape: OK (passes CAPTCHA).
- Redirect: None.
- LLM Brand: `{"is_legitimate": true}`
- LLM Cart: `{"has_functional_cart": true}` (sees "Mon Panier")
- **Result**: `Flag=0`, `Reason='Pass: legitimate with cart'`

### Example 2: Brand Collision (Minority)

**4home.co.za** (a furniture store) in the **4home** group (which are home comfort stores).

- Scrape: OK.
- Collision Check: LLM identifies this as a "minority" group.
- **Result**: `Flag=1`, `Reason='Different brand entity'`

### Example 3: No Cart

**nikon.co.uk** for brand **Nikon**.

- Scrape: OK.
- Redirect: None.
- LLM Brand: `{"is_legitimate": true}`
- LLM Cart: `{"has_functional_cart": false}` (correctly sees it's a catalog, not a shop).
- **Result**: `Flag=1`, `Reason='No cart functionality'`

## Troubleshooting

### TypeError: unsupported operand type(s) for |:

You are not running Python 3.10 or newer.

### Chrome not found! Install it first!

You must install the Google Chrome browser application.

### invalid session id

The browser driver crashed on a previous step. Check the log for the first error that occurred (e.g., an lxml error).

### Script runs fast and flags everything invalid argument

The `normalize_url` function is missing from `scrape_page.py`.

### Script flags everything No cart functionality

- Check `logs/html_debug/` to see if you are scraping a "Verifying..." page. If so, you need to implement a "smart wait" in `scrape_page.py`.
- Check that `extract_content.py` is not removing the header/nav where the cart text lives.
- Check that `config/prompts.py` is correctly telling the LLM to look for multi-language carts.

## Performance

### Expected Processing Times

| Websites | Model Size | Hardware | Estimated Time |
|----------|------------|----------|----------------|
| 100 | 8B (8-bit GGUF) | MacBook M4 (16GB) | 60 - 90 minutes |

- Processing is not parallel and is limited by the single browser instance.
- This is ~1.5 minutes per site, dominated by the two (2) LLM calls.
- **Total run time for 1551 sites is estimated to be 30-40 hours.**

### Performance Factors

- **LLM Inference Speed**: The Q8_0 model is high-quality but slow. Q4_K_M would be much faster.
- **Website Response Time**: Time spent by SeleniumBase waiting for pages to load.
- **Polite Delay**: `REQUEST_DELAY_SECONDS` adds a fixed delay to every single page load.

## Requirements

### System Requirements

**Minimum (for 8B 8-bit GGUF):**

- **CPU**: 8 cores (Apple M-series recommended)
- **RAM**: 16GB (Tested on 16GB MacBook M4)
- **Storage**: 20GB
- **GPU**: Apple M-series GPU (for Metal)
- **Software**: Google Chrome (v115+) installed.

### Python Packages

```python
# For LLM loading and inference
transformers
torch
bitsandbytes

# For Excel operations
pandas
openpyxl

# For downloading model from Hugging Face
huggingface-hub

# For running GGUF models on Mac (Apple Silicon)
llama-cpp-python

# --- New SeleniumBase Dependency ---
# Replaces requests for robust, local browser automation
seleniumbase

# --- HTML Parsing Dependencies ---
# Used to clean and parse HTML for the LLM
beautifulsoup4
lxml
```