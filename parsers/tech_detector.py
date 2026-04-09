"""
Technology detection and fingerprinting
Similar to Wappalyzer - detect technologies used by websites
"""
import re
from typing import List, Dict, Set
import logging


logger = logging.getLogger(__name__)


class TechnologyDetector:
    """
    Detects technologies used by websites through various fingerprinting methods
    """

    # Technology signatures
    SIGNATURES = {
        # JavaScript Frameworks
        'React': {
            'scripts': [r'react', r'react-dom'],
            'html': [r'data-reactroot', r'data-react-'],
            'confidence': 0.95
        },
        'Vue.js': {
            'scripts': [r'vue\.js', r'vue\.min\.js'],
            'html': [r'v-if=', r'v-for=', r'v-bind='],
            'confidence': 0.95
        },
        'Angular': {
            'scripts': [r'angular', r'@angular'],
            'html': [r'ng-app', r'ng-controller', r'\[ng-'],
            'confidence': 0.95
        },
        'jQuery': {
            'scripts': [r'jquery', r'jquery\.min\.js'],
            'confidence': 0.90
        },
        'Next.js': {
            'scripts': [r'_next/', r'next\.js'],
            'html': [r'__NEXT_DATA__'],
            'confidence': 0.95
        },

        # Backend Frameworks (detected through headers or patterns)
        'Django': {
            'html': [r'csrfmiddlewaretoken', r'django'],
            'cookies': [r'csrftoken', r'sessionid'],
            'confidence': 0.85
        },
        'Flask': {
            'cookies': [r'session'],
            'confidence': 0.70
        },
        'Express': {
            'headers': {'X-Powered-By': r'Express'},
            'confidence': 0.90
        },
        'Ruby on Rails': {
            'html': [r'csrf-param.*authenticity_token'],
            'cookies': [r'_.*_session'],
            'confidence': 0.85
        },

        # Content Management Systems
        'WordPress': {
            'scripts': [r'wp-content', r'wp-includes'],
            'html': [r'wp-content/themes', r'wp-content/plugins'],
            'meta': {'generator': r'WordPress'},
            'confidence': 0.95
        },
        'Drupal': {
            'scripts': [r'/sites/all/', r'/sites/default/'],
            'html': [r'Drupal'],
            'meta': {'generator': r'Drupal'},
            'confidence': 0.95
        },
        'Joomla': {
            'scripts': [r'/media/system/js/'],
            'meta': {'generator': r'Joomla'},
            'confidence': 0.95
        },

        # CSS Frameworks
        'Bootstrap': {
            'scripts': [r'bootstrap', r'bootstrap\.min\.css'],
            'html': [r'class=".*\bbootstrap\b', r'class=".*\bbtn\b'],
            'confidence': 0.85
        },
        'Tailwind CSS': {
            'html': [r'class=".*\b(?:flex|grid|px-|py-|text-|bg-)', r'tailwind'],
            'confidence': 0.80
        },
        'Material-UI': {
            'html': [r'class=".*Mui', r'class=".*makeStyles'],
            'confidence': 0.85
        },

        # Analytics and Tracking
        'Google Analytics': {
            'scripts': [r'google-analytics\.com/analytics\.js', r'googletagmanager\.com'],
            'html': [r'ga\(', r'gtag\('],
            'confidence': 0.95
        },
        'Facebook Pixel': {
            'scripts': [r'connect\.facebook\.net/en_US/fbevents\.js'],
            'confidence': 0.95
        },

        # Web Servers (from headers)
        'Nginx': {
            'headers': {'Server': r'nginx'},
            'confidence': 0.95
        },
        'Apache': {
            'headers': {'Server': r'Apache'},
            'confidence': 0.95
        },
        'Cloudflare': {
            'headers': {'Server': r'cloudflare'},
            'confidence': 0.95
        },

        # Cloud Platforms
        'AWS': {
            'headers': {'X-Amz-': r'.*'},
            'html': [r'amazonaws\.com'],
            'confidence': 0.85
        },
        'Vercel': {
            'headers': {'X-Vercel-': r'.*'},
            'confidence': 0.95
        },
        'Netlify': {
            'headers': {'X-NF-Request-ID': r'.*'},
            'confidence': 0.95
        },

        # Programming Languages (hints)
        'PHP': {
            'html': [r'\.php'],
            'headers': {'X-Powered-By': r'PHP'},
            'cookies': [r'PHPSESSID'],
            'confidence': 0.90
        },
        'ASP.NET': {
            'html': [r'\.aspx', r'__VIEWSTATE'],
            'headers': {'X-Powered-By': r'ASP\.NET'},
            'confidence': 0.95
        },
    }

    def __init__(self):
        self.detected_technologies: Dict[str, Dict] = {}

    def detect_from_html(self, html_content: str, html_parser=None) -> List[Dict]:
        """
        Detect technologies from HTML content

        Args:
            html_content: Raw HTML content
            html_parser: Optional HTMLParser instance for advanced parsing

        Returns:
            List of detected technologies with confidence scores
        """
        detected = {}

        # Check each technology signature
        for tech_name, signatures in self.SIGNATURES.items():
            matches = 0
            total_checks = 0

            # Check HTML patterns
            if 'html' in signatures:
                total_checks += len(signatures['html'])
                for pattern in signatures['html']:
                    if re.search(pattern, html_content, re.IGNORECASE):
                        matches += 1

            # Check script sources
            if 'scripts' in signatures:
                total_checks += len(signatures['scripts'])
                for pattern in signatures['scripts']:
                    if re.search(pattern, html_content, re.IGNORECASE):
                        matches += 1

            # Check meta tags
            if 'meta' in signatures and html_parser:
                meta_description = html_parser.get_meta_description()
                meta_keywords = ' '.join(html_parser.get_meta_keywords())

                total_checks += len(signatures['meta'])
                for meta_name, pattern in signatures['meta'].items():
                    if re.search(pattern, meta_description + meta_keywords, re.IGNORECASE):
                        matches += 1

            # Calculate confidence
            if matches > 0 and total_checks > 0:
                base_confidence = signatures.get('confidence', 0.75)
                match_ratio = matches / total_checks
                final_confidence = min(base_confidence * match_ratio * 1.2, 0.99)

                if final_confidence >= 0.5:  # Threshold for detection
                    detected[tech_name] = {
                        'name': tech_name,
                        'confidence': round(final_confidence, 2),
                        'source': 'html_analysis',
                        'categories': self._get_categories(tech_name)
                    }

        return list(detected.values())

    def detect_from_headers(self, headers: Dict[str, str]) -> List[Dict]:
        """
        Detect technologies from HTTP headers

        Args:
            headers: HTTP response headers

        Returns:
            List of detected technologies
        """
        detected = {}

        for tech_name, signatures in self.SIGNATURES.items():
            if 'headers' not in signatures:
                continue

            for header_name, pattern in signatures['headers'].items():
                # Check if header exists and matches pattern
                for actual_header, value in headers.items():
                    if actual_header.lower() == header_name.lower():
                        if re.search(pattern, value, re.IGNORECASE):
                            detected[tech_name] = {
                                'name': tech_name,
                                'confidence': signatures.get('confidence', 0.90),
                                'source': 'http_headers',
                                'categories': self._get_categories(tech_name)
                            }

        return list(detected.values())

    def detect_from_cookies(self, cookies: Dict[str, str]) -> List[Dict]:
        """
        Detect technologies from cookies

        Args:
            cookies: Cookie names and values

        Returns:
            List of detected technologies
        """
        detected = {}

        for tech_name, signatures in self.SIGNATURES.items():
            if 'cookies' not in signatures:
                continue

            for pattern in signatures['cookies']:
                for cookie_name in cookies.keys():
                    if re.search(pattern, cookie_name, re.IGNORECASE):
                        detected[tech_name] = {
                            'name': tech_name,
                            'confidence': signatures.get('confidence', 0.80),
                            'source': 'cookies',
                            'categories': self._get_categories(tech_name)
                        }

        return list(detected.values())

    def detect_all(self, html_content: str, headers: Dict[str, str] = None,
                   cookies: Dict[str, str] = None, html_parser=None) -> List[Dict]:
        """
        Detect technologies from all available sources

        Args:
            html_content: Raw HTML content
            headers: HTTP headers
            cookies: Cookies
            html_parser: Optional HTMLParser instance

        Returns:
            Combined list of detected technologies
        """
        all_detected = {}

        # Detect from HTML
        html_techs = self.detect_from_html(html_content, html_parser)
        for tech in html_techs:
            all_detected[tech['name']] = tech

        # Detect from headers
        if headers:
            header_techs = self.detect_from_headers(headers)
            for tech in header_techs:
                if tech['name'] in all_detected:
                    # Merge detections - use higher confidence
                    all_detected[tech['name']]['confidence'] = max(
                        all_detected[tech['name']]['confidence'],
                        tech['confidence']
                    )
                    all_detected[tech['name']]['source'] += ',http_headers'
                else:
                    all_detected[tech['name']] = tech

        # Detect from cookies
        if cookies:
            cookie_techs = self.detect_from_cookies(cookies)
            for tech in cookie_techs:
                if tech['name'] in all_detected:
                    all_detected[tech['name']]['confidence'] = max(
                        all_detected[tech['name']]['confidence'],
                        tech['confidence']
                    )
                    all_detected[tech['name']]['source'] += ',cookies'
                else:
                    all_detected[tech['name']] = tech

        # Sort by confidence
        result = sorted(all_detected.values(), key=lambda x: x['confidence'], reverse=True)

        return result

    def _get_categories(self, tech_name: str) -> List[str]:
        """
        Get categories for a technology

        Args:
            tech_name: Technology name

        Returns:
            List of categories
        """
        categories_map = {
            'React': ['JavaScript Framework', 'Frontend'],
            'Vue.js': ['JavaScript Framework', 'Frontend'],
            'Angular': ['JavaScript Framework', 'Frontend'],
            'jQuery': ['JavaScript Library', 'Frontend'],
            'Next.js': ['JavaScript Framework', 'Frontend', 'SSR'],
            'Django': ['Web Framework', 'Backend', 'Python'],
            'Flask': ['Web Framework', 'Backend', 'Python'],
            'Express': ['Web Framework', 'Backend', 'Node.js'],
            'Ruby on Rails': ['Web Framework', 'Backend', 'Ruby'],
            'WordPress': ['CMS', 'PHP'],
            'Drupal': ['CMS', 'PHP'],
            'Joomla': ['CMS', 'PHP'],
            'Bootstrap': ['CSS Framework', 'Frontend'],
            'Tailwind CSS': ['CSS Framework', 'Frontend'],
            'Material-UI': ['UI Framework', 'Frontend'],
            'Google Analytics': ['Analytics', 'Tracking'],
            'Facebook Pixel': ['Analytics', 'Tracking'],
            'Nginx': ['Web Server'],
            'Apache': ['Web Server'],
            'Cloudflare': ['CDN', 'Security'],
            'AWS': ['Cloud Platform'],
            'Vercel': ['Cloud Platform', 'Hosting'],
            'Netlify': ['Cloud Platform', 'Hosting'],
            'PHP': ['Programming Language', 'Backend'],
            'ASP.NET': ['Web Framework', 'Backend', '.NET'],
        }

        return categories_map.get(tech_name, ['Unknown'])
