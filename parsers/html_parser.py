"""
HTML parser using Beautiful Soup for extracting data from web pages
"""
from bs4 import BeautifulSoup, Comment
from typing import List, Dict, Optional, Set
from urllib.parse import urljoin, urlparse
import re
import logging


logger = logging.getLogger(__name__)


class HTMLParser:
    """
    Wrapper around Beautiful Soup for parsing HTML content
    """

    def __init__(self, html_content: str, base_url: str, parser: str = 'lxml'):
        """
        Initialize HTML parser

        Args:
            html_content: HTML content to parse
            base_url: Base URL for resolving relative links
            parser: Parser to use (lxml, html.parser, html5lib)
        """
        self.html_content = html_content
        self.base_url = base_url
        self.soup = BeautifulSoup(html_content, parser)

    def get_title(self) -> str:
        """Get page title"""
        title_tag = self.soup.find('title')
        return title_tag.get_text(strip=True) if title_tag else ""

    def get_meta_description(self) -> str:
        """Get meta description"""
        meta = self.soup.find('meta', attrs={'name': 'description'})
        if meta and meta.get('content'):
            return meta['content']

        # Try og:description
        meta = self.soup.find('meta', attrs={'property': 'og:description'})
        if meta and meta.get('content'):
            return meta['content']

        return ""

    def get_meta_keywords(self) -> List[str]:
        """Get meta keywords"""
        meta = self.soup.find('meta', attrs={'name': 'keywords'})
        if meta and meta.get('content'):
            keywords = meta['content'].split(',')
            return [k.strip() for k in keywords if k.strip()]
        return []

    def get_all_links(self, internal_only: bool = False) -> List[Dict[str, str]]:
        """
        Get all links from the page

        Args:
            internal_only: Only return internal links

        Returns:
            List of dictionaries with url, text, and title
        """
        links = []
        seen_urls = set()

        for link in self.soup.find_all('a', href=True):
            url = urljoin(self.base_url, link['href'])

            # Skip fragments and javascript links
            if url.startswith('#') or url.startswith('javascript:'):
                continue

            # Check if internal
            if internal_only:
                from utils.validators import DataValidator
                if not DataValidator.is_internal_url(url, self.base_url):
                    continue

            # Deduplicate
            if url in seen_urls:
                continue

            seen_urls.add(url)

            links.append({
                'url': url,
                'text': link.get_text(strip=True),
                'title': link.get('title', ''),
            })

        return links

    def get_text_content(self, remove_scripts: bool = True) -> str:
        """
        Get all text content from page

        Args:
            remove_scripts: Remove script and style tags

        Returns:
            Extracted text
        """
        if remove_scripts:
            # Remove script and style elements
            for element in self.soup(['script', 'style', 'noscript']):
                element.decompose()

        # Get text
        text = self.soup.get_text(separator=' ', strip=True)

        # Clean up whitespace
        text = re.sub(r'\s+', ' ', text)

        return text

    def extract_emails(self) -> List[str]:
        """Extract email addresses from page"""
        from utils.validators import DataValidator

        text = self.get_text_content()
        emails = DataValidator.extract_emails(text)

        # Also check mailto links
        for link in self.soup.find_all('a', href=re.compile(r'^mailto:')):
            email = link['href'].replace('mailto:', '').split('?')[0]
            if DataValidator.is_valid_email(email):
                emails.append(email)

        return list(set(emails))

    def extract_phone_numbers(self) -> List[str]:
        """Extract phone numbers from page"""
        from utils.validators import DataValidator

        text = self.get_text_content()
        return DataValidator.extract_phone_numbers(text)

    def get_headings(self) -> Dict[str, List[str]]:
        """
        Get all headings organized by level

        Returns:
            Dictionary with h1, h2, h3, etc. as keys
        """
        headings = {}

        for level in range(1, 7):
            tag = f'h{level}'
            headings[tag] = [h.get_text(strip=True) for h in self.soup.find_all(tag)]

        return headings

    def find_team_section(self) -> Optional[str]:
        """
        Try to find team/leadership section

        Returns:
            HTML content of team section if found
        """
        team_keywords = ['team', 'leadership', 'about us', 'people', 'staff', 'executives', 'management']

        # Check for sections with team-related IDs or classes
        for keyword in team_keywords:
            section = self.soup.find(['section', 'div'], {'id': re.compile(keyword, re.I)})
            if section:
                return str(section)

            section = self.soup.find(['section', 'div'], {'class': re.compile(keyword, re.I)})
            if section:
                return str(section)

        # Check for headings with team keywords
        for heading in self.soup.find_all(['h1', 'h2', 'h3']):
            heading_text = heading.get_text(strip=True).lower()
            if any(keyword in heading_text for keyword in team_keywords):
                # Get the next sibling section or div
                parent = heading.find_parent(['section', 'div', 'article'])
                if parent:
                    return str(parent)

        return None

    def find_contact_info(self) -> Dict[str, any]:
        """
        Extract contact information from page

        Returns:
            Dictionary with emails, phones, addresses
        """
        contact_info = {
            'emails': self.extract_emails(),
            'phones': self.extract_phone_numbers(),
            'addresses': []
        }

        # Try to find address in common patterns
        address_patterns = [
            r'\d+\s+[\w\s]+(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Drive|Dr|Lane|Ln|Way|Court|Ct)',
        ]

        text = self.get_text_content()
        for pattern in address_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            contact_info['addresses'].extend(matches)

        # Deduplicate addresses
        contact_info['addresses'] = list(set(contact_info['addresses']))

        return contact_info

    def get_social_links(self) -> Dict[str, str]:
        """
        Extract social media links

        Returns:
            Dictionary mapping platform to URL
        """
        social_platforms = {
            'linkedin': [r'linkedin\.com/company/', r'linkedin\.com/in/'],
            'twitter': [r'twitter\.com/', r'x\.com/'],
            'facebook': [r'facebook\.com/'],
            'github': [r'github\.com/'],
            'instagram': [r'instagram\.com/'],
            'youtube': [r'youtube\.com/'],
        }

        social_links = {}

        for link in self.soup.find_all('a', href=True):
            url = link['href']

            for platform, patterns in social_platforms.items():
                for pattern in patterns:
                    if re.search(pattern, url, re.I):
                        # Store only company/org links, not personal (heuristic)
                        if platform not in social_links:
                            social_links[platform] = url

        return social_links

    def get_technology_hints(self) -> List[str]:
        """
        Extract technology hints from HTML

        Returns:
            List of technology indicators
        """
        hints = set()

        # Check meta tags
        for meta in self.soup.find_all('meta'):
            generator = meta.get('generator', '')
            if generator:
                hints.add(generator)

        # Check comments
        comments = self.soup.find_all(string=lambda text: isinstance(text, Comment))
        for comment in comments:
            comment_text = str(comment).strip()
            if comment_text:
                hints.add(comment_text[:100])  # Limit length

        # Check script sources
        for script in self.soup.find_all('script', src=True):
            src = script['src']
            hints.add(src)

        # Check link tags (stylesheets, etc.)
        for link in self.soup.find_all('link', href=True):
            href = link['href']
            hints.add(href)

        return list(hints)

    def extract_structured_data(self) -> List[Dict]:
        """
        Extract JSON-LD structured data

        Returns:
            List of structured data objects
        """
        import json

        structured_data = []

        for script in self.soup.find_all('script', type='application/ld+json'):
            try:
                data = json.loads(script.string)
                structured_data.append(data)
            except json.JSONDecodeError:
                logger.debug("Could not parse structured data")

        return structured_data
