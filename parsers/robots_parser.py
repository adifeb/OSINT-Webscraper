"""
Robots.txt parser and enforcer - CRITICAL for ethical scraping
This module ensures we NEVER scrape content that robots.txt disallows
"""
from urllib.parse import urlparse, urljoin
from urllib.robotparser import RobotFileParser
import requests
from typing import Optional, Dict
import logging
from datetime import datetime, timedelta


logger = logging.getLogger(__name__)


class RobotsChecker:
    """
    Checks and enforces robots.txt rules
    Non-negotiable: If robots.txt disallows, scraping MUST stop
    """

    def __init__(self, user_agent: str = "*", cache_duration: int = 3600):
        """
        Initialize robots.txt checker

        Args:
            user_agent: User agent string to check permissions for
            cache_duration: How long to cache robots.txt (seconds)
        """
        self.user_agent = user_agent
        self.cache_duration = cache_duration
        self.cache: Dict[str, tuple] = {}  # domain -> (parser, timestamp)
        self.fetch_errors: Dict[str, str] = {}

    def get_robots_url(self, url: str) -> str:
        """
        Get robots.txt URL for a given URL

        Args:
            url: Target URL

        Returns:
            robots.txt URL
        """
        parsed = urlparse(url)
        return f"{parsed.scheme}://{parsed.netloc}/robots.txt"

    def _fetch_robots_txt(self, domain: str, robots_url: str) -> Optional[RobotFileParser]:
        """
        Fetch and parse robots.txt

        Args:
            domain: Domain being checked
            robots_url: URL to robots.txt

        Returns:
            RobotFileParser instance or None if fetch failed
        """
        try:
            logger.info(f"Fetching robots.txt from {robots_url}")

            response = requests.get(
                robots_url,
                timeout=10,
                headers={'User-Agent': self.user_agent}
            )

            parser = RobotFileParser()
            parser.parse(response.text.splitlines())

            logger.info(f"Successfully parsed robots.txt for {domain}")
            return parser

        except requests.exceptions.RequestException as e:
            # If robots.txt doesn't exist (404), assume allowed
            if hasattr(e, 'response') and e.response is not None and e.response.status_code == 404:
                logger.info(f"No robots.txt found for {domain} (404) - assuming allowed")
                # Create permissive parser
                parser = RobotFileParser()
                parser.parse(["User-agent: *", "Allow: /"])
                return parser

            logger.warning(f"Error fetching robots.txt from {robots_url}: {e}")
            self.fetch_errors[domain] = str(e)
            return None

    def can_fetch(self, url: str, force_refresh: bool = False) -> tuple[bool, str]:
        """
        Check if URL can be fetched according to robots.txt

        Args:
            url: URL to check
            force_refresh: Force refresh of cached robots.txt

        Returns:
            Tuple of (can_fetch: bool, reason: str)
        """
        parsed = urlparse(url)
        domain = parsed.netloc
        robots_url = self.get_robots_url(url)

        # Check cache
        if not force_refresh and domain in self.cache:
            parser, timestamp = self.cache[domain]
            age = (datetime.now() - timestamp).total_seconds()

            if age < self.cache_duration:
                allowed = parser.can_fetch(self.user_agent, url)
                reason = "Allowed by robots.txt (cached)" if allowed else "Disallowed by robots.txt (cached)"
                return allowed, reason

        # Fetch robots.txt
        parser = self._fetch_robots_txt(domain, robots_url)

        if parser is None:
            # Could not fetch robots.txt - be conservative
            if domain in self.fetch_errors:
                return False, f"Could not fetch robots.txt: {self.fetch_errors[domain]}"
            return False, "Could not fetch robots.txt - being conservative"

        # Cache the parser
        self.cache[domain] = (parser, datetime.now())

        # Check if allowed
        allowed = parser.can_fetch(self.user_agent, url)

        if allowed:
            reason = "Allowed by robots.txt"
            logger.info(f"✓ {url} - {reason}")
        else:
            reason = "Disallowed by robots.txt"
            logger.warning(f"✗ {url} - {reason}")

        return allowed, reason

    def get_crawl_delay(self, url: str) -> Optional[float]:
        """
        Get crawl delay specified in robots.txt

        Args:
            url: URL to check

        Returns:
            Crawl delay in seconds, or None if not specified
        """
        parsed = urlparse(url)
        domain = parsed.netloc

        if domain not in self.cache:
            # Fetch robots.txt first
            self.can_fetch(url)

        if domain in self.cache:
            parser, _ = self.cache[domain]
            delay = parser.crawl_delay(self.user_agent)

            if delay:
                logger.info(f"Crawl delay for {domain}: {delay} seconds")
                return float(delay)

        return None

    def get_sitemap_urls(self, url: str) -> list:
        """
        Get sitemap URLs from robots.txt

        Args:
            url: Base URL

        Returns:
            List of sitemap URLs
        """
        parsed = urlparse(url)
        domain = parsed.netloc

        if domain not in self.cache:
            # Fetch robots.txt first
            self.can_fetch(url)

        if domain in self.cache:
            parser, _ = self.cache[domain]

            # RobotFileParser doesn't expose sitemaps directly, so we need to check the parsed content
            # For now, return empty list - can be enhanced later
            return []

        return []

    def is_rate_limited(self, url: str) -> bool:
        """
        Check if we should rate limit this domain more strictly

        Args:
            url: URL to check

        Returns:
            True if extra rate limiting recommended
        """
        delay = self.get_crawl_delay(url)
        return delay is not None and delay > 1.0

    def get_disallowed_paths(self, url: str) -> list:
        """
        Get list of disallowed paths for debugging/logging

        Args:
            url: Base URL

        Returns:
            List of disallowed path patterns
        """
        parsed = urlparse(url)
        domain = parsed.netloc

        if domain not in self.cache:
            self.can_fetch(url)

        if domain in self.cache:
            parser, _ = self.cache[domain]

            # This is a bit hacky but provides useful info
            disallowed = []
            try:
                for entry in parser.entries:
                    if entry.applies_to(self.user_agent):
                        disallowed.extend([rule.path for rule in entry.rulelines if not rule.allowance])
            except Exception as e:
                logger.debug(f"Could not extract disallowed paths: {e}")

            return disallowed

        return []

    def clear_cache(self):
        """Clear the robots.txt cache"""
        self.cache.clear()
        self.fetch_errors.clear()
        logger.info("Robots.txt cache cleared")


class RobotsEnforcer:
    """
    Decorator and context manager to enforce robots.txt compliance
    """

    def __init__(self, checker: RobotsChecker, strict: bool = True):
        """
        Initialize enforcer

        Args:
            checker: RobotsChecker instance
            strict: If True, raise exception on disallowed URLs
        """
        self.checker = checker
        self.strict = strict

    def check_url(self, url: str) -> bool:
        """
        Check URL and enforce if strict mode enabled

        Args:
            url: URL to check

        Returns:
            True if allowed

        Raises:
            PermissionError: If URL disallowed and strict=True
        """
        allowed, reason = self.checker.can_fetch(url)

        if not allowed:
            message = f"Scraping disallowed by robots.txt: {url} - {reason}"
            logger.error(message)

            if self.strict:
                raise PermissionError(message)

        return allowed
