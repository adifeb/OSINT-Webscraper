"""
Data models for company profiles and OSINT data
"""
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional, Any
from datetime import datetime
import json


@dataclass
class ContactInfo:
    """Contact information data model"""
    type: str  # email, phone, address
    value: str
    source: str
    confidence: float = 1.0
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Technology:
    """Technology detection data model"""
    name: str
    confidence: float
    source: str
    categories: List[str] = field(default_factory=list)
    version: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Person:
    """Person/employee data model"""
    name: str
    title: Optional[str] = None
    department: Optional[str] = None
    source: str = ""
    profiles: Dict[str, str] = field(default_factory=dict)  # platform -> URL

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class BasicInfo:
    """Basic company information"""
    name: str
    website: str
    description: str = ""
    founded: str = ""
    size: str = ""  # e.g., "100-500 employees"
    industry: str = ""
    locations: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class SocialPresence:
    """Social media presence"""
    linkedin: str = ""
    twitter: str = ""
    facebook: str = ""
    github: str = ""
    instagram: str = ""
    youtube: str = ""

    def to_dict(self) -> dict:
        return {k: v for k, v in asdict(self).items() if v}


@dataclass
class Metadata:
    """Scraping metadata"""
    total_urls_crawled: int = 0
    scraping_duration_seconds: float = 0.0
    data_points_collected: int = 0
    sources_used: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class CompanyProfile:
    """
    Complete company profile from OSINT gathering
    """
    target: str
    scraped_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    basic_info: BasicInfo = field(default_factory=lambda: BasicInfo(name="", website=""))
    technologies: List[Technology] = field(default_factory=list)
    contacts: List[ContactInfo] = field(default_factory=list)
    people: List[Person] = field(default_factory=list)
    social_presence: SocialPresence = field(default_factory=SocialPresence)
    metadata: Metadata = field(default_factory=Metadata)

    def add_contact(self, contact_type: str, value: str, source: str, confidence: float = 1.0):
        """Add contact information"""
        contact = ContactInfo(
            type=contact_type,
            value=value,
            source=source,
            confidence=confidence
        )
        self.contacts.append(contact)
        self.metadata.data_points_collected += 1

    def add_technology(self, name: str, confidence: float, source: str,
                      categories: List[str] = None, version: str = None):
        """Add detected technology"""
        tech = Technology(
            name=name,
            confidence=confidence,
            source=source,
            categories=categories or [],
            version=version
        )
        self.technologies.append(tech)
        self.metadata.data_points_collected += 1

    def add_person(self, name: str, title: str = None, department: str = None,
                   source: str = "", profiles: Dict[str, str] = None):
        """Add person information"""
        person = Person(
            name=name,
            title=title,
            department=department,
            source=source,
            profiles=profiles or {}
        )
        self.people.append(person)
        self.metadata.data_points_collected += 1

    def set_basic_info(self, **kwargs):
        """Update basic information"""
        for key, value in kwargs.items():
            if hasattr(self.basic_info, key) and value:
                setattr(self.basic_info, key, value)

    def set_social_presence(self, **kwargs):
        """Update social media presence"""
        for key, value in kwargs.items():
            if hasattr(self.social_presence, key) and value:
                setattr(self.social_presence, key, value)

    def add_error(self, error: str):
        """Add error to metadata"""
        self.metadata.errors.append(error)

    def add_warning(self, warning: str):
        """Add warning to metadata"""
        self.metadata.warnings.append(warning)

    def to_dict(self) -> dict:
        """
        Convert profile to dictionary

        Returns:
            Dictionary representation
        """
        # Helper to convert items that might be dicts or dataclass objects
        def to_dict_safe(item):
            if hasattr(item, 'to_dict'):
                return item.to_dict()
            elif isinstance(item, dict):
                return item
            else:
                return item

        return {
            'target': self.target,
            'scraped_at': self.scraped_at,
            'profile': {
                'basic_info': self.basic_info.to_dict(),
                'technologies': [to_dict_safe(t) for t in self.technologies],
                'contacts': [to_dict_safe(c) for c in self.contacts],
                'people': [to_dict_safe(p) for p in self.people],
                'social_presence': self.social_presence.to_dict(),
            },
            'metadata': self.metadata.to_dict()
        }

    def to_json(self, indent: int = 2) -> str:
        """
        Convert profile to JSON string

        Args:
            indent: JSON indentation level

        Returns:
            JSON string
        """
        return json.dumps(self.to_dict(), indent=indent)

    def to_markdown(self) -> str:
        """
        Convert profile to Markdown report

        Returns:
            Markdown formatted string
        """
        md = []

        md.append(f"# OSINT Report: {self.target}")
        md.append(f"\n**Generated:** {self.scraped_at}")
        md.append(f"\n---\n")

        # Basic Info
        md.append("## Basic Information\n")
        if self.basic_info.name:
            md.append(f"- **Name:** {self.basic_info.name}")
        if self.basic_info.website:
            md.append(f"- **Website:** {self.basic_info.website}")
        if self.basic_info.description:
            md.append(f"- **Description:** {self.basic_info.description}")
        if self.basic_info.founded:
            md.append(f"- **Founded:** {self.basic_info.founded}")
        if self.basic_info.size:
            md.append(f"- **Size:** {self.basic_info.size}")
        if self.basic_info.industry:
            md.append(f"- **Industry:** {self.basic_info.industry}")
        if self.basic_info.locations:
            md.append(f"- **Locations:** {', '.join(self.basic_info.locations)}")

        # Helper to get attribute from dict or object
        def get_attr(item, key, default=None):
            if isinstance(item, dict):
                return item.get(key, default)
            else:
                return getattr(item, key, default)

        # Technologies
        if self.technologies:
            md.append("\n## Technologies Detected\n")
            for tech in sorted(self.technologies, key=lambda x: get_attr(x, 'confidence', 0), reverse=True):
                categories = get_attr(tech, 'categories', [])
                categories_str = ', '.join(categories) if categories else 'N/A'
                confidence = get_attr(tech, 'confidence', 0)
                md.append(f"- **{get_attr(tech, 'name')}** (Confidence: {confidence:.0%})")
                md.append(f"  - Categories: {categories_str}")
                md.append(f"  - Source: {get_attr(tech, 'source')}")

        # Contacts
        if self.contacts:
            md.append("\n## Contact Information\n")
            emails = [c for c in self.contacts if get_attr(c, 'type') == 'email']
            phones = [c for c in self.contacts if get_attr(c, 'type') == 'phone']

            if emails:
                md.append("### Email Addresses\n")
                for contact in emails:
                    md.append(f"- {get_attr(contact, 'value')} (Source: {get_attr(contact, 'source')})")

            if phones:
                md.append("\n### Phone Numbers\n")
                for contact in phones:
                    md.append(f"- {get_attr(contact, 'value')} (Source: {get_attr(contact, 'source')})")

        # Social Presence
        social_dict = self.social_presence.to_dict()
        if social_dict:
            md.append("\n## Social Media Presence\n")
            for platform, url in social_dict.items():
                md.append(f"- **{platform.title()}:** {url}")

        # People
        if self.people:
            md.append(f"\n## Team Members ({len(self.people)})\n")
            for person in self.people[:20]:  # Limit to first 20
                md.append(f"- **{get_attr(person, 'name')}**")
                title = get_attr(person, 'title')
                if title:
                    md.append(f"  - Title: {title}")
                department = get_attr(person, 'department')
                if department:
                    md.append(f"  - Department: {department}")

        # Metadata
        md.append("\n## Scraping Metadata\n")
        md.append(f"- **URLs Crawled:** {self.metadata.total_urls_crawled}")
        md.append(f"- **Duration:** {self.metadata.scraping_duration_seconds:.2f} seconds")
        md.append(f"- **Data Points:** {self.metadata.data_points_collected}")
        md.append(f"- **Sources:** {', '.join(self.metadata.sources_used)}")

        if self.metadata.errors:
            md.append(f"\n### Errors ({len(self.metadata.errors)})\n")
            for error in self.metadata.errors[:10]:  # Limit errors shown
                md.append(f"- {error}")

        if self.metadata.warnings:
            md.append(f"\n### Warnings ({len(self.metadata.warnings)})\n")
            for warning in self.metadata.warnings[:10]:
                md.append(f"- {warning}")

        md.append("\n---")
        md.append("\n*Generated by OSINT Security Research Tool*")
        md.append("\n*For authorized security research and penetration testing only*")

        return '\n'.join(md)

    def to_csv_rows(self) -> List[List[str]]:
        """
        Convert profile to CSV rows

        Returns:
            List of rows (each row is a list of values)
        """
        # Helper to get attribute from dict or object
        def get_attr(item, key, default=None):
            if isinstance(item, dict):
                return item.get(key, default)
            else:
                return getattr(item, key, default)

        rows = []

        # Header
        rows.append(['Category', 'Type', 'Value', 'Source', 'Confidence', 'Additional Info'])

        # Basic info
        if self.basic_info.name:
            rows.append(['Basic Info', 'Name', self.basic_info.name, '', '1.0', ''])
        if self.basic_info.website:
            rows.append(['Basic Info', 'Website', self.basic_info.website, '', '1.0', ''])

        # Technologies
        for tech in self.technologies:
            categories = get_attr(tech, 'categories', [])
            rows.append([
                'Technology',
                get_attr(tech, 'name', ''),
                ', '.join(categories) if categories else '',
                get_attr(tech, 'source', ''),
                str(get_attr(tech, 'confidence', 0)),
                get_attr(tech, 'version', '') or ''
            ])

        # Contacts
        for contact in self.contacts:
            rows.append([
                'Contact',
                get_attr(contact, 'type', ''),
                get_attr(contact, 'value', ''),
                get_attr(contact, 'source', ''),
                str(get_attr(contact, 'confidence', 0)),
                ''
            ])

        # People
        for person in self.people:
            rows.append([
                'Person',
                get_attr(person, 'name', ''),
                get_attr(person, 'title', '') or '',
                get_attr(person, 'source', ''),
                '1.0',
                get_attr(person, 'department', '') or ''
            ])

        return rows
