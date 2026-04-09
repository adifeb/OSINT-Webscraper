"""
Deduplication utilities for removing duplicate data entries
"""
from typing import List, Dict, Any, Set, Union
from collections import defaultdict
import hashlib
import json


class Deduplicator:
    """
    Handles deduplication of collected data based on various strategies
    """

    def __init__(self):
        self.seen_hashes: Set[str] = set()
        self.seen_normalized: Dict[str, Any] = {}

    @staticmethod
    def _hash_dict(data: dict) -> str:
        """
        Create a hash of a dictionary for comparison

        Args:
            data: Dictionary to hash

        Returns:
            Hash string
        """
        # Sort keys for consistent hashing
        sorted_data = json.dumps(data, sort_keys=True)
        return hashlib.md5(sorted_data.encode()).hexdigest()

    def deduplicate_contacts(self, contacts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Deduplicate contact information

        Args:
            contacts: List of contact dictionaries or ContactInfo objects

        Returns:
            Deduplicated list with merged sources
        """
        if not contacts:
            return []

        # Group by type and value
        grouped = defaultdict(list)

        for contact in contacts:
            # Handle both dict and dataclass objects
            if hasattr(contact, 'to_dict'):
                contact_dict = contact.to_dict()
            elif isinstance(contact, dict):
                contact_dict = contact
            else:
                continue

            key = (contact_dict.get('type'), contact_dict.get('value', '').lower().strip())
            grouped[key].append(contact_dict)

        deduplicated = []

        for (contact_type, value), items in grouped.items():
            if not value:
                continue

            # Merge multiple sources and take highest confidence
            merged = {
                'type': contact_type,
                'value': items[0]['value'],  # Use original case from first item
                'sources': list(set([item.get('source', 'unknown') for item in items])),
                'confidence': max([item.get('confidence', 0.5) for item in items]),
                'first_seen': min([item.get('timestamp', '') for item in items if item.get('timestamp')], default=''),
            }

            deduplicated.append(merged)

        return deduplicated

    def deduplicate_technologies(self, technologies: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Deduplicate technology detections

        Args:
            technologies: List of technology dictionaries or Technology objects

        Returns:
            Deduplicated list with merged sources
        """
        if not technologies:
            return []

        # Group by name (case-insensitive)
        grouped = defaultdict(list)

        for tech in technologies:
            # Handle both dict and dataclass objects
            if hasattr(tech, 'to_dict'):
                tech_dict = tech.to_dict()
            elif isinstance(tech, dict):
                tech_dict = tech
            else:
                continue

            name = tech_dict.get('name', '').lower().strip()
            if name:
                grouped[name].append(tech_dict)

        deduplicated = []

        for name, items in grouped.items():
            # Merge detections from multiple sources
            merged = {
                'name': items[0]['name'],  # Use original case from first item
                'sources': list(set([item.get('source', 'unknown') for item in items])),
                'confidence': max([item.get('confidence', 0.5) for item in items]),
                'categories': list(set([
                    cat for item in items
                    if item.get('categories')
                    for cat in item['categories']
                ])),
                'versions': list(set([
                    item.get('version') for item in items
                    if item.get('version')
                ])),
            }

            deduplicated.append(merged)

        # Sort by confidence
        deduplicated.sort(key=lambda x: x['confidence'], reverse=True)

        return deduplicated

    def deduplicate_urls(self, urls: List[str]) -> List[str]:
        """
        Deduplicate URLs with normalization

        Args:
            urls: List of URLs

        Returns:
            Deduplicated list
        """
        if not urls:
            return []

        from utils.validators import DataValidator

        seen = set()
        deduplicated = []

        for url in urls:
            normalized = DataValidator.normalize_url(url)

            if normalized and normalized not in seen:
                seen.add(normalized)
                deduplicated.append(url)  # Keep original URL

        return deduplicated

    def deduplicate_people(self, people: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Deduplicate people information

        Args:
            people: List of people dictionaries or Person objects

        Returns:
            Deduplicated list with merged information
        """
        if not people:
            return []

        # Group by name (case-insensitive)
        grouped = defaultdict(list)

        for person in people:
            # Handle both dict and dataclass objects
            if hasattr(person, 'to_dict'):
                person_dict = person.to_dict()
            elif isinstance(person, dict):
                person_dict = person
            else:
                continue

            name = person_dict.get('name', '').lower().strip()
            if name:
                grouped[name].append(person_dict)

        deduplicated = []

        for name, items in grouped.items():
            # Merge information from multiple sources
            merged = {
                'name': items[0]['name'],  # Use original case
                'titles': list(set([
                    item.get('title') for item in items
                    if item.get('title')
                ])),
                'departments': list(set([
                    item.get('department') for item in items
                    if item.get('department')
                ])),
                'sources': list(set([item.get('source', 'unknown') for item in items])),
                'profiles': {}
            }

            # Merge social profiles
            for item in items:
                if item.get('profiles'):
                    merged['profiles'].update(item['profiles'])

            deduplicated.append(merged)

        return deduplicated

    def merge_profiles(self, profiles: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Merge multiple company profiles into one

        Args:
            profiles: List of profile dictionaries

        Returns:
            Merged profile dictionary
        """
        if not profiles:
            return {}

        if len(profiles) == 1:
            return profiles[0]

        merged = {
            'basic_info': {},
            'technologies': [],
            'contacts': [],
            'people': [],
            'social_presence': {},
            'metadata': {}
        }

        # Merge basic info (take first non-empty value)
        for profile in profiles:
            basic = profile.get('basic_info', {})
            for key, value in basic.items():
                if value and not merged['basic_info'].get(key):
                    merged['basic_info'][key] = value

        # Merge locations (unique list)
        all_locations = []
        for profile in profiles:
            locations = profile.get('basic_info', {}).get('locations', [])
            all_locations.extend(locations)
        if all_locations:
            merged['basic_info']['locations'] = list(set(all_locations))

        # Merge and deduplicate technologies
        all_tech = []
        for profile in profiles:
            all_tech.extend(profile.get('technologies', []))
        merged['technologies'] = self.deduplicate_technologies(all_tech)

        # Merge and deduplicate contacts
        all_contacts = []
        for profile in profiles:
            all_contacts.extend(profile.get('contacts', []))
        merged['contacts'] = self.deduplicate_contacts(all_contacts)

        # Merge and deduplicate people
        all_people = []
        for profile in profiles:
            all_people.extend(profile.get('people', []))
        merged['people'] = self.deduplicate_people(all_people)

        # Merge social presence
        for profile in profiles:
            social = profile.get('social_presence', {})
            merged['social_presence'].update(social)

        # Aggregate metadata
        total_urls = sum([p.get('metadata', {}).get('total_urls_crawled', 0) for p in profiles])
        total_duration = sum([p.get('metadata', {}).get('scraping_duration_seconds', 0) for p in profiles])
        total_data_points = sum([p.get('metadata', {}).get('data_points_collected', 0) for p in profiles])

        merged['metadata'] = {
            'total_urls_crawled': total_urls,
            'scraping_duration_seconds': total_duration,
            'data_points_collected': total_data_points,
            'sources_merged': len(profiles)
        }

        return merged
