"""
Base scraper class with ethical checks and common functionality
All scrapers MUST inherit from this class to ensure ethical compliance
"""
from abc import ABC, abstractmethod
import requests
from typing import Dict, Optional, List
import time
import logging
from urllib.parse import urlparse

from config import ScraperConfig
from parsers.robots_parser import RobotsChecker, RobotsEnforcer
from utils.rate_limiter import AdaptiveRateLimiter
from models.company_profile import CompanyProfile


logger = logging.getLogger(__name__)


class EthicalCheckError(Exception):
    """Raised when ethical checks fail"""
    pass


class BaseScraper(ABC):
    """
    Abstract base class for all scrapers with ethical checks
    """

    def __init__(self, config: ScraperConfig):
        """
        Initialize base scraper

        Args:
            config: Scraper configuration
        """
        self.config = config

        # Initialize ethical components
        self.robots_checker = RobotsChecker(user_agent=config.user_agent)
        self.robots_enforcer = RobotsEnforcer(self.robots_checker, strict=True)
        self.rate_limiter = AdaptiveRateLimiter(requests_per_second=config.rate_limit)

        # Session for persistent connections
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': config.user_agent,
        })

        # Statistics
        self.stats = {
            'requests_made': 0,
            'requests_failed': 0,
            'robots_blocked': 0,
            'rate_limited': 0,
            'total_bytes': 0,
        }

    @abstractmethod
    def scrape(self, profile: CompanyProfile) -> CompanyProfile:
        """
        Main scraping method - must be implemented by subclasses

        Args:
            profile: Company profile to populate

        Returns:
            Updated company profile
        """
        pass

    def check_robots_txt(self, url: str) -> bool:
        """
        Check if URL is allowed by robots.txt
        CRITICAL: This enforces ethical scraping

        Args:
            url: URL to check

        Returns:
            True if allowed

        Raises:
            PermissionError: If URL is disallowed
        """
        try:
            allowed = self.robots_enforcer.check_url(url)

            if not allowed:
                self.stats['robots_blocked'] += 1
                logger.error(f"Scraping blocked by robots.txt: {url}")
                raise PermissionError(f"Robots.txt disallows scraping: {url}")

            return True

        except PermissionError:
            raise
        except Exception as e:
            logger.error(f"Error checking robots.txt for {url}: {e}")
            # Be conservative - if we can't check, don't scrape
            raise PermissionError(f"Could not verify robots.txt permission for {url}")

    def fetch_url(self, url: str, method: str = 'GET', **kwargs) -> Optional[requests.Response]:
        """
        Fetch URL with ethical checks and rate limiting

        Args:
            url: URL to fetch
            method: HTTP method
            **kwargs: Additional arguments for requests

        Returns:
            Response object or None if failed
        """
        # 1. Check robots.txt
        self.check_robots_txt(url)

        # 2. Apply rate limiting
        self.rate_limiter.acquire(blocking=True)

        # 3. Apply crawl delay if specified in robots.txt
        crawl_delay = self.robots_checker.get_crawl_delay(url)
        if crawl_delay:
            time.sleep(crawl_delay)

        # 4. Make request with retries
        for attempt in range(self.config.max_retries):
            try:
                logger.info(f"Fetching {url} (attempt {attempt + 1}/{self.config.max_retries})")

                response = self.session.request(
                    method=method,
                    url=url,
                    timeout=self.config.timeout,
                    **kwargs
                )

                # Update statistics
                self.stats['requests_made'] += 1
                self.stats['total_bytes'] += len(response.content)

                # Check for rate limiting
                if response.status_code == 429:
                    self.stats['rate_limited'] += 1
                    self.rate_limiter.report_error(429)

                    retry_after = response.headers.get('Retry-After', self.config.retry_backoff ** attempt)
                    logger.warning(f"Rate limited. Waiting {retry_after} seconds")
                    time.sleep(float(retry_after))
                    continue

                # Check for server errors
                if response.status_code >= 500:
                    self.rate_limiter.report_error(response.status_code)
                    logger.warning(f"Server error {response.status_code}. Retrying...")
                    time.sleep(self.config.retry_backoff ** attempt)
                    continue

                # Success
                response.raise_for_status()
                self.rate_limiter.report_success()

                return response

            except requests.exceptions.Timeout:
                logger.warning(f"Timeout fetching {url}. Retrying...")
                time.sleep(self.config.retry_backoff ** attempt)

            except requests.exceptions.RequestException as e:
                logger.error(f"Error fetching {url}: {e}")
                self.stats['requests_failed'] += 1
                self.rate_limiter.report_error()

                if attempt < self.config.max_retries - 1:
                    time.sleep(self.config.retry_backoff ** attempt)
                else:
                    return None

        logger.error(f"Failed to fetch {url} after {self.config.max_retries} attempts")
        return None

    def extract_domain(self, url: str) -> str:
        """
        Extract domain from URL

        Args:
            url: URL to parse

        Returns:
            Domain name
        """
        parsed = urlparse(url)
        return parsed.netloc

    def is_safe_to_scrape(self, url: str) -> tuple[bool, str]:
        """
        Comprehensive safety check before scraping

        Args:
            url: URL to check

        Returns:
            Tuple of (is_safe, reason)
        """
        from utils.validators import DataValidator

        # Validate URL format
        if not DataValidator.is_valid_url(url):
            return False, "Invalid URL format"

        # Check robots.txt
        try:
            allowed, reason = self.robots_checker.can_fetch(url)
            if not allowed:
                return False, reason
        except Exception as e:
            return False, f"Could not check robots.txt: {e}"

        # Check if HTTPS (recommended for security)
        parsed = urlparse(url)
        if parsed.scheme != 'https':
            logger.warning(f"URL is not HTTPS: {url}")

        return True, "Safe to scrape"

    def get_stats(self) -> Dict:
        """
        Get scraping statistics

        Returns:
            Statistics dictionary
        """
        stats = self.stats.copy()
        stats['rate_limiter'] = self.rate_limiter.get_stats()
        return stats

    def log_activity(self, activity: str, details: Dict = None):
        """
        Log scraping activity for audit trail

        Args:
            activity: Activity description
            details: Additional details
        """
        log_entry = {
            'timestamp': time.time(),
            'activity': activity,
            'details': details or {}
        }

        logger.info(f"Activity: {activity} - {details}")

        # In production, this would write to a persistent log file
        if self.config.log_activities:
            # TODO: Write to log file
            pass

    def close(self):
        """Clean up resources"""
        self.session.close()
        logger.info("Scraper session closed")

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()


class AuthenticationRequiredError(Exception):
    """Raised when scraping encounters authentication"""
    pass


class CaptchaDetectedError(Exception):
    """Raised when CAPTCHA is detected"""
    pass
