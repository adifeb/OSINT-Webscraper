"""
Unit tests for validators module
"""
import pytest
from utils.validators import DataValidator


class TestDataValidator:
    """Test DataValidator class"""

    def test_valid_url(self):
        """Test URL validation"""
        assert DataValidator.is_valid_url("https://example.com")
        assert DataValidator.is_valid_url("http://example.com")
        assert DataValidator.is_valid_url("https://example.com/path")

    def test_invalid_url(self):
        """Test invalid URLs"""
        assert not DataValidator.is_valid_url("not a url")
        assert not DataValidator.is_valid_url("")
        assert not DataValidator.is_valid_url("javascript:alert(1)")

    def test_valid_email(self):
        """Test email validation"""
        assert DataValidator.is_valid_email("test@example.com")
        assert DataValidator.is_valid_email("user.name@example.co.uk")

    def test_invalid_email(self):
        """Test invalid emails"""
        assert not DataValidator.is_valid_email("not an email")
        assert not DataValidator.is_valid_email("test@example.com@")
        assert not DataValidator.is_valid_email("test@example")

    def test_exclude_example_emails(self):
        """Test that example emails are excluded"""
        assert not DataValidator.is_valid_email("test@example.com")
        assert not DataValidator.is_valid_email("user@test.com")

    def test_extract_emails(self):
        """Test email extraction from text"""
        text = "Contact us at info@example.org or support@company.com"
        emails = DataValidator.extract_emails(text)

        assert len(emails) == 2
        assert "info@example.org" in emails
        assert "support@company.com" in emails

    def test_extract_phone_numbers(self):
        """Test phone number extraction"""
        text = "Call us at (555) 123-4567 or +1-555-987-6543"
        phones = DataValidator.extract_phone_numbers(text)

        assert len(phones) >= 2

    def test_is_internal_url(self):
        """Test internal URL detection"""
        assert DataValidator.is_internal_url(
            "https://example.com/page",
            "https://example.com"
        )
        assert not DataValidator.is_internal_url(
            "https://other.com/page",
            "https://example.com"
        )

    def test_normalize_url(self):
        """Test URL normalization"""
        url1 = DataValidator.normalize_url("https://Example.com/Path/")
        url2 = DataValidator.normalize_url("https://example.com/path")

        assert url1 == url2

    def test_sanitize_text(self):
        """Test text sanitization"""
        dangerous = "<script>alert('xss')</script>"
        sanitized = DataValidator.sanitize_text(dangerous)

        assert "<" not in sanitized
        assert ">" not in sanitized


class TestPhoneValidation:
    """Test phone number validation"""

    def test_valid_phone(self):
        """Test valid phone numbers"""
        is_valid, normalized = DataValidator.is_valid_phone("(555) 123-4567")
        assert is_valid
        assert normalized

    def test_invalid_phone(self):
        """Test invalid phone numbers"""
        is_valid, normalized = DataValidator.is_valid_phone("123")
        assert not is_valid
        assert normalized is None


if __name__ == '__main__':
    pytest.main([__file__])
