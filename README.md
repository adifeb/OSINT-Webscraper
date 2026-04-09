# OSINT Security Research Tool

An ethical web scraping tool for authorized Open Source Intelligence (OSINT) gathering during security research and penetration testing engagements.

## ⚠️ Legal and Ethical Notice

**THIS TOOL IS FOR AUTHORIZED USE ONLY**

This tool is designed exclusively for:
- Authorized penetration testing engagements with written permission
- Security research within your own organization
- Threat intelligence gathering from public sources
- Due diligence investigations with proper authorization

**UNAUTHORIZED USE IS ILLEGAL AND UNETHICAL**

By using this tool, you acknowledge that:
1. ✓ You have explicit authorization to conduct reconnaissance on the target
2. ✓ You will only collect publicly available information
3. ✓ You will respect robots.txt without exception
4. ✓ You will use appropriate rate limiting
5. ✓ You will NOT attempt to bypass authentication or security controls
6. ✓ You will comply with all applicable laws (GDPR, CCPA, CFAA, etc.)
7. ✓ You will maintain detailed logs for audit purposes

## Features

### Ethical Framework
- **Robots.txt Enforcement**: Strictly respects robots.txt - no exceptions
- **Rate Limiting**: Adaptive rate limiting to avoid overwhelming targets
- **User Confirmation**: Requires explicit authorization confirmation
- **Activity Logging**: Comprehensive logging of all activities for audit
- **No Authentication Bypass**: Never attempts to bypass security controls
- **Privacy Compliant**: Designed with GDPR/CCPA compliance in mind

### Data Collection

**Website Scraping:**
- Company information (name, description, locations)
- Contact information (emails, phone numbers, addresses)
- Technology stack detection (frameworks, libraries, servers)
- Social media presence
- Team/leadership information

**GitHub Integration:**
- Organization information
- Public repositories and technologies used
- Programming languages and frameworks
- Public member profiles (organization members only)

**Technology Detection:**
- JavaScript frameworks (React, Vue, Angular, etc.)
- Backend frameworks (Django, Flask, Express, etc.)
- Content Management Systems (WordPress, Drupal, etc.)
- CSS frameworks (Bootstrap, Tailwind, etc.)
- Web servers and cloud platforms
- Analytics and tracking tools

### Output Formats
- **JSON**: Structured data with full details
- **Markdown**: Human-readable reports
- **CSV**: Tabular data for analysis

## Installation

### Requirements
- Python 3.8 or higher
- pip package manager

### Setup

```bash
# Clone the repository
git clone https://github.com/YOUR-USERNAME/osint-scraper.git
cd osint-scraper

# Install dependencies
pip install -r requirements.txt

# (Optional) For JavaScript rendering support
pip install selenium playwright
```

## Usage

### Basic Usage

```bash
# Scrape a company website
python osint_scraper.py --target "https://example.com"

# Scrape with specific output format
python osint_scraper.py --target "https://example.com" --output-format markdown

# Scrape GitHub organization
python osint_scraper.py --target "example-org" --sources github
```

### Advanced Usage

```bash
# Multiple sources with custom settings
python osint_scraper.py \
  --target "Example Corp" \
  --sources website,github \
  --rate-limit 0.5 \
  --depth 3 \
  --max-urls 50 \
  --output example_corp.json

# Use GitHub token for higher rate limits
python osint_scraper.py \
  --target "example-org" \
  --sources github \
  --github-token "your_github_token" \
  --output github_intel.json

# Custom user agent and proxy
python osint_scraper.py \
  --target "https://example.com" \
  --user-agent "Security-Research-Bot/1.0" \
  --proxy "http://proxy:8080" \
  --output report.json
```

### Command-Line Options

| Option | Description | Default |
|--------|-------------|---------|
| `--target` | Target URL, domain, or organization (required) | - |
| `--sources` | Comma-separated list: website,github,linkedin,twitter | website |
| `--output` | Output file path | osint_report.json |
| `--output-format` | Output format: json, csv, markdown | json |
| `--rate-limit` | Requests per second | 1.0 |
| `--depth` | Maximum crawl depth | 3 |
| `--max-urls` | Maximum URLs to crawl | 100 |
| `--timeout` | Request timeout (seconds) | 10 |
| `--user-agent` | Custom user agent string | OSINT-Security-Research-Tool/1.0 |
| `--github-token` | GitHub API token (optional) | - |
| `--no-confirm` | Skip confirmation prompt | false |
| `--verbose` | Enable verbose logging | false |
| `--proxy` | Proxy URL | - |

## Configuration

### Environment Variables

```bash
# GitHub token for API access
export GITHUB_TOKEN="your_github_token"
```

### Configuration File

You can modify `config.py` to set default values:

```python
DEFAULT_CONFIG = ScraperConfig(
    target="",
    rate_limit=1.0,  # Requests per second
    crawl_depth=3,
    max_urls=100,
    # ... other settings
)
```

## Output Examples

### JSON Output

