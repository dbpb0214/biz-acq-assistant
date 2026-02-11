"""
Tests for the extraction service.
"""
import pytest
from unittest.mock import Mock, patch
from backend.services.extraction_service import (
    fetch_url_content,
    extract_with_llm,
    validate_extraction,
    ExtractionError
)


class TestURLFetching:
    """Tests for URL fetching functionality."""

    @patch('backend.services.extraction_service.requests.get')
    def test_fetch_url_success(self, mock_get):
        """Test successful URL fetching."""
        mock_response = Mock()
        mock_response.text = "<html><body><h1>Test Business</h1><p>Great business for sale</p></body></html>"
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        raw_html, cleaned_text = fetch_url_content("https://example.com")

        assert "Test Business" in cleaned_text
        assert "Great business for sale" in cleaned_text
        assert len(raw_html) > 0

    @patch('backend.services.extraction_service.requests.get')
    def test_fetch_url_timeout(self, mock_get):
        """Test URL fetch timeout handling."""
        mock_get.side_effect = Exception("Timeout")

        with pytest.raises(ExtractionError):
            fetch_url_content("https://example.com")

    @patch('backend.services.extraction_service.requests.get')
    def test_fetch_url_removes_scripts(self, mock_get):
        """Test that script tags are removed from HTML."""
        mock_response = Mock()
        mock_response.text = """
        <html>
            <script>alert('test');</script>
            <body>Business content here</body>
        </html>
        """
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        raw_html, cleaned_text = fetch_url_content("https://example.com")

        assert "alert" not in cleaned_text
        assert "Business content here" in cleaned_text


class TestDataValidation:
    """Tests for extraction validation."""

    def test_validate_extraction_valid(self):
        """Test validation with valid data."""
        data = {
            "name": "Test Business",
            "asking_price": 100000,
            "annual_revenue": 500000,
            "monthly_revenue": 41666.67
        }

        is_valid, warnings = validate_extraction(data)

        assert is_valid
        assert len(warnings) == 0

    def test_validate_extraction_missing_name(self):
        """Test validation fails without business name."""
        data = {
            "asking_price": 100000
        }

        is_valid, warnings = validate_extraction(data)

        assert not is_valid
        assert any("name" in w.lower() for w in warnings)

    def test_validate_extraction_negative_price(self):
        """Test validation catches negative asking price."""
        data = {
            "name": "Test Business",
            "asking_price": -100000
        }

        is_valid, warnings = validate_extraction(data)

        assert len(warnings) > 0
        assert any("negative" in w.lower() for w in warnings)

    def test_validate_extraction_inconsistent_revenue(self):
        """Test validation catches inconsistent revenue figures."""
        data = {
            "name": "Test Business",
            "annual_revenue": 500000,
            "monthly_revenue": 10000  # Should be ~41666
        }

        is_valid, warnings = validate_extraction(data)

        # Should have warning about mismatch
        assert any("revenue" in w.lower() for w in warnings)


@pytest.fixture
def sample_extracted_data():
    """Sample extracted business data for testing."""
    return {
        "name": "Sample Coffee Shop",
        "description": "Established coffee shop in downtown area",
        "industry": "Food & Beverage",
        "location": "Seattle, WA",
        "asking_price": 250000,
        "annual_revenue": 500000,
        "monthly_revenue": 41666.67,
        "ebitda": 125000,
        "net_profit": 100000,
        "profit_margin": 20.0,
        "employees_count": 5,
        "years_in_business": 8
    }


class TestLLMExtraction:
    """Tests for LLM extraction (mocked)."""

    @patch('backend.services.extraction_service.client.chat.completions.create')
    def test_extract_with_llm_success(self, mock_create, sample_extracted_data):
        """Test successful LLM extraction."""
        import json

        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = json.dumps(sample_extracted_data)
        mock_create.return_value = mock_response

        result = extract_with_llm("Some business listing text")

        assert result["name"] == "Sample Coffee Shop"
        assert result["asking_price"] == 250000

    @patch('backend.services.extraction_service.client.chat.completions.create')
    def test_extract_with_llm_invalid_json(self, mock_create):
        """Test LLM extraction with invalid JSON response."""
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "Not valid JSON"
        mock_create.return_value = mock_response

        with pytest.raises(ExtractionError):
            extract_with_llm("Some text")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
