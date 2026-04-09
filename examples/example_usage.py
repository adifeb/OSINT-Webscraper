#!/usr/bin/env python3
"""
Example usage of the OSINT scraper as a Python library
"""
from config import ScraperConfig
from models.company_profile import CompanyProfile
from scrapers.website_scraper import WebsiteScraper
from scrapers.github_scraper import GitHubScraper
from utils.deduplicator import Deduplicator


def example_website_scraping():
    """
    Example: Scrape a company website
    """
    print("Example 1: Website Scraping")
    print("-" * 50)

    # Configure scraper
    config = ScraperConfig(
        target="https://example.com",
        rate_limit=1.0,
        crawl_depth=2,
        max_urls=10,
        require_confirmation=False,  # For demo purposes only
    )

    # Create profile
    profile = CompanyProfile(target=config.target)

    # Scrape website
    with WebsiteScraper(config) as scraper:
        profile = scraper.scrape(profile)

    # Display results
    print(f"\nResults for {profile.target}:")
    print(f"- Technologies found: {len(profile.technologies)}")
    print(f"- Contacts found: {len(profile.contacts)}")
    print(f"- URLs crawled: {profile.metadata.total_urls_crawled}")

    # Show top technologies
    if profile.technologies:
        print("\nTop Technologies:")
        for tech in sorted(profile.technologies, key=lambda x: x.confidence, reverse=True)[:5]:
            print(f"  - {tech.name}: {tech.confidence:.0%}")

    # Save to file
    with open("example_output.json", "w") as f:
        f.write(profile.to_json())

    print("\n✓ Output saved to example_output.json")


def example_github_scraping():
    """
    Example: Scrape GitHub organization
    """
    print("\n\nExample 2: GitHub Organization Scraping")
    print("-" * 50)

    # Configure scraper
    config = ScraperConfig(
        target="github",  # GitHub organization name
        sources=["github"],
        rate_limit=2.0,
        require_confirmation=False,
    )

    # Create profile
    profile = CompanyProfile(target=config.target)

    # Scrape GitHub
    with GitHubScraper(config) as scraper:
        profile = scraper.scrape(profile)

    # Display results
    print(f"\nResults for {profile.target}:")
    print(f"- Technologies found: {len(profile.technologies)}")
    print(f"- Public members: {len(profile.people)}")

    # Show programming languages
    if profile.technologies:
        print("\nProgramming Languages:")
        for tech in sorted(profile.technologies, key=lambda x: x.confidence, reverse=True)[:10]:
            print(f"  - {tech.name}: {tech.confidence:.0%}")


def example_deduplication():
    """
    Example: Deduplication of collected data
    """
    print("\n\nExample 3: Data Deduplication")
    print("-" * 50)

    # Create sample data with duplicates
    contacts = [
        {"type": "email", "value": "info@example.com", "source": "website", "confidence": 0.9},
        {"type": "email", "value": "info@example.com", "source": "contact_page", "confidence": 1.0},
        {"type": "email", "value": "INFO@EXAMPLE.COM", "source": "footer", "confidence": 0.8},
    ]

    technologies = [
        {"name": "React", "source": "html", "confidence": 0.95, "categories": ["Frontend"]},
        {"name": "react", "source": "npm", "confidence": 0.90, "categories": ["JavaScript"]},
        {"name": "React", "source": "github", "confidence": 0.85, "categories": ["Framework"]},
    ]

    # Deduplicate
    deduplicator = Deduplicator()

    deduplicated_contacts = deduplicator.deduplicate_contacts(contacts)
    deduplicated_tech = deduplicator.deduplicate_technologies(technologies)

    print(f"\nContacts:")
    print(f"  Original: {len(contacts)}")
    print(f"  After deduplication: {len(deduplicated_contacts)}")

    print(f"\nTechnologies:")
    print(f"  Original: {len(technologies)}")
    print(f"  After deduplication: {len(deduplicated_tech)}")

    # Show deduplicated data
    if deduplicated_contacts:
        contact = deduplicated_contacts[0]
        print(f"\n  Merged contact:")
        print(f"    Value: {contact['value']}")
        print(f"    Sources: {', '.join(contact['sources'])}")
        print(f"    Confidence: {contact['confidence']:.0%}")

    if deduplicated_tech:
        tech = deduplicated_tech[0]
        print(f"\n  Merged technology:")
        print(f"    Name: {tech['name']}")
        print(f"    Sources: {', '.join(tech['sources'])}")
        print(f"    Confidence: {tech['confidence']:.0%}")
        print(f"    Categories: {', '.join(tech['categories'])}")


def example_output_formats():
    """
    Example: Different output formats
    """
    print("\n\nExample 4: Output Formats")
    print("-" * 50)

    # Create sample profile
    profile = CompanyProfile(target="Example Corp")
    profile.set_basic_info(
        name="Example Corp",
        website="https://example.com",
        description="A technology company"
    )
    profile.add_technology("Python", 0.95, "github", ["Programming Language"])
    profile.add_contact("email", "info@example.com", "website", 1.0)

    # JSON format
    print("\n1. JSON Format:")
    json_output = profile.to_json(indent=2)
    print(json_output[:200] + "...")

    # Markdown format
    print("\n2. Markdown Format:")
    md_output = profile.to_markdown()
    print(md_output[:300] + "...")

    # CSV format
    print("\n3. CSV Format:")
    csv_rows = profile.to_csv_rows()
    print(f"  Total rows: {len(csv_rows)}")
    print(f"  Header: {csv_rows[0]}")


if __name__ == "__main__":
    print("=" * 50)
    print("OSINT Scraper - Example Usage")
    print("=" * 50)
    print("\nNOTE: These examples are for demonstration only.")
    print("Always obtain proper authorization before scraping.")
    print("=" * 50)

    # Run examples (commented out by default)
    # Uncomment the examples you want to run

    # example_website_scraping()
    # example_github_scraping()
    example_deduplication()
    example_output_formats()

    print("\n" + "=" * 50)
    print("Examples completed!")
    print("=" * 50)
