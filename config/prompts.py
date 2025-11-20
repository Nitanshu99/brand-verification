"""
LLM Prompt Templates for Brand Verification System
Clear, concise prompts following the decision matrix.

Note: Uses $-style templates to avoid conflicts with curly brackets in content.
"""

from string import Template

# This system prompt content will be added to each prompt template below.
SYSTEM_PROMPT_CONTENT = """You are a brand verification analyst. You provide accurate, evidence-based assessments.
When uncertain, you are conservative and flag for review. You output only valid JSON."""


# ==============================================================================
# BRAND COLLISION DETECTION
# ==============================================================================

COLLISION_DETECTION_PROMPT = Template(f"""System: {SYSTEM_PROMPT_CONTENT}

User:
Analyze if these websites claiming brand "$brand_name" are the same business or different businesses.

WEBSITES:
$websites_data

Determine:
- Same brand? Or different brands with same name?
- Group by actual business/industry

OUTPUT JSON:
{{
  "same_brand": true/false,
  "groups": [
    {{"group_id": 1, "industry": "industry type", "websites": ["url1"], "confidence": 0.0-1.0}}
  ]
}}

Example: "Delta" with airline sites and faucet sites = different brands (same_brand: false)
Example: "Nike" with nike.com and nikestore.com = same brand (same_brand: true)
""")


# ==============================================================================
# BRAND LEGITIMACY VERIFICATION
# ==============================================================================

BRAND_VERIFICATION_PROMPT = Template(f"""System: {SYSTEM_PROMPT_CONTENT}

User:
Verify if this website legitimately belongs to brand "$brand_name".

WEBSITE: $url
DOMAIN: $domain
KNOWN OFFICIAL DOMAINS: $official_domains

CONTENT:
$content

LEGITIMATE means:
- Official brand website
- Authorized dealer/retailer
- Official partner

NOT LEGITIMATE means:
- Unauthorized seller
- Fake/counterfeit site
- No verifiable relationship
- Unclear affiliation

RULE: When uncertain → NOT legitimate (conservative)

OUTPUT JSON:
{{
  "is_legitimate": true/false,
  "relationship_type": "official/authorized/unauthorized/unclear",
  "confidence": 0.0-1.0,
  "reasoning": "why"
}}
""")


# ==============================================================================
# CART FUNCTIONALITY VERIFICATION (UPDATED FOR 4-LEVEL DETECTION)
# ==============================================================================

CART_VERIFICATION_PROMPT = Template(f"""System: {SYSTEM_PROMPT_CONTENT}

User:
Independently analyze the provided evidence to determine if the website has a
FUNCTIONAL shopping cart.

EVIDENCE (Analyze this first!):
$content

INSTRUCTIONS:
1. Look for "SYSTEM_DETECTED_CART_EVIDENCE" in the text above.
   - If the system found "L1", "L2", "L3", or "L4" signals (e.g., "Found element matching #cart"), this is STRONG evidence of a cart.
   - Trust these technical signals even if the page text is in a foreign language.

2. Look for keywords in the "PAGE_TEXT_CONTENT":
   - "Add to Cart", "Buy Now", "Checkout", "Basket", "Bag".
   - International terms: "Panier" (FR), "Warenkorb" (DE), "Ostoskori" (FI), "Kassa" (SE/FI).

FUNCTIONAL CART means:
- The site allows purchasing products directly.
- Technical evidence (L1-L4) confirms cart code exists.

NOT FUNCTIONAL means:
- Catalog only (no buy buttons).
- "Request Quote" only.
- Fake buttons.

CRITICAL: 
- If you see "SYSTEM_DETECTED_CART_EVIDENCE" → Say YES.
- If you see clear buy buttons in text → Say YES.
- Otherwise → Say NO.

OUTPUT JSON:
{{
  "has_functional_cart": true/false,
  "confidence": 0.0-1.0,
  "reasoning": "Explain what evidence (L1/L2/Text) you found."
}}
""")


# ==============================================================================
# HELPER FUNCTIONS
# ==============================================================================

def format_collision_prompt(brand_name, websites_data):
    """Format collision detection prompt."""
    websites_text = "\n".join([
        f"{i}. {site['url']}\n    Title: {site.get('title', 'N/A')}\n    Description: {site.get('description', 'N/A')}"
        for i, site in enumerate(websites_data, 1)
    ])
    
    return COLLISION_DETECTION_PROMPT.substitute(
        brand_name=brand_name,
        websites_data=websites_text
    )


def format_brand_verification_prompt(brand_name, url, domain, content, official_domains=None):
    """Format brand verification prompt."""
    official_domains = official_domains or []
    official_domains_str = ", ".join(official_domains) if official_domains else "None"
    
    return BRAND_VERIFICATION_PROMPT.substitute(
        brand_name=brand_name,
        url=url,
        domain=domain,
        content=content[:4000],
        official_domains=official_domains_str
    )


def format_cart_verification_prompt(url, content):
    """
    Format cart verification prompt.
    """
    return CART_VERIFICATION_PROMPT.substitute(
        url=url,
        content=content[:4000]
    )