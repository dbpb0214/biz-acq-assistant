"""
Service for extracting business data from URLs using LLM.
"""
import os
import json
import requests
import base64
from bs4 import BeautifulSoup
from openai import OpenAI
from typing import Dict, Optional, Tuple, Union
from dotenv import load_dotenv
from pathlib import Path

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
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0'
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
        data['name'] = 'Unknown'

    # Check for suspicious values (with type safety)
    try:
        if data.get('asking_price') is not None:
            asking_price = float(data['asking_price']) if not isinstance(data['asking_price'], (int, float)) else data['asking_price']
            if asking_price < 0:
                warnings.append("Negative asking price detected")
    except (ValueError, TypeError):
        warnings.append("Invalid asking price format")

    try:
        if data.get('annual_revenue') is not None:
            annual_revenue = float(data['annual_revenue']) if not isinstance(data['annual_revenue'], (int, float)) else data['annual_revenue']
            if annual_revenue < 0:
                warnings.append("Negative revenue detected")
    except (ValueError, TypeError):
        warnings.append("Invalid annual revenue format")

    # Consistency checks
    try:
        if data.get('annual_revenue') is not None and data.get('monthly_revenue') is not None:
            annual_revenue = float(data['annual_revenue']) if not isinstance(data['annual_revenue'], (int, float)) else data['annual_revenue']
            monthly_revenue = float(data['monthly_revenue']) if not isinstance(data['monthly_revenue'], (int, float)) else data['monthly_revenue']

            expected_monthly = annual_revenue / 12
            actual_monthly = monthly_revenue
            # Only check consistency if expected_monthly is non-zero
            if expected_monthly > 0 and abs(expected_monthly - actual_monthly) / expected_monthly > 0.1:  # 10% tolerance
                warnings.append("Monthly and annual revenue don't match (10%+ difference)")
    except (ValueError, TypeError, ZeroDivisionError):
        # Skip validation if values can't be compared
        pass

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


def extract_from_screenshot(image_path: Union[str, Path]) -> Tuple[Dict, str]:
    """
    Extract business data from a screenshot using OCR + LLM or vision model.

    Strategy:
    1. Try OCR (pytesseract) if available - most accurate for text
    2. Fall back to vision model if OCR not available
    3. Use text-based LLM to structure the extracted text

    Args:
        image_path: Path to the screenshot image file

    Returns:
        Tuple of (extracted_data, raw_text_from_image)

    Raises:
        ExtractionError: If vision extraction fails
    """
    try:
        image_path = Path(image_path)

        if not image_path.exists():
            raise ExtractionError(f"Image file not found: {image_path}")

        # Try OCR first (most accurate for text-heavy images)
        extracted_text = None
        try:
            import pytesseract
            from PIL import Image as PILImage

            img = PILImage.open(image_path)
            extracted_text = pytesseract.image_to_string(img)

            # If we got text via OCR, use text-based extraction
            if extracted_text and len(extracted_text.strip()) > 50:
                extracted_data = extract_with_llm(extracted_text)
                return extracted_data, extracted_text

        except ImportError:
            # pytesseract not available, will use vision model
            pass
        except Exception as e:
            # OCR failed, will use vision model
            print(f"OCR extraction failed, falling back to vision model: {e}")

        # Fall back to vision model approach
        # Read and encode image as base64
        with open(image_path, 'rb') as image_file:
            image_data = base64.b64encode(image_file.read()).decode('utf-8')

        # Use configured vision model
        vision_model = os.getenv("VISION_MODEL", "llava")

        # Build the extraction prompt with stronger emphasis on accuracy
        system_prompt = """You are an OCR and data extraction expert. Your task is to:
1. CAREFULLY READ all text visible in the screenshot
2. Extract business data EXACTLY as shown - DO NOT make up or guess numbers
3. Return structured JSON with the extracted information

CRITICAL RULES:
- Read text character by character to ensure accuracy
- For numbers: Extract EXACTLY what you see (e.g., if image shows "$250,000", extract 250000)
- If you CANNOT clearly read a value, use null - never guess or hallucinate
- For labels like "Asking Price: $X" or "Annual Revenue: $Y", extract the X and Y values precisely
- Return ONLY valid JSON - no markdown, no explanations, no code blocks

First, read all visible text from the image.
Then, extract these specific fields:

{
  "name": "Business name from image (string or null)",
  "description": "Description text if visible (string or null)",
  "industry": "Industry/category if shown (string or null)",
  "location": "Location in 'City, State' format (string or null)",
  "website_url": "Website URL if visible (string or null)",
  "asking_price": Extract from "Asking Price", "Price", "Listed at" etc. (number or null),
  "annual_revenue": Extract from "Annual Revenue", "Yearly Revenue", "Revenue" (number or null),
  "monthly_revenue": Extract from "Monthly Revenue" (number or null),
  "ebitda": Extract from "EBITDA" label (number or null),
  "net_profit": Extract from "Net Profit", "Profit" (number or null),
  "profit_margin": Extract from "Profit Margin", "Margin" - as decimal like 20.5 for 20.5% (number or null),
  "employees_count": Extract from "Employees", "Staff" (integer or null),
  "years_in_business": Extract from "Years in Business", "Established" (integer or null),
  "business_model": Extract if shown (string or null),
  "customer_count": Extract from "Customers" if visible (integer or null),
  "owner_hours_per_week": Extract from "Owner Hours" if visible (number or null)
}

REMEMBER: Accuracy is critical. Only extract what you can CLEARLY see. Use null for unclear values."""

        # Call vision API with improved prompting
        response = client.chat.completions.create(
            model=vision_model,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": """Look at this business listing screenshot carefully.

Step 1: Read all visible text in the image
Step 2: Identify labels and their corresponding values (e.g., "Asking Price: $250,000")
Step 3: Extract the data and return as JSON

Remember: Extract ONLY what you can clearly see. Do not make up numbers."""
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_data}"
                            }
                        }
                    ]
                }
            ],
            temperature=0.0  # Use 0.0 for maximum determinism
        )

        # Parse the response
        content = response.choices[0].message.content

        # Try to extract JSON from response (sometimes models wrap it in markdown)
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        extracted_data = json.loads(content)

        # Normalize location field if it's a dict (some models might return {"city": "...", "state": "..."})
        if isinstance(extracted_data.get('location'), dict):
            loc = extracted_data['location']
            city = loc.get('city', '')
            state = loc.get('state', '')
            # Combine into string format
            if city and state:
                extracted_data['location'] = f"{city}, {state}"
            elif city:
                extracted_data['location'] = city
            elif state:
                extracted_data['location'] = state
            else:
                extracted_data['location'] = None

        return extracted_data, content

    except json.JSONDecodeError as e:
        raise ExtractionError(f"Failed to parse vision model response as JSON: {str(e)}\nResponse: {content[:500]}")
    except Exception as e:
        raise ExtractionError(f"Vision extraction failed: {str(e)}")
