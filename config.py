"""
Configuration management for OSINT scraper
"""
import os
from typing import List, Optional
from dataclasses import dataclass, field


@dataclass
class ScraperConfig:
    """Configuration for the OSINT scraper"""

    # Target information
    target: str
    sources: List[str] = field(default_factory=lambda: ["website"])

    # Rate limiting and throttling
    rate_limit: float = 1.0  # requests per second
    timeout: int = 10  # seconds
    max_retries: int = 3
    retry_backoff: float = 2.0  # exponential backoff multiplier

    # Crawling parameters
    crawl_depth: int = 3
    max_urls: int = 100
    follow_external_links: bool = False

    # User agent and identification
    user_agent: str = "OSINT-Security-Research-Tool/1.0 (Ethical Security Research; +https://github.com/YOUR-USERNAME/osint-scraper)"

    # Proxy settings
    proxy: Optional[str] = None

    # Output settings
    output_file: str = "osint_report.json"
    output_format: str = "json"  # json, csv, markdown
    verbose: bool = False

    # Ethical and legal settings
    respect_robots_txt: bool = True  # Always True - non-negotiable
    require_confirmation: bool = True
    log_activities: bool = True
    log_file: str = "osint_scraper.log"

    # Data collection limits
    collect_emails: bool = True
    collect_phone_numbers: bool = True
    collect_social_media: bool = True
    collect_technologies: bool = True

    # JavaScript rendering
    use_javascript_rendering: bool = False
    headless_browser: bool = True

    # API keys (for services that provide them)
    github_token: Optional[str] = field(default_factory=lambda: os.getenv("GITHUB_TOKEN"))

    # AI Analysis Settings (optional - uses rule-based if not provided)
    enable_ai_analysis: bool = False
    anthropic_api_key: Optional[str] = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY"))
    ai_model: str = "claude-sonnet-4-5-20250929"
    ai_max_tokens: int = 1000

    # AI Cost Controls
    ai_max_requests_per_minute: int = 10
    ai_max_requests_per_hour: int = 500
    ai_max_cost_per_day_usd: float = 5.00
    ai_cache_ttl_seconds: int = 3600  # 1 hour

    def __post_init__(self):
        """Validate configuration"""
        if self.rate_limit <= 0:
            raise ValueError("Rate limit must be positive")

        if self.crawl_depth < 1:
            raise ValueError("Crawl depth must be at least 1")

        if not self.respect_robots_txt:
            raise ValueError("respect_robots_txt must always be True for ethical scraping")

        valid_sources = ["website", "github", "linkedin", "twitter", "facebook"]
        for source in self.sources:
            if source not in valid_sources:
                raise ValueError(f"Invalid source: {source}. Must be one of {valid_sources}")

        valid_formats = ["json", "csv", "markdown"]
        if self.output_format not in valid_formats:
            raise ValueError(f"Invalid output format: {self.output_format}. Must be one of {valid_formats}")


# Default configuration
DEFAULT_CONFIG = ScraperConfig(target="")
