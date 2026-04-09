#!/usr/bin/env python3
"""
OSINT Web Scraper - Ethical Security Research Tool
For authorized reconnaissance and security research only
"""
import argparse
import sys
import time
import logging
from pathlib import Path
from typing import List
import csv
import json

from colorama import init, Fore, Style
from tqdm import tqdm

from config import ScraperConfig
from models.company_profile import CompanyProfile
from scrapers.website_scraper import WebsiteScraper
from scrapers.github_scraper import GitHubScraper
from utils.deduplicator import Deduplicator


# Initialize colorama for cross-platform colored output
init()

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('osint_scraper.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def print_banner():
    """Print tool banner"""
    banner = f"""
{Fore.CYAN}╔═══════════════════════════════════════════════════════════════╗
║           OSINT Security Research Tool v1.0                   ║
║                                                               ║
║  Ethical Web Scraping for Authorized Security Research       ║
╚═══════════════════════════════════════════════════════════════╝{Style.RESET_ALL}
"""
    print(banner)


def print_legal_warning():
    """Print legal and ethical warnings"""
    warning = f"""
{Fore.YELLOW}⚠️  LEGAL AND ETHICAL NOTICE ⚠️{Style.RESET_ALL}

{Fore.RED}This tool is designed for AUTHORIZED security research ONLY.{Style.RESET_ALL}

By using this tool, you acknowledge that:

1. ✓ You have EXPLICIT AUTHORIZATION to conduct reconnaissance on the target
2. ✓ You will ONLY collect publicly available information
3. ✓ You will RESPECT robots.txt without exception
4. ✓ You will use appropriate rate limiting to avoid impacting target systems
5. ✓ You will NOT attempt to bypass authentication or security controls
6. ✓ You will COMPLY with all applicable laws and regulations (GDPR, CCPA, etc.)
7. ✓ You will NOT collect or store personal data without proper consent
8. ✓ You will maintain detailed logs of all scraping activities for audit

{Fore.RED}UNAUTHORIZED USE IS ILLEGAL AND UNETHICAL{Style.RESET_ALL}

Use cases:
  • Authorized penetration testing engagements
  • Security research with organizational approval
  • Threat intelligence gathering (public sources only)
  • Due diligence investigations with proper authorization

{Fore.YELLOW}All activities are logged for compliance and audit purposes.{Style.RESET_ALL}
"""
    print(warning)


def get_user_confirmation() -> bool:
    """
    Get user confirmation that they understand the legal requirements

    Returns:
        True if user confirms, False otherwise
    """
    print(f"\n{Fore.CYAN}Do you confirm that you have authorization to scrape the target? (yes/no):{Style.RESET_ALL} ", end='')

    response = input().strip().lower()

    if response in ['yes', 'y']:
        print(f"{Fore.GREEN}✓ Authorization confirmed{Style.RESET_ALL}\n")
        logger.info("User confirmed authorization")
        return True
    else:
        print(f"{Fore.RED}✗ Authorization not confirmed. Exiting.{Style.RESET_ALL}\n")
        logger.warning("User did not confirm authorization")
        return False


def parse_arguments():
    """
    Parse command line arguments

    Returns:
        Parsed arguments
    """
    parser = argparse.ArgumentParser(
        description='OSINT Security Research Tool - Ethical Web Scraping',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic website scraping
  python osint_scraper.py --target "https://example.com"

  # Multiple sources
  python osint_scraper.py --target "Example Corp" \\
    --sources website,github \\
    --output example_corp.json

  # Custom rate limiting
  python osint_scraper.py --target "https://example.com" \\
    --rate-limit 0.5 \\
    --depth 3 \\
    --output-format markdown

  # GitHub organization
  python osint_scraper.py --target "example-org" \\
    --sources github \\
    --github-token YOUR_TOKEN
        """
    )

    # Required arguments
    parser.add_argument(
        '--target',
        required=True,
        help='Target URL, domain, or organization name'
    )

    # Source selection
    parser.add_argument(
        '--sources',
        default='website',
        help='Comma-separated list of sources: website,github,linkedin,twitter (default: website)'
    )

    # Output options
    parser.add_argument(
        '--output',
        default='osint_report.json',
        help='Output file path (default: osint_report.json)'
    )

    parser.add_argument(
        '--output-format',
        choices=['json', 'csv', 'markdown'],
        default='json',
        help='Output format (default: json)'
    )

    # Scraping parameters
    parser.add_argument(
        '--rate-limit',
        type=float,
        default=1.0,
        help='Requests per second (default: 1.0)'
    )

    parser.add_argument(
        '--depth',
        type=int,
        default=3,
        help='Maximum crawl depth (default: 3)'
    )

    parser.add_argument(
        '--max-urls',
        type=int,
        default=100,
        help='Maximum URLs to crawl (default: 100)'
    )

    parser.add_argument(
        '--timeout',
        type=int,
        default=10,
        help='Request timeout in seconds (default: 10)'
    )

    parser.add_argument(
        '--user-agent',
        default='OSINT-Security-Research-Tool/1.0 (Ethical Security Research)',
        help='Custom user agent string'
    )

    # Authentication
    parser.add_argument(
        '--github-token',
        help='GitHub API token (optional, increases rate limits)'
    )

    # Behavioral options
    parser.add_argument(
        '--no-confirm',
        action='store_true',
        help='Skip confirmation prompt (use with caution)'
    )

    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )

    parser.add_argument(
        '--proxy',
        help='Proxy URL (e.g., http://proxy:8080)'
    )

    return parser.parse_args()


def create_config(args) -> ScraperConfig:
    """
    Create configuration from arguments

    Args:
        args: Parsed arguments

    Returns:
        ScraperConfig instance
    """
    sources = [s.strip() for s in args.sources.split(',')]

    config = ScraperConfig(
        target=args.target,
        sources=sources,
        rate_limit=args.rate_limit,
        timeout=args.timeout,
        crawl_depth=args.depth,
        max_urls=args.max_urls,
        user_agent=args.user_agent,
        output_file=args.output,
        output_format=args.output_format,
        verbose=args.verbose,
        require_confirmation=not args.no_confirm,
        github_token=args.github_token,
        proxy=args.proxy,
    )

    return config


def run_scrapers(config: ScraperConfig) -> CompanyProfile:
    """
    Run all configured scrapers

    Args:
        config: Scraper configuration

    Returns:
        Populated company profile
    """
    profile = CompanyProfile(target=config.target)
    deduplicator = Deduplicator()

    start_time = time.time()

    print(f"\n{Fore.CYAN}Starting OSINT scraping...{Style.RESET_ALL}\n")

    # Website scraping
    if 'website' in config.sources:
        print(f"{Fore.YELLOW}[*] Scraping website...{Style.RESET_ALL}")
        try:
            with WebsiteScraper(config) as scraper:
                profile = scraper.scrape(profile)
            print(f"{Fore.GREEN}[✓] Website scraping completed{Style.RESET_ALL}")
        except Exception as e:
            error = f"Website scraping failed: {e}"
            logger.error(error)
            profile.add_error(error)
            print(f"{Fore.RED}[✗] Website scraping failed: {e}{Style.RESET_ALL}")

    # GitHub scraping
    if 'github' in config.sources:
        print(f"\n{Fore.YELLOW}[*] Scraping GitHub...{Style.RESET_ALL}")
        try:
            with GitHubScraper(config) as scraper:
                profile = scraper.scrape(profile)
            print(f"{Fore.GREEN}[✓] GitHub scraping completed{Style.RESET_ALL}")
        except Exception as e:
            error = f"GitHub scraping failed: {e}"
            logger.error(error)
            profile.add_error(error)
            print(f"{Fore.RED}[✗] GitHub scraping failed: {e}{Style.RESET_ALL}")

    # LinkedIn scraping (placeholder - requires special handling)
    if 'linkedin' in config.sources:
        warning = "LinkedIn scraping requires special API access and compliance considerations"
        logger.warning(warning)
        profile.add_warning(warning)
        print(f"{Fore.YELLOW}[!] LinkedIn scraping not implemented - requires API access{Style.RESET_ALL}")

    # Twitter scraping (placeholder)
    if 'twitter' in config.sources:
        warning = "Twitter scraping requires API access"
        logger.warning(warning)
        profile.add_warning(warning)
        print(f"{Fore.YELLOW}[!] Twitter scraping not implemented - requires API access{Style.RESET_ALL}")

    # Deduplicate data
    print(f"\n{Fore.YELLOW}[*] Deduplicating data...{Style.RESET_ALL}")
    profile.contacts = deduplicator.deduplicate_contacts(profile.contacts)
    profile.technologies = deduplicator.deduplicate_technologies(profile.technologies)
    profile.people = deduplicator.deduplicate_people(profile.people)

    # Update metadata
    elapsed = time.time() - start_time
    profile.metadata.scraping_duration_seconds = elapsed

    print(f"{Fore.GREEN}[✓] Deduplication completed{Style.RESET_ALL}")

    return profile


def save_output(profile: CompanyProfile, config: ScraperConfig):
    """
    Save output in specified format

    Args:
        profile: Company profile
        config: Configuration
    """
    output_path = Path(config.output_file)

    print(f"\n{Fore.YELLOW}[*] Saving output to {output_path}...{Style.RESET_ALL}")

    try:
        if config.output_format == 'json':
            with open(output_path, 'w') as f:
                f.write(profile.to_json())

        elif config.output_format == 'markdown':
            with open(output_path, 'w') as f:
                f.write(profile.to_markdown())

        elif config.output_format == 'csv':
            with open(output_path, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerows(profile.to_csv_rows())

        print(f"{Fore.GREEN}[✓] Output saved to {output_path}{Style.RESET_ALL}")
        logger.info(f"Output saved to {output_path}")

    except Exception as e:
        error = f"Failed to save output: {e}"
        logger.error(error)
        print(f"{Fore.RED}[✗] {error}{Style.RESET_ALL}")


def print_summary(profile: CompanyProfile):
    """
    Print summary of collected data

    Args:
        profile: Company profile
    """
    summary = f"""
{Fore.CYAN}╔═══════════════════════════════════════════════════════════════╗
║                      Scraping Summary                          ║
╚═══════════════════════════════════════════════════════════════╝{Style.RESET_ALL}

{Fore.GREEN}Target:{Style.RESET_ALL} {profile.target}
{Fore.GREEN}Duration:{Style.RESET_ALL} {profile.metadata.scraping_duration_seconds:.2f} seconds

{Fore.CYAN}Data Collected:{Style.RESET_ALL}
  • Technologies: {len(profile.technologies)}
  • Contacts: {len(profile.contacts)}
  • People: {len(profile.people)}
  • URLs Crawled: {profile.metadata.total_urls_crawled}
  • Total Data Points: {profile.metadata.data_points_collected}

{Fore.CYAN}Sources Used:{Style.RESET_ALL} {', '.join(profile.metadata.sources_used)}
"""

    if profile.metadata.errors:
        summary += f"\n{Fore.RED}Errors: {len(profile.metadata.errors)}{Style.RESET_ALL}"

    if profile.metadata.warnings:
        summary += f"\n{Fore.YELLOW}Warnings: {len(profile.metadata.warnings)}{Style.RESET_ALL}"

    print(summary)


def main():
    """Main entry point"""
    try:
        # Print banner
        print_banner()

        # Parse arguments
        args = parse_arguments()

        # Create configuration
        config = create_config(args)

        # Print legal warning
        print_legal_warning()

        # Get user confirmation
        if config.require_confirmation:
            if not get_user_confirmation():
                sys.exit(1)

        # Log start of scraping
        logger.info(f"Starting OSINT scraping of target: {config.target}")
        logger.info(f"Sources: {', '.join(config.sources)}")

        # Run scrapers
        profile = run_scrapers(config)

        # Save output
        save_output(profile, config)

        # Print summary
        print_summary(profile)

        # Final message
        print(f"\n{Fore.GREEN}✓ Scraping completed successfully!{Style.RESET_ALL}\n")

        logger.info("OSINT scraping completed successfully")

    except KeyboardInterrupt:
        print(f"\n\n{Fore.YELLOW}[!] Scraping interrupted by user{Style.RESET_ALL}\n")
        logger.warning("Scraping interrupted by user")
        sys.exit(130)

    except Exception as e:
        print(f"\n{Fore.RED}[✗] Fatal error: {e}{Style.RESET_ALL}\n")
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
