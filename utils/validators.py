"""
Validators for URLs, emails, phone numbers, and other data
"""
import re
import validators as external_validators
from typing import Optional, Tuple
from urllib.parse import urlparse


class DataValidator:
    """Validates various types of data collected during scraping"""

    # Regex patterns
    EMAIL_PATTERN = re.compile(
        r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    )

    PHONE_PATTERN = re.compile(
        r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b'
    )

    # Common non-email patterns to exclude
    EMAIL_EXCLUDES = [
        'example.com',
        'test.com',
        'localhost',
        'domain.com',
        'email.com',
        'yourcompany.com',
        'company.com',
        'example.org',
    ]

    @staticmethod
    def is_valid_url(url: str, allow_fragments: bool = True) -> bool:
        """
        Validate if a string is a valid URL

        Args:
            url: URL to validate
            allow_fragments: Allow URL fragments (#section)

        Returns:
            True if valid URL, False otherwise
        """
        if not url or not isinstance(url, str):
            return False

        # Use external validators library
        result = external_validators.url(url)

        if not result:
            return False

        parsed = urlparse(url)

        # Must have scheme and netloc
        if not parsed.scheme or not parsed.netloc:
            return False

        # Check for valid scheme
        if parsed.scheme not in ('http', 'https', 'ftp'):
            return False

        return True

    @staticmethod
    def is_valid_email(email: str) -> bool:
        """
        Validate if a string is a valid email address

        Args:
            email: Email to validate

        Returns:
            True if valid email, False otherwise
        """
        if not email or not isinstance(email, str):
            return False

        # Check pattern match
        if not DataValidator.EMAIL_PATTERN.match(email):
            return False

        # Check for excluded domains
        email_lower = email.lower()
        for exclude in DataValidator.EMAIL_EXCLUDES:
            if exclude in email_lower:
                return False

        # Use external validator
        return external_validators.email(email) is True

    @staticmethod
    def is_valid_phone(phone: str) -> Tuple[bool, Optional[str]]:
        """
        Validate and normalize phone number

        Args:
            phone: Phone number to validate

        Returns:
            Tuple of (is_valid, normalized_number)
        """
        if not phone or not isinstance(phone, str):
            return False, None

        # Extract just numbers and + sign
        cleaned = re.sub(r'[^\d+]', '', phone)

        # Must have reasonable length
        if len(cleaned) < 10 or len(cleaned) > 15:
            return False, None

        # Check pattern
        if DataValidator.PHONE_PATTERN.match(phone):
            return True, cleaned

        return False, None

    @staticmethod
    def is_internal_url(url: str, base_domain: str) -> bool:
        """
        Check if URL is internal to the base domain

        Args:
            url: URL to check
            base_domain: Base domain to compare against

        Returns:
            True if internal, False otherwise
        """
        if not DataValidator.is_valid_url(url):
            return False

        parsed_url = urlparse(url)
        parsed_base = urlparse(base_domain) if '://' in base_domain else urlparse(f'http://{base_domain}')

        # Compare netloc (domain)
        return parsed_url.netloc == parsed_base.netloc or parsed_url.netloc.endswith(f'.{parsed_base.netloc}')

    @staticmethod
    def normalize_url(url: str) -> str:
        """
        Normalize URL for comparison and deduplication

        Args:
            url: URL to normalize

        Returns:
            Normalized URL
        """
        if not url:
            return ""

        parsed = urlparse(url.lower().strip())

        # Remove fragment
        normalized = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"

        # Remove trailing slash except for root
        if normalized.endswith('/') and parsed.path != '/':
            normalized = normalized[:-1]

        return normalized

    @staticmethod
    def extract_emails(text: str) -> list:
        """
        Extract all email addresses from text

        Args:
            text: Text to search

        Returns:
            List of valid email addresses
        """
        if not text:
            return []

        found = DataValidator.EMAIL_PATTERN.findall(text)
        return [email for email in found if DataValidator.is_valid_email(email)]

    @staticmethod
    def extract_phone_numbers(text: str) -> list:
        """
        Extract all phone numbers from text

        Args:
            text: Text to search

        Returns:
            List of valid phone numbers (normalized)
        """
        if not text:
            return []

        found = DataValidator.PHONE_PATTERN.findall(text)
        valid_phones = []

        for phone_match in found:
            if isinstance(phone_match, tuple):
                phone = ''.join(phone_match)
            else:
                phone = phone_match

            is_valid, normalized = DataValidator.is_valid_phone(phone)
            if is_valid and normalized:
                valid_phones.append(normalized)

        return list(set(valid_phones))  # Remove duplicates

    @staticmethod
    def sanitize_text(text: str) -> str:
        """
        Sanitize text to prevent XSS and other injection attacks

        Args:
            text: Text to sanitize

        Returns:
            Sanitized text
        """
        if not text:
            return ""

        # Remove potentially dangerous characters
        dangerous_chars = ['<', '>', '"', "'", '&', '\x00']
        sanitized = text

        for char in dangerous_chars:
            sanitized = sanitized.replace(char, '')

        return sanitized.strip()
