"""
Service for extracting business data from URLs using LLM.
"""
import os
import json
import requests
from bs4 import BeautifulSoup
from openai import OpenAI
from typing import Dict, Optional, Tuple
from dotenv import load_dotenv

from backend.prompts.extraction_prompt import build_extraction_prompt

load_dotenv()

# LLM Configuration
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()  # 'openai' or 'ollama'
LLM_MODEL = os.getenv("LLM_MODEL")  # Optional: override default model

# Provider-specific defaults
if LLM_PROVIDER == "ollama":
    DEFAULT_MODEL = "llama3.1"  # or mistral, mixtral, etc.
    BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
    API_KEY = "ollama"  # Ollama doesn't need a real key
else:  # openai
    DEFAULT_MODEL = "gpt-4-turbo-preview"
    BASE_URL = None  # Use OpenAI's default
    API_KEY = os.getenv("OPENAI_API_KEY")

# Use override model if provided, otherwise use provider default
MODEL = LLM_MODEL or DEFAULT_MODEL

# Initialize client (works for both OpenAI and Ollama via OpenAI-compatible API)
client = OpenAI(
    base_url=BASE_URL,
    api_key=API_KEY
)


class ExtractionError(Exception):
    """Custom exception for extraction failures."""
    pass


def fetch_url_content(url: str, timeout: int = 10) -> Tuple[str, str]:
    """
    Fetch and parse HTML content from a URL.

    Args:
        url: The URL to fetch
        timeout: Request timeout in seconds

    Returns:
        Tuple of (raw_html, cleaned_text)

    Raises:
        ExtractionError: If URL cannot be fetched
    """
    try:
        # Add headers to avoid being blocked
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        }

        response = requests.get(url, headers=headers, timeout=timeout)
        response.raise_for_status()

        raw_html = response.text

        # Parse HTML with BeautifulSoup
        soup = BeautifulSoup(raw_html, 'lxml')

        # Remove script and style elements
        for script in soup(["script", "style", "nav", "footer", "header"]):
            script.decompose()

        # Get text and clean it up
        text = soup.get_text(separator=' ', strip=True)

        # Clean up whitespace
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        cleaned_text = ' '.join(chunk for chunk in chunks if chunk)

        return raw_html, cleaned_text

    except requests.exceptions.Timeout:
        raise ExtractionError(f"Timeout fetching URL: {url}")
    except requests.exceptions.RequestException as e:
        raise ExtractionError(f"Error fetching URL: {str(e)}")
    except Exception as e:
        raise ExtractionError(f"Unexpected error parsing HTML: {str(e)}")


def extract_with_llm(text: str, model: str = None) -> Dict:
    """
    Extract structured business data using LLM (OpenAI or Ollama).

    Args:
        text: Cleaned text from business listing
        model: LLM model to use (defaults to configured MODEL)

    Returns:
        Dictionary with extracted business data

    Raises:
        ExtractionError: If LLM extraction fails
    """
    try:
        # Use configured model if not specified
        if model is None:
            model = MODEL

        # Build the prompt
        prompt = build_extraction_prompt(text)

        # Prepare API call parameters
        api_params = {
            "model": model,
            "messages": prompt["messages"],
            "temperature": 0.1,  # Low temperature for consistent extraction
        }

        # Add JSON mode for OpenAI (Ollama may not support this consistently)
        if LLM_PROVIDER == "openai":
            api_params["response_format"] = {"type": "json_object"}

        # Call LLM API
        response = client.chat.completions.create(**api_params)

        # Parse the response
        content = response.choices[0].message.content
        extracted_data = json.loads(content)

        return extracted_data

    except json.JSONDecodeError as e:
        raise ExtractionError(f"Failed to parse LLM response as JSON: {str(e)}")
    except Exception as e:
        raise ExtractionError(f"LLM extraction failed: {str(e)}")


def extract_from_url(url: str) -> Tuple[Dict, str, str, str]:
    """
    Complete extraction pipeline: fetch URL -> extract with LLM.

    Args:
        url: Business listing URL

    Returns:
        Tuple of (extracted_data, raw_html, cleaned_text, status)
        status can be 'success', 'partial', or 'failed'

    Raises:
        ExtractionError: If extraction fails completely
    """
    try:
        # Step 1: Fetch and parse HTML
        raw_html, cleaned_text = fetch_url_content(url)

        # Limit text length to avoid token limits (roughly 4000 words ~ 16k tokens)
        if len(cleaned_text.split()) > 4000:
            cleaned_text = ' '.join(cleaned_text.split()[:4000])

        # Step 2: Extract with LLM
        extracted_data = extract_with_llm(cleaned_text)

        # Step 3: Validate we got at least some data
        non_null_fields = sum(1 for v in extracted_data.values() if v is not None)

        if non_null_fields == 0:
            status = 'failed'
        elif non_null_fields < 5:
            status = 'partial'
        else:
            status = 'success'

        return extracted_data, raw_html, cleaned_text, status

    except ExtractionError:
        raise
    except Exception as e:
        raise ExtractionError(f"Unexpected error in extraction pipeline: {str(e)}")


def validate_extraction(data: Dict) -> Tuple[bool, list]:
    """
    Validate extracted data for basic quality checks.

    Args:
        data: Extracted business data dictionary

    Returns:
        Tuple of (is_valid, list_of_warnings)
    """
    warnings = []

    # Must have at least a name
    if not data.get('name'):
        warnings.append("Missing business name - this is required")

    # Check for suspicious values
    if data.get('asking_price') and data.get('asking_price') < 0:
        warnings.append("Negative asking price detected")

    if data.get('annual_revenue') and data.get('annual_revenue') < 0:
        warnings.append("Negative revenue detected")

    # Consistency checks
    if data.get('annual_revenue') and data.get('monthly_revenue'):
        expected_monthly = data['annual_revenue'] / 12
        actual_monthly = data['monthly_revenue']
        if abs(expected_monthly - actual_monthly) / expected_monthly > 0.1:  # 10% tolerance
            warnings.append("Monthly and annual revenue don't match (10%+ difference)")

    is_valid = len(warnings) == 0 or (len(warnings) > 0 and data.get('name'))

    return is_valid, warnings


# Utility function for manual text extraction (no URL)
def extract_from_text(text: str) -> Dict:
    """
    Extract business data from raw text (for document/screenshot processing).

    Args:
        text: Raw text containing business information

    Returns:
        Dictionary with extracted business data
    """
    return extract_with_llm(text)
