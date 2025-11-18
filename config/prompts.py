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
# CART FUNCTIONALITY VERIFICATION (NEW VERSION - AUGMENTED INPUT)
# ==============================================================================

CART_VERIFICATION_PROMPT = Template(f"""System: {SYSTEM_PROMPT_CONTENT}

User:
Independently analyze the provided HTML snippets and text to determine if the website has a
FUNCTIONAL shopping cart. This is an international site; the cart 
may be in any language (e.g., "Mon Panier", "Warenkorb", "Add to Cart").

EVIDENCE (Analyze this first for keywords in context):
$content

FUNCTIONAL CART means:
- The user can purchase products directly from the site.
- Look for cart/basket keywords ("Panier", "Cart", "Warenkorb", "Checkout", etc.).
- Look for "Add to Cart" or equivalent buttons.

NOT FUNCTIONAL means:
- The site is a catalog only.
- The site only has "Request Quote" or "Find a Dealer" forms.
- Cart buttons are fake or lead nowhere.

CRITICAL: Be honest.
- If you see a functional cart (in any language) → say YES
- If you don't see one → say NO
- When uncertain → say NO (conservative)

OUTPUT JSON:
{{
  "has_functional_cart": true/false,
  "confidence": 0.0-1.0,
  "reasoning": "what you found (e.g., 'Found HTML snippet for minicart with 'Mon Panier' text')"
}}
""")


# ==============================================================================
# FINAL DECISION LOGIC (for reference, not sent to LLM)
# ==============================================================================

# This comment is now updated to reflect the new logic
DECISION_MATRIX_RULES = """
Decision Matrix (Simplified: LLM-Only):

Pass (Flag=0) ONLY if ALL true:
- No redirect
- Brand legitimate: YES
- LLM confirms cart: YES  

Fail (Flag=1) if ANY:
- Website redirects
- Brand not legitimate
- LLM says NO (No cart)

Reasons:
- "Website redirects"
- "No cart functionality"
- "Not legitimate brand"
- "Pass: legitimate with cart"
"""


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
    (This function no longer accepts dom_result)
    """
    return CART_VERIFICATION_PROMPT.substitute(
        url=url,
        content=content[:4000]
    )