```json
{
  "target": "Example Corp",
  "scraped_at": "2025-01-11T14:00:00Z",
  "profile": {
    "basic_info": {
      "name": "Example Corp",
      "website": "https://example.com",
      "description": "A technology company...",
      "locations": ["San Francisco, CA"]
    },
    "technologies": [
      {
        "name": "React",
        "confidence": 0.95,
        "source": "html_analysis",
        "categories": ["JavaScript Framework", "Frontend"]
      }
    ],
    "contacts": [
      {
        "type": "email",
        "value": "info@example.com",
        "source": "website_contact_page",
        "confidence": 1.0
      }
    ]
  }
}
```

### Markdown Output

```markdown
# OSINT Report: Example Corp

**Generated:** 2025-01-11T14:00:00Z

## Basic Information
- **Name:** Example Corp
- **Website:** https://example.com
- **Description:** A technology company...

## Technologies Detected
- **React** (Confidence: 95%)
  - Categories: JavaScript Framework, Frontend
  - Source: html_analysis
```

## Architecture

```
osint-scraper/
├── config.py                 # Configuration management
├── osint_scraper.py          # Main CLI application
├── requirements.txt          # Dependencies
├── models/
│   └── company_profile.py    # Data models
├── scrapers/
│   ├── base_scraper.py       # Base class with ethical checks
│   ├── website_scraper.py    # Website scraping
│   └── github_scraper.py     # GitHub scraping
├── parsers/
│   ├── robots_parser.py      # Robots.txt enforcement
│   ├── html_parser.py        # HTML parsing
│   └── tech_detector.py      # Technology detection
└── utils/
    ├── rate_limiter.py       # Rate limiting
    ├── validators.py         # Data validation
    └── deduplicator.py       # Deduplication
```

## Ethical Guidelines

### DO:
✓ Obtain written authorization before scraping
✓ Respect robots.txt at all times
✓ Use appropriate rate limiting (default: 1 req/sec)
✓ Identify your tool in the User-Agent
✓ Only collect publicly available information
✓ Maintain detailed logs of all activities
✓ Comply with all applicable laws and regulations
✓ Stop immediately if asked by the target organization

### DON'T:
✗ Scrape without authorization
✗ Bypass authentication or security controls
✗ Ignore robots.txt directives
✗ Overwhelm target servers with requests
✗ Collect personal data without consent
✗ Attempt to access non-public information
✗ Use the tool for malicious purposes
✗ Continue after receiving a cease-and-desist

## Rate Limiting Best Practices

The tool implements adaptive rate limiting:

1. **Default Rate**: 1 request per second
2. **Crawl Delay**: Respects crawl-delay in robots.txt
3. **429 Handling**: Automatically backs off when rate limited
4. **Server Errors**: Reduces rate on 5xx errors
5. **Burst Protection**: Limits burst requests

Recommended rates:
- Small sites: 0.5-1 req/sec
- Medium sites: 1-2 req/sec
- Large sites: Check robots.txt for guidance

## Troubleshooting

### Robots.txt Blocked

```
Error: Robots.txt disallows scraping: https://example.com/admin
```

**Solution**: This is by design. The tool will not scrape disallowed paths.

### Rate Limited

```
Warning: Rate limited. Waiting 60 seconds
```

**Solution**: The tool handles this automatically. Consider using `--rate-limit 0.5` for slower scraping.

### GitHub Rate Limit

```
Warning: No GitHub token provided - API rate limits will be low (60 requests/hour)
```

**Solution**: Create a GitHub personal access token and use `--github-token` or set `GITHUB_TOKEN` environment variable.

### Network Timeout

```
Error: Timeout fetching https://example.com
```

**Solution**: Increase timeout with `--timeout 30` or check your network connection.

## Privacy and Compliance

### GDPR Compliance
- Only collects publicly available information
- No personal data collection without consent
- Data subjects can request deletion
- Maintains audit logs

### CCPA Compliance
- Transparent data collection practices
- Users can request data deletion
- No sale of personal information

### Data Retention
- Logs retained for audit purposes (default: 90 days)
- Report data stored as specified by user
- No automatic cloud upload

## Security Considerations

1. **Input Sanitization**: All scraped data is sanitized to prevent XSS
2. **No Credential Storage**: Never stores credentials, even if found
3. **HTTPS Preferred**: Warns when targets use HTTP
4. **Proxy Support**: Can use proxies for anonymity
5. **Audit Trail**: Comprehensive logging of all actions

## Contributing

This is an educational security research tool. Contributions should:
- Maintain ethical standards
- Enhance security features
- Improve compliance
- Add documentation

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

**IMPORTANT:** This license grants permission to use the software, but does NOT grant permission to conduct unauthorized security research or data collection. You are solely responsible for obtaining proper authorization and complying with all applicable laws.

## Disclaimer

This tool is provided for educational and authorized security research purposes only. The authors and contributors:

- Are not responsible for misuse of this tool
- Do not condone unauthorized access to systems
- Assume no liability for damages caused by use of this tool
- Encourage responsible disclosure and ethical security research

Always obtain proper authorization before conducting security research.

## Support

For issues, questions, or feature requests, please open an issue on the GitHub repository.

## Acknowledgments

- BeautifulSoup4 for HTML parsing
- Requests library for HTTP handling
- The security research community for ethical guidelines

---

**Remember: With great power comes great responsibility. Use this tool ethically and legally.**
