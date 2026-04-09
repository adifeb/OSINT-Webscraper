"""
GitHub scraper for collecting public organization information
"""
import logging
import json
from typing import Dict, List, Optional
from collections import Counter

from scrapers.base_scraper import BaseScraper
from models.company_profile import CompanyProfile


logger = logging.getLogger(__name__)


class GitHubScraper(BaseScraper):
    """
    Scrapes public GitHub organization data
    Uses GitHub API (no authentication bypass)
    """

    GITHUB_API_BASE = "https://api.github.com"

    def __init__(self, config):
        super().__init__(config)

        # Add GitHub token if available
        if config.github_token:
            self.session.headers.update({
                'Authorization': f'token {config.github_token}'
            })
            logger.info("Using GitHub token for authentication")
        else:
            logger.warning("No GitHub token provided - API rate limits will be low (60 requests/hour)")

    def scrape(self, profile: CompanyProfile) -> CompanyProfile:
        """
        Scrape GitHub organization

        Args:
            profile: Company profile to populate

        Returns:
            Updated profile
        """
        # Extract org name from target
        org_name = self._extract_org_name(self.config.target)

        if not org_name:
            error = "Could not determine GitHub organization name from target"
            logger.error(error)
            profile.add_error(error)
            return profile

        logger.info(f"Starting GitHub scrape of organization: {org_name}")
        self.log_activity("github_scrape_started", {"org": org_name})

        try:
            # Get organization info
            org_info = self._get_organization_info(org_name)
            if org_info:
                self._extract_org_info(org_info, profile)

            # Get repositories
            repos = self._get_repositories(org_name)
            if repos:
                self._analyze_repositories(repos, profile)

            # Get public members
            members = self._get_public_members(org_name)
            if members:
                self._extract_member_info(members, profile)

            profile.metadata.sources_used.append('github')
            logger.info("GitHub scrape completed successfully")
            self.log_activity("github_scrape_completed", {"org": org_name})

        except Exception as e:
            error = f"Error scraping GitHub: {e}"
            logger.error(error)
            profile.add_error(error)

        return profile

    def _extract_org_name(self, target: str) -> Optional[str]:
        """
        Extract GitHub organization name from target

        Args:
            target: Target string (org name or GitHub URL)

        Returns:
            Organization name or None
        """
        # If it's a GitHub URL, extract org name
        if 'github.com' in target:
            parts = target.rstrip('/').split('/')
            if len(parts) >= 4:
                return parts[3]  # https://github.com/ORG_NAME
            elif len(parts) == 1:
                return parts[0]

        # Otherwise assume it's the org name
        return target.strip()

    def _get_organization_info(self, org_name: str) -> Optional[Dict]:
        """
        Get organization information from GitHub API

        Args:
            org_name: Organization name

        Returns:
            Organization info dictionary or None
        """
        url = f"{self.GITHUB_API_BASE}/orgs/{org_name}"

        try:
            # GitHub API doesn't have robots.txt restrictions for their own API
            # But we still respect rate limiting
            self.rate_limiter.acquire()

            response = self.session.get(url, timeout=self.config.timeout)

            if response.status_code == 404:
                logger.warning(f"GitHub organization not found: {org_name}")
                return None

            response.raise_for_status()
            self.stats['requests_made'] += 1

            return response.json()

        except Exception as e:
            logger.error(f"Error fetching GitHub org info: {e}")
            self.stats['requests_failed'] += 1
            return None

    def _get_repositories(self, org_name: str, max_repos: int = 100) -> List[Dict]:
        """
        Get organization repositories

        Args:
            org_name: Organization name
            max_repos: Maximum number of repos to fetch

        Returns:
            List of repository dictionaries
        """
        url = f"{self.GITHUB_API_BASE}/orgs/{org_name}/repos"
        repos = []

        try:
            page = 1
            per_page = min(100, max_repos)

            while len(repos) < max_repos:
                self.rate_limiter.acquire()

                response = self.session.get(
                    url,
                    params={'page': page, 'per_page': per_page, 'sort': 'updated'},
                    timeout=self.config.timeout
                )

                if response.status_code != 200:
                    break

                self.stats['requests_made'] += 1
                page_repos = response.json()

                if not page_repos:
                    break

                repos.extend(page_repos)
                page += 1

            logger.info(f"Found {len(repos)} repositories")
            return repos[:max_repos]

        except Exception as e:
            logger.error(f"Error fetching repositories: {e}")
            return repos

    def _get_public_members(self, org_name: str, max_members: int = 100) -> List[Dict]:
        """
        Get public organization members

        Args:
            org_name: Organization name
            max_members: Maximum number of members to fetch

        Returns:
            List of member dictionaries
        """
        url = f"{self.GITHUB_API_BASE}/orgs/{org_name}/members"
        members = []

        try:
            page = 1
            per_page = min(100, max_members)

            while len(members) < max_members:
                self.rate_limiter.acquire()

                response = self.session.get(
                    url,
                    params={'page': page, 'per_page': per_page},
                    timeout=self.config.timeout
                )

                if response.status_code != 200:
                    break

                self.stats['requests_made'] += 1
                page_members = response.json()

                if not page_members:
                    break

                members.extend(page_members)
                page += 1

            logger.info(f"Found {len(members)} public members")
            return members[:max_members]

        except Exception as e:
            logger.error(f"Error fetching members: {e}")
            return members

    def _extract_org_info(self, org_info: Dict, profile: CompanyProfile):
        """
        Extract organization information

        Args:
            org_info: Organization info from API
            profile: Profile to update
        """
        try:
            # Basic info
            if org_info.get('name'):
                profile.set_basic_info(name=org_info['name'])

            if org_info.get('description'):
                profile.set_basic_info(description=org_info['description'])

            if org_info.get('blog'):
                profile.set_basic_info(website=org_info['blog'])

            if org_info.get('location'):
                locations = profile.basic_info.locations or []
                locations.append(org_info['location'])
                profile.set_basic_info(locations=locations)

            # Social presence
            if org_info.get('html_url'):
                profile.set_social_presence(github=org_info['html_url'])

            if org_info.get('twitter_username'):
                profile.set_social_presence(
                    twitter=f"https://twitter.com/{org_info['twitter_username']}"
                )

            # Contact info
            if org_info.get('email'):
                profile.add_contact('email', org_info['email'], 'github', confidence=1.0)

            logger.info("Extracted organization info from GitHub")

        except Exception as e:
            logger.error(f"Error extracting org info: {e}")

    def _analyze_repositories(self, repos: List[Dict], profile: CompanyProfile):
        """
        Analyze repositories to extract technology information

        Args:
            repos: List of repositories
            profile: Profile to update
        """
        try:
            # Count languages used
            language_counter = Counter()
            topics_counter = Counter()

            for repo in repos:
                # Language
                if repo.get('language'):
                    language_counter[repo['language']] += 1

                # Topics
                if repo.get('topics'):
                    for topic in repo['topics']:
                        topics_counter[topic] += 1

            # Add languages as technologies
            total_repos = len(repos)
            for language, count in language_counter.most_common(10):
                confidence = min(0.95, count / total_repos)
                profile.add_technology(
                    name=language,
                    confidence=confidence,
                    source='github',
                    categories=['Programming Language']
                )

            # Add popular topics as technologies
            for topic, count in topics_counter.most_common(10):
                confidence = min(0.85, count / total_repos)
                profile.add_technology(
                    name=topic,
                    confidence=confidence,
                    source='github_topics',
                    categories=['Technology', 'Tool']
                )

            logger.info(f"Analyzed {len(repos)} repositories")

        except Exception as e:
            logger.error(f"Error analyzing repositories: {e}")

    def _extract_member_info(self, members: List[Dict], profile: CompanyProfile):
        """
        Extract public member information

        Args:
            members: List of members
            profile: Profile to update
        """
        try:
            # Note: We only collect PUBLIC member information
            # We do NOT scrape personal details - only what GitHub exposes publicly

            for member in members[:50]:  # Limit to first 50
                username = member.get('login')
                if username:
                    profile.add_person(
                        name=username,
                        title='Developer',  # Generic title
                        source='github',
                        profiles={'github': member.get('html_url', '')}
                    )

            logger.info(f"Extracted info for {len(members)} public members")

        except Exception as e:
            logger.error(f"Error extracting member info: {e}")

    def check_rate_limit(self) -> Dict:
        """
        Check GitHub API rate limit

        Returns:
            Rate limit information
        """
        url = f"{self.GITHUB_API_BASE}/rate_limit"

        try:
            response = self.session.get(url, timeout=self.config.timeout)
            response.raise_for_status()
            return response.json()

        except Exception as e:
            logger.error(f"Error checking rate limit: {e}")
            return {}
