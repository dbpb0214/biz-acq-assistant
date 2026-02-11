"""
LLM prompt templates for business data extraction.
Works with both OpenAI and Ollama providers.
"""

import json
import re

EXTRACTION_SYSTEM_PROMPT = """You are a business data extraction assistant
specializing in extracting structured information from business listings,
broker descriptions, and sale announcements.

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
  "industry": "Industry category like 'Food & Beverage', 'E-commerce', 'Services', 'Laundromats', 'Dry Cleaners' (string or null)",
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
    Build the prompt for LLM API (OpenAI or Ollama).

    Args:
        text: Cleaned text from the business listing

    Returns:
        Dictionary with messages for chat completion
    """
    return {
        "messages": [
            {"role": "system", "content": EXTRACTION_SYSTEM_PROMPT},
            {"role": "user", "content": EXTRACTION_USER_PROMPT_TEMPLATE.format(text=text)}
        ]
    }


def parse_llm_json_response(response_text: str) -> dict:
    """
    Robustly parse JSON from LLM response, handling markdown and extra text.

    This handles common LLM output formats:
    - Pure JSON: {"name": "..."}
    - Markdown wrapped: ```json\n{...}\n```
    - With explanatory text before/after

    Args:
        response_text: Raw text response from LLM

    Returns:
        Parsed JSON as dictionary

    Raises:
        ValueError: If no valid JSON found in response
    """
    # Try parsing as-is first (fastest path for well-behaved responses)
    try:
        return json.loads(response_text.strip())
    except json.JSONDecodeError:
        pass

    # Strip markdown code blocks (```json ... ``` or ``` ... ```)
    # Match both ```json and plain ```
    markdown_pattern = r"```(?:json)?\s*\n?(.*?)\n?```"
    markdown_match = re.search(markdown_pattern, response_text, re.DOTALL)

    if markdown_match:
        json_text = markdown_match.group(1).strip()
        try:
            return json.loads(json_text)
        except json.JSONDecodeError:
            pass

    # Try to find JSON object by looking for outermost braces
    brace_pattern = r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}"
    brace_match = re.search(brace_pattern, response_text, re.DOTALL)

    if brace_match:
        json_text = brace_match.group(0)
        try:
            return json.loads(json_text)
        except json.JSONDecodeError:
            pass

    # If all else fails, raise an error with helpful context
    raise ValueError(
        f"Could not parse valid JSON from LLM response. "
        f"Response preview: {response_text[:200]}..."
    )


def build_api_params(text: str, provider: str = "ollama", model: str = None) -> dict:
    """
    Build provider-specific API parameters for extraction.

    Args:
        text: Cleaned text from the business listing
        provider: "openai" or "ollama" (default: "ollama")
        model: Model name (e.g., "gpt-4", "llama3.1:8b")

    Returns:
        Dictionary with API parameters for the specified provider
    """
    base_params = build_extraction_prompt(text)

    if provider.lower() == "openai":
        # OpenAI supports JSON mode which guarantees valid JSON output
        params = {
            **base_params,
            "response_format": {"type": "json_object"},
            "temperature": 0.1,  # Low temperature for consistent extraction
        }
        if model:
            params["model"] = model
        return params

    elif provider.lower() == "ollama":
        # Ollama doesn't support response_format, relies on prompt instructions
        params = {
            **base_params,
            "temperature": 0.1,
            "options": {
                "temperature": 0.1,
                "top_p": 0.9,
            }
        }
        if model:
            params["model"] = model
        return params

    else:
        raise ValueError(f"Unsupported provider: {provider}. Use 'openai' or 'ollama'.")
