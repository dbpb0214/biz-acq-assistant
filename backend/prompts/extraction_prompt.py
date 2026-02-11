"""
LLM prompt templates for business data extraction.
"""

EXTRACTION_SYSTEM_PROMPT = """You are a business data extraction assistant specializing in extracting structured information from business listings, broker descriptions, and sale announcements.

Your task is to extract key business information and return it as valid JSON.

Rules:
1. Return ONLY valid JSON - no markdown, no explanations, no code blocks
2. Use null for missing or uncertain values - never guess
3. Extract only information explicitly stated in the text
4. For financial numbers, remove currency symbols and commas, return as numbers
5. For percentages, return as decimal numbers (e.g., 20% = 20.0, not 0.20)
6. Be conservative - if you're not confident about a value, use null"""

EXTRACTION_USER_PROMPT_TEMPLATE = """Extract business information from the following text:

{text}

Return a JSON object with these fields:

{{
  "name": "Business name (string or null)",
  "description": "Brief description of the business (string or null)",
  "industry": "Industry category like 'Food & Beverage', 'E-commerce', 'Services' (string or null)",
  "location": "City, State or Country (string or null)",
  "asking_price": 123456.78 (number or null),

  "annual_revenue": 500000.00 (number or null),
  "monthly_revenue": 41666.67 (number or null),
  "revenue_growth_rate": 15.0 (number or null, percentage as decimal),

  "ebitda": 125000.00 (number or null),
  "net_profit": 100000.00 (number or null),
  "profit_margin": 20.0 (number or null, percentage as decimal),

  "monthly_cash_flow": 8333.33 (number or null),
  "annual_cash_flow": 100000.00 (number or null),

  "employees_count": 5 (integer or null),
  "years_in_business": 8 (integer or null),
  "business_model": "B2C, B2B, SaaS, etc." (string or null),
  "customer_count": 1200 (integer or null),
  "owner_hours_per_week": 40 (number or null)
}}

Remember:
- Return ONLY the JSON object
- Use null for missing values
- Numbers should be numeric types, not strings
- Be conservative with extraction - accuracy over completeness"""


def build_extraction_prompt(text: str) -> dict:
    """
    Build the prompt for OpenAI API.

    Args:
        text: Cleaned text from the business listing

    Returns:
        Dictionary with messages for OpenAI chat completion
    """
    return {
        "messages": [
            {"role": "system", "content": EXTRACTION_SYSTEM_PROMPT},
            {"role": "user", "content": EXTRACTION_USER_PROMPT_TEMPLATE.format(text=text)}
        ]
    }
