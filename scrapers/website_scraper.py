"""
Website scraper for collecting information from company websites
"""
import logging
from typing import Set, List, Dict
from urllib.parse import urljoin, urlparse, urldefrag
from collections import deque

from scrapers.base_scraper import BaseScraper
from parsers.html_parser import HTMLParser
from parsers.tech_detector import TechnologyDetector
from models.company_profile import CompanyProfile
from utils.validators import DataValidator


logger = logging.getLogger(__name__)


class WebsiteScraper(BaseScraper):
    """
    Scrapes company websites for public information
    """

    def __init__(self, config):
        super().__init__(config)
        self.tech_detector = TechnologyDetector()
        self.visited_urls: Set[str] = set()
        self.urls_to_visit: deque = deque()

    def scrape(self, profile: CompanyProfile) -> CompanyProfile:
        """
        Scrape company website

        Args:
            profile: Company profile to populate

        Returns:
            Updated profile
        """
        target_url = self.config.target

        # Validate URL
        if not DataValidator.is_valid_url(target_url):
            # Try adding https://
            target_url = f"https://{target_url}"
            if not DataValidator.is_valid_url(target_url):
                error = f"Invalid target URL: {self.config.target}"
                logger.error(error)
                profile.add_error(error)
                return profile

        logger.info(f"Starting website scrape of {target_url}")
        self.log_activity("website_scrape_started", {"url": target_url})

        # Check if safe to scrape
        is_safe, reason = self.is_safe_to_scrape(target_url)
        if not is_safe:
            error = f"Cannot scrape {target_url}: {reason}"
            logger.error(error)
            profile.add_error(error)
            return profile

        # Initialize crawl queue
        self.urls_to_visit.append(target_url)

        # Crawl pages
        pages_crawled = 0
        while self.urls_to_visit and pages_crawled < self.config.max_urls:
            url = self.urls_to_visit.popleft()

            # Skip if already visited
            normalized_url = DataValidator.normalize_url(url)
            if normalized_url in self.visited_urls:
                continue

            # Scrape page
            self._scrape_page(url, profile, pages_crawled == 0)  # First page is homepage
            self.visited_urls.add(normalized_url)
            pages_crawled += 1

        # Update metadata
        profile.metadata.total_urls_crawled = pages_crawled
        profile.metadata.sources_used.append('website')

        logger.info(f"Website scrape completed. Crawled {pages_crawled} pages")
        self.log_activity("website_scrape_completed", {"pages": pages_crawled})

        return profile

    def _scrape_page(self, url: str, profile: CompanyProfile, is_homepage: bool = False):
        """
        Scrape a single page

        Args:
            url: URL to scrape
            profile: Profile to update
            is_homepage: Whether this is the homepage
        """
        try:
            logger.info(f"Scraping page: {url}")

            # Fetch page
            response = self.fetch_url(url)
            if not response:
                profile.add_warning(f"Could not fetch {url}")
                return

            # Parse HTML
            parser = HTMLParser(response.text, url)

            # Extract basic info from homepage
            if is_homepage:
                self._extract_basic_info(parser, profile, url)

            # Extract contact information
            self._extract_contacts(parser, profile, url)

            # Detect technologies
            self._detect_technologies(response, parser, profile)

            # Extract social media links
            self._extract_social_links(parser, profile)

            # Find and queue more URLs to crawl
            if len(self.visited_urls) < self.config.max_urls:
                self._queue_relevant_urls(parser, url)

        except Exception as e:
            error = f"Error scraping {url}: {e}"
            logger.error(error)
            profile.add_error(error)

    def _extract_basic_info(self, parser: HTMLParser, profile: CompanyProfile, url: str):
        """Extract basic company information"""
        try:
            # Title and description
            title = parser.get_title()
            description = parser.get_meta_description()

            if title:
                # Try to extract company name from title
                company_name = title.split('|')[0].split('-')[0].strip()
                profile.set_basic_info(name=company_name)

            if description:
                profile.set_basic_info(description=description)

            # Website
            profile.set_basic_info(website=url)

            # Try to find "About" information
            text_content = parser.get_text_content()

            # Look for founding year
            import re
            year_pattern = r'(?:founded|established|since)\s+(?:in\s+)?(\d{4})'
            year_match = re.search(year_pattern, text_content, re.IGNORECASE)
            if year_match:
                profile.set_basic_info(founded=year_match.group(1))

            # Look for company size
            size_pattern = r'(\d+[-–]\d+)\s+employees'
            size_match = re.search(size_pattern, text_content, re.IGNORECASE)
            if size_match:
                profile.set_basic_info(size=f"{size_match.group(1)} employees")

            logger.info(f"Extracted basic info from {url}")

        except Exception as e:
            logger.error(f"Error extracting basic info: {e}")

    def _extract_contacts(self, parser: HTMLParser, profile: CompanyProfile, url: str):
        """Extract contact information"""
        try:
            contact_info = parser.find_contact_info()

            # Add emails
            for email in contact_info['emails']:
                profile.add_contact('email', email, url, confidence=0.9)

            # Add phone numbers
            for phone in contact_info['phones']:
                profile.add_contact('phone', phone, url, confidence=0.85)

            # Add addresses
            for address in contact_info['addresses']:
                profile.add_contact('address', address, url, confidence=0.7)

            if contact_info['emails'] or contact_info['phones']:
                logger.info(f"Extracted contacts from {url}")

        except Exception as e:
            logger.error(f"Error extracting contacts: {e}")

    def _detect_technologies(self, response, parser: HTMLParser, profile: CompanyProfile):
        """Detect technologies used"""
        try:
            # Get response headers and cookies
            headers = dict(response.headers)
            cookies = {cookie.name: cookie.value for cookie in response.cookies}

            # Detect technologies
            technologies = self.tech_detector.detect_all(
                html_content=response.text,
                headers=headers,
                cookies=cookies,
                html_parser=parser
            )

            # Add to profile
            for tech in technologies:
                profile.add_technology(
                    name=tech['name'],
                    confidence=tech['confidence'],
                    source=tech['source'],
                    categories=tech.get('categories', [])
                )

            if technologies:
                logger.info(f"Detected {len(technologies)} technologies")

        except Exception as e:
            logger.error(f"Error detecting technologies: {e}")

    def _extract_social_links(self, parser: HTMLParser, profile: CompanyProfile):
        """Extract social media links"""
        try:
            social_links = parser.get_social_links()

            if social_links:
                profile.set_social_presence(**social_links)
                logger.info(f"Found {len(social_links)} social media links")

        except Exception as e:
            logger.error(f"Error extracting social links: {e}")

    def _queue_relevant_urls(self, parser: HTMLParser, base_url: str):
        """
        Find and queue relevant URLs to crawl

        Args:
            parser: HTML parser instance
            base_url: Base URL for resolving relative links
        """
        try:
            # Get all internal links
            links = parser.get_all_links(internal_only=True)

            # Filter for relevant pages
            relevant_keywords = [
                'about', 'team', 'contact', 'leadership', 'people',
                'careers', 'jobs', 'technology', 'services', 'products'
            ]

            for link in links:
                url = link['url']
                text = link['text'].lower()

                # Remove fragment
                url, _ = urldefrag(url)

                # Skip if already visited or queued
                normalized = DataValidator.normalize_url(url)
                if normalized in self.visited_urls:
                    continue

                # Check if URL is relevant
                is_relevant = any(keyword in url.lower() or keyword in text for keyword in relevant_keywords)

                if is_relevant and url not in self.urls_to_visit:
                    # Check depth
                    current_depth = len(urlparse(url).path.strip('/').split('/'))
                    if current_depth <= self.config.crawl_depth:
                        self.urls_to_visit.append(url)
                        logger.debug(f"Queued URL: {url}")

        except Exception as e:
            logger.error(f"Error queuing URLs: {e}")
