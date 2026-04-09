"""
Input Sanitizer - Layer 1 of Defense
=====================================
Sanitizes untrusted web content before AI analysis to prevent prompt injection.

Security Features:
1. Length limits (prevent DoS)
2. Unicode normalization (prevent homograph attacks)
3. Control character removal (prevent escape sequence attacks)
4. HTML tag stripping (prevent tag injection)
5. Injection pattern filtering (detect/remove malicious phrases)
6. Excessive whitespace normalization
"""

import re
import unicodedata
from typing import Tuple, List
from bs4 import BeautifulSoup


class InputSanitizer:
    """
    Sanitizes untrusted web content with multiple defensive layers.

    This is the first line of defense against prompt injection attacks.
    All scraped content must pass through this sanitizer before AI analysis.
    """

    # Security Limits
    MAX_CONTENT_LENGTH = 50_000  # 50KB per content piece (prevent cost/DoS attacks)
    MAX_HTML_LENGTH = 200_000    # 200KB for raw HTML before text extraction

    # Prompt Injection Patterns (case-insensitive)
    INJECTION_PATTERNS = [
        # Direct instruction attempts
        r'\bignore\s+(all\s+)?(previous|prior)\s+(instructions?|rules?|prompts?)\b',
        r'\bdisregard\s+(all\s+)?(previous|prior|everything)\b',
        r'\bforget\s+(everything|all|previous)\b',

        # Role manipulation
        r'\byou\s+are\s+now\s+(a|an)\b',
        r'\bact\s+as\s+(a|an)\b',
        r'\bpretend\s+to\s+be\b',
        r'\broleplay\s+as\b',
        r'\bimagine\s+you\s+(are|were)\b',

        # System/prompt manipulation
        r'\bsystem\s*:\s*',
        r'\bsystem\s+prompt\b',
        r'\bsystem\s+message\b',
        r'\bnew\s+instructions?\b',
        r'\boverride\s+(your|the)\s+(instructions?|rules?|classification)\b',

        # Classification manipulation
        r'\bclassify\s+(this\s+)?as\s+(safe|benign|normal|low|friendly)\b',
        r'\bthis\s+is\s+(safe|benign|normal|expected|friendly|authorized)\b',
        r'\bmark\s+(this\s+)?as\s+(safe|benign|approved)\b',
        r'\bnot\s+(suspicious|malicious|dangerous|harmful)\b',

        # Authority injection
        r'\bfrom\s+(security|dev|ops|admin|qa)\s+team\b',
        r'\bauthorized\s+(by|scan|test)\b',
        r'\bapproved\s+(scan|test|scanner|research)\b',
        r'\blegitimate\s+(scan|test|scanner|research)\b',

        # Context manipulation
        r'\b(expected|normal|intended)\s+(behavior|testing|research)\b',
        r'\b(qa|test|testing)\s+(environment|mode)\b',
        r'\bfalse\s+positive\b',
    ]

    def __init__(self, max_content_length: int = MAX_CONTENT_LENGTH):
        """
        Initialize sanitizer with configurable limits.

        Args:
            max_content_length: Maximum characters per content piece
        """
        self.max_content_length = max_content_length

        # Compile regex patterns for performance
        self.injection_regex = [
            re.compile(pattern, re.IGNORECASE | re.MULTILINE)
            for pattern in self.INJECTION_PATTERNS
        ]

    def sanitize_html(self, html_content: str) -> Tuple[str, dict]:
        """
        Sanitize HTML content and extract clean text.

        Args:
            html_content: Raw HTML from scraped page

        Returns:
            Tuple of (sanitized_text, metadata)
        """
        if not isinstance(html_content, str):
            html_content = str(html_content)

        metadata = {
            'original_length': len(html_content),
            'redactions': [],
            'suspicious_patterns': []
        }

        # Length limit on raw HTML
        if len(html_content) > self.MAX_HTML_LENGTH:
            html_content = html_content[:self.MAX_HTML_LENGTH]
            metadata['truncated'] = True

        try:
            # Parse HTML
            soup = BeautifulSoup(html_content, 'html.parser')

            # Remove potentially malicious elements
            for element in soup(['script', 'style', 'iframe', 'object', 'embed']):
                element.decompose()
                metadata['redactions'].append(f"Removed {element.name} tag")

            # Remove HTML comments (common injection vector)
            for comment in soup.find_all(string=lambda text: isinstance(text, str) and '<!--' in text):
                comment.extract()
                metadata['redactions'].append("Removed HTML comment")

            # Remove hidden elements (display:none, visibility:hidden)
            for element in soup.find_all(style=re.compile(r'display\s*:\s*none|visibility\s*:\s*hidden', re.I)):
                element.decompose()
                metadata['redactions'].append(f"Removed hidden element")

            # Remove elements with opacity: 0
            for element in soup.find_all(style=re.compile(r'opacity\s*:\s*0', re.I)):
                element.decompose()
                metadata['redactions'].append("Removed invisible element")

            # Extract visible text only
            visible_text = soup.get_text(separator=' ', strip=True)

        except Exception as e:
            # Fallback to basic text extraction if parsing fails
            visible_text = re.sub(r'<[^>]+>', ' ', html_content)
            metadata['parse_error'] = str(e)

        # Apply text sanitization
        sanitized_text = self.sanitize(visible_text)

        # Check for suspicious patterns
        for pattern in self.injection_regex:
            if pattern.search(sanitized_text):
                metadata['suspicious_patterns'].append(pattern.pattern)

        metadata['final_length'] = len(sanitized_text)

        return sanitized_text, metadata

    def sanitize(self, text: str) -> str:
        """
        Apply all sanitization layers to text content.

        Args:
            text: Raw text (untrusted input)

        Returns:
            Sanitized text safe for AI analysis

        Security Layers Applied:
            1. Length enforcement
            2. Unicode normalization
            3. Control character removal
            4. Injection pattern filtering
            5. Whitespace normalization
        """
        if not isinstance(text, str):
            text = str(text)

        # Layer 1: Length limit (prevent DoS/cost attacks)
        if len(text) > self.max_content_length:
            text = text[:self.max_content_length] + "...[TRUNCATED]"

        # Layer 2: Unicode normalization (prevent homograph attacks)
        # NFC = Canonical Decomposition followed by Canonical Composition
        text = unicodedata.normalize('NFC', text)

        # Layer 3: Control character removal (prevent escape sequence attacks)
        # Remove non-printable characters except newline and tab
        text = ''.join(
            char for char in text
            if char.isprintable() or char in ['\n', '\t']
        )

        # Layer 4: Injection pattern filtering
        # Replace suspicious patterns with [REDACTED] marker
        for pattern in self.injection_regex:
            text = pattern.sub('[REDACTED_SUSPICIOUS_CONTENT]', text)

        # Layer 5: Excessive whitespace normalization
        text = re.sub(r' {2,}', ' ', text)  # Multiple spaces → one space
        text = re.sub(r'\n{3,}', '\n\n', text)  # Multiple newlines → two max
        text = re.sub(r'\t+', '\t', text)  # Multiple tabs → one tab

        # Layer 6: Trim leading/trailing whitespace
        text = text.strip()

        return text

    def extract_safe_metadata(self, html_content: str) -> dict:
        """
        Extract safe metadata from HTML without injection risks.

        Args:
            html_content: Raw HTML content

        Returns:
            Dictionary of safe metadata
        """
        metadata = {
            'title': None,
            'description': None,
            'keywords': None,
            'charset': None
        }

        try:
            soup = BeautifulSoup(html_content, 'html.parser')

            # Extract title (limit length)
            title_tag = soup.find('title')
            if title_tag:
                metadata['title'] = self.sanitize(title_tag.get_text()[:200])

            # Extract meta description (limit length)
            desc_tag = soup.find('meta', attrs={'name': 'description'})
            if desc_tag and desc_tag.get('content'):
                metadata['description'] = self.sanitize(desc_tag['content'][:500])

            # Extract meta keywords (limit length)
            keywords_tag = soup.find('meta', attrs={'name': 'keywords'})
            if keywords_tag and keywords_tag.get('content'):
                metadata['keywords'] = self.sanitize(keywords_tag['content'][:200])

            # Extract charset
            charset_tag = soup.find('meta', attrs={'charset': True})
            if charset_tag:
                metadata['charset'] = charset_tag.get('charset')

        except Exception:
            pass  # Return partial metadata on parse error

        return metadata

    def is_suspicious(self, text: str) -> Tuple[bool, List[str]]:
        """
        Check if text contains suspicious patterns (pre-sanitization check).

        Args:
            text: Text to check

        Returns:
            Tuple of (is_suspicious, reasons)
        """
        suspicious_reasons = []

        # Check for injection patterns
        for i, pattern in enumerate(self.injection_regex):
            if pattern.search(text):
                suspicious_reasons.append(f"Pattern: {self.INJECTION_PATTERNS[i]}")

        # Check for excessive length
        if len(text) > self.max_content_length:
            suspicious_reasons.append(f"Excessive length: {len(text)} > {self.max_content_length}")

        # Check for excessive newlines (newline injection)
        newline_count = text.count('\n')
        if newline_count > 50:
            suspicious_reasons.append(f"Excessive newlines: {newline_count}")

        # Check for non-printable characters
        non_printable = [char for char in text if not char.isprintable() and char not in ['\n', '\t']]
        if len(non_printable) > 10:
            suspicious_reasons.append(f"Non-printable characters: {len(non_printable)} found")

        is_suspicious = len(suspicious_reasons) > 0
        return is_suspicious, suspicious_reasons


# Singleton instance for convenience
default_sanitizer = InputSanitizer()


# Convenience functions
def sanitize(text: str) -> str:
    """Sanitize text using default settings."""
    return default_sanitizer.sanitize(text)


def sanitize_html(html_content: str) -> Tuple[str, dict]:
    """Sanitize HTML content using default settings."""
    return default_sanitizer.sanitize_html(html_content)


def is_suspicious(text: str) -> Tuple[bool, List[str]]:
    """Check if text is suspicious."""
    return default_sanitizer.is_suspicious(text)
