"""
Rule-Based Content Analyzer
============================
Fallback analyzer using regex and pattern matching.
Provides ground truth for cross-validation with AI.
"""

import re
from typing import Dict, List, Set
from bs4 import BeautifulSoup
from urllib.parse import urlparse


class RuleBasedAnalyzer:
    """
    Rule-based content analyzer for fallback and cross-validation.

    Uses regex patterns and heuristics to extract information.
    More reliable than AI for factual data extraction.
    """

    # Common technology fingerprints
    TECH_PATTERNS = {
        # JavaScript frameworks
        'react': [r'react\.js', r'react-dom', r'_react', r'data-reactroot'],
        'vue': [r'vue\.js', r'vue\.min\.js', r'v-bind', r'v-for'],
        'angular': [r'angular\.js', r'ng-app', r'ng-controller'],
        'jquery': [r'jquery\.js', r'jquery\.min\.js', r'\$\('],

        # CSS frameworks
        'bootstrap': [r'bootstrap\.css', r'bootstrap\.min\.css', r'class=".*?col-md'],
        'tailwind': [r'tailwindcss', r'class=".*?flex.*?'],

        # Backend
        'wordpress': [r'/wp-content/', r'/wp-includes/', r'wp-json'],
        'drupal': [r'/sites/default/', r'Drupal\.'],
        'django': [r'csrfmiddlewaretoken'],

        # Analytics
        'google-analytics': [r'google-analytics\.com', r'gtag\('],
        'google-tag-manager': [r'googletagmanager\.com'],

        # CDNs
        'cloudflare': [r'cloudflare', r'cf-ray'],
        'aws': [r'amazonaws\.com', r's3\.amazonaws'],

        # Server
        'nginx': [r'nginx'],
        'apache': [r'apache'],
    }

    # Email regex
    EMAIL_PATTERN = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'

    # Phone regex (US format)
    PHONE_PATTERN = r'\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b|\b\(\d{3}\)\s?\d{3}[-.\s]?\d{4}\b'

    # Social media patterns
    SOCIAL_PATTERNS = {
        'twitter': r'twitter\.com/([a-zA-Z0-9_]{1,15})',
        'linkedin': r'linkedin\.com/(?:in|company)/([a-zA-Z0-9-]+)',
        'github': r'github\.com/([a-zA-Z0-9_-]+)',
        'facebook': r'facebook\.com/([a-zA-Z0-9.]+)',
    }

    def __init__(self):
        """Initialize rule-based analyzer."""
        pass

    def analyze_content(self, html_content: str, url: str) -> Dict:
        """
        Analyze content using rule-based extraction.

        Args:
            html_content: Raw HTML content
            url: Source URL

        Returns:
            Analysis result dictionary
        """
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
        except Exception:
            # Fallback to raw text
            soup = None

        # Extract information
        technologies = self._detect_technologies(html_content, soup)
        contacts = self._extract_contacts(html_content, soup)
        social_media = self._extract_social_media(html_content)
        metadata = self._extract_metadata(soup) if soup else {}

        # Generate summary
        summary = self._generate_summary(soup, url) if soup else f"Content from {url}"

        return {
            'summary': summary,
            'technologies': list(technologies),
            'contacts': list(contacts),
            'social_media': social_media,
            'metadata': metadata,
            'key_findings': self._generate_key_findings(technologies, contacts, social_media),
            'confidence': 0.8,  # Rule-based is generally reliable
            'analyzer_type': 'rule_based'
        }

    def _detect_technologies(self, html: str, soup) -> Set[str]:
        """Detect technologies using pattern matching."""
        technologies = set()

        html_lower = html.lower()

        for tech, patterns in self.TECH_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, html_lower, re.IGNORECASE):
                    technologies.add(tech)
                    break

        # Check meta tags
        if soup:
            generator = soup.find('meta', attrs={'name': 'generator'})
            if generator and generator.get('content'):
                technologies.add(generator['content'].split()[0].lower())

        return technologies

    def _extract_contacts(self, html: str, soup) -> Set[str]:
        """Extract email addresses."""
        contacts = set()

        # Find emails
        emails = re.findall(self.EMAIL_PATTERN, html)
        for email in emails:
            # Filter out common false positives
            if not self._is_excluded_email(email):
                contacts.add(email.lower())

        return contacts

    def _is_excluded_email(self, email: str) -> bool:
        """Check if email should be excluded (common placeholders)."""
        excluded = [
            'example.com',
            'domain.com',
            'email.com',
            'test.com',
            'noreply',
            'no-reply',
        ]

        email_lower = email.lower()
        return any(ex in email_lower for ex in excluded)

    def _extract_social_media(self, html: str) -> Dict[str, List[str]]:
        """Extract social media links."""
        social_media = {}

        for platform, pattern in self.SOCIAL_PATTERNS.items():
            matches = re.findall(pattern, html, re.IGNORECASE)
            if matches:
                # Deduplicate and clean
                social_media[platform] = list(set(matches))

        return social_media

    def _extract_metadata(self, soup) -> Dict:
        """Extract metadata from HTML."""
        metadata = {}

        # Title
        title = soup.find('title')
        if title:
            metadata['title'] = title.get_text()[:200]

        # Description
        desc = soup.find('meta', attrs={'name': 'description'})
        if desc and desc.get('content'):
            metadata['description'] = desc['content'][:500]

        # Keywords
        keywords = soup.find('meta', attrs={'name': 'keywords'})
        if keywords and keywords.get('content'):
            metadata['keywords'] = keywords['content'][:200]

        # Author
        author = soup.find('meta', attrs={'name': 'author'})
        if author and author.get('content'):
            metadata['author'] = author['content']

        return metadata

    def _generate_summary(self, soup, url: str) -> str:
        """Generate a simple summary."""
        title = ""
        title_tag = soup.find('title')
        if title_tag:
            title = title_tag.get_text()[:100]

        desc = ""
        desc_tag = soup.find('meta', attrs={'name': 'description'})
        if desc_tag and desc_tag.get('content'):
            desc = desc_tag['content'][:200]

        if title and desc:
            return f"{title}. {desc}"
        elif title:
            return title
        elif desc:
            return desc
        else:
            domain = urlparse(url).netloc
            return f"Content from {domain}"

    def _generate_key_findings(
        self,
        technologies: Set[str],
        contacts: Set[str],
        social_media: Dict
    ) -> List[str]:
        """Generate key findings summary."""
        findings = []

        if technologies:
            findings.append(f"Uses {len(technologies)} detected technologies")

        if contacts:
            findings.append(f"Found {len(contacts)} contact email(s)")

        for platform, accounts in social_media.items():
            if accounts:
                findings.append(f"Has {platform.capitalize()} presence")

        return findings
