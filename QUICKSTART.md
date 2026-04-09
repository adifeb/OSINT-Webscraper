# Quick Start Guide

Get started with the OSINT Security Research Tool in 5 minutes.

## ⚠️ Before You Begin

**IMPORTANT**: This tool is for authorized security research only. Ensure you have:
- [ ] Written authorization from the target organization
- [ ] Understanding of applicable laws and regulations
- [ ] Documented scope of your research
- [ ] Approval from your organization (if applicable)

## Installation

### 1. Install Dependencies

```bash
# Navigate to the project directory
cd osint-scraper

# Install required packages
pip install -r requirements.txt
```

### 2. Verify Installation

```bash
# Check if the tool runs
python osint_scraper.py --help
```

You should see the help message with all available options.

## Basic Usage

### Example 1: Scrape a Website

```bash
python osint_scraper.py \
  --target "https://example.com" \
  --output example_report.json
```

**What happens:**
1. Tool displays legal warning
2. Asks for confirmation (type `yes`)
3. Checks robots.txt
4. Scrapes website with rate limiting
5. Saves results to `example_report.json`

### Example 2: GitHub Organization

```bash
python osint_scraper.py \
  --target "github" \
  --sources github \
  --output github_report.json
```

### Example 3: Custom Settings

```bash
python osint_scraper.py \
  --target "https://example.com" \
  --rate-limit 0.5 \
  --depth 2 \
  --max-urls 50 \
  --output-format markdown \
  --output report.md
```

## Understanding the Output

### JSON Output Structure

```json
{
  "target": "example.com",
  "scraped_at": "2025-01-11T14:00:00Z",
  "profile": {
    "basic_info": {
      "name": "Company Name",
      "website": "https://example.com",
      "description": "..."
    },
    "technologies": [
      {
        "name": "React",
        "confidence": 0.95,
        "source": "html_analysis",
        "categories": ["JavaScript Framework"]
      }
    ],
    "contacts": [...],
    "people": [...],
    "social_presence": {...}
  },
  "metadata": {
    "total_urls_crawled": 25,
    "scraping_duration_seconds": 45.2,
    "data_points_collected": 150
  }
}
```

## Common Options

| Option | Description | Example |
|--------|-------------|---------|
| `--target` | Target to scrape (required) | `--target "https://example.com"` |
| `--sources` | Data sources to use | `--sources website,github` |
| `--output` | Output file path | `--output report.json` |
| `--output-format` | Format (json/csv/markdown) | `--output-format markdown` |
| `--rate-limit` | Requests per second | `--rate-limit 0.5` |
| `--depth` | Crawl depth | `--depth 2` |
| `--max-urls` | Max URLs to crawl | `--max-urls 50` |

## Tips for Effective Scraping

### 1. Start Slow
```bash
# Use slower rate for initial testing
python osint_scraper.py --target "URL" --rate-limit 0.5
```

### 2. Limit Scope
```bash
# Crawl fewer URLs initially
python osint_scraper.py --target "URL" --max-urls 20 --depth 2
```

### 3. Check Logs
```bash
# Monitor the log file
tail -f osint_scraper.log
```

### 4. Use Markdown for Reports
```bash
# Generate human-readable report
python osint_scraper.py --target "URL" --output-format markdown
```

## Troubleshooting

### Problem: "Robots.txt disallows scraping"

**Solution**: This is by design. The target does not allow scraping. Respect this decision.

### Problem: "Rate limited"

**Solution**: Decrease rate limit:
```bash
python osint_scraper.py --target "URL" --rate-limit 0.5
```

### Problem: "GitHub rate limit exceeded"

**Solution**: Use a GitHub token:
```bash
# Set environment variable
export GITHUB_TOKEN="your_token"

# Or use command line
python osint_scraper.py --target "org" --sources github --github-token "your_token"
```

### Problem: "Timeout errors"

**Solution**: Increase timeout:
```bash
python osint_scraper.py --target "URL" --timeout 30
```

## Next Steps

1. **Read the full documentation**: See `README.md` for comprehensive guide
2. **Review ethical guidelines**: See `CONTRIBUTING.md`
3. **Run examples**: Check `examples/example_usage.py`
4. **Customize configuration**: Edit `config.py` for defaults

## Getting Help

- Check logs: `osint_scraper.log`
- Read documentation: `README.md`
- Review examples: `examples/`
- Open an issue: [GitHub Issues]

## Safety Checklist

Before each scraping session:

- [ ] I have written authorization
- [ ] Target allows scraping (robots.txt)
- [ ] Rate limiting is appropriate
- [ ] I'm only collecting public data
- [ ] Logging is enabled
- [ ] I understand my legal obligations

## Example Workflow

### Penetration Testing Engagement

```bash
# 1. Reconnaissance phase - Website
python osint_scraper.py \
  --target "https://target-company.com" \
  --sources website \
  --output recon_website.json

# 2. Technology stack - GitHub
python osint_scraper.py \
  --target "target-company-org" \
  --sources github \
  --github-token "YOUR_TOKEN" \
  --output recon_github.json

# 3. Generate markdown report for documentation
python osint_scraper.py \
  --target "https://target-company.com" \
  --sources website,github \
  --output-format markdown \
  --output pentest_recon_report.md
```

### Threat Intelligence Gathering

```bash
# Monitor public repositories
python osint_scraper.py \
  --target "suspicious-org" \
  --sources github \
  --output threat_intel.json \
  --verbose
```

## Remember

- **Authorization First**: Never scrape without permission
- **Respect Robots.txt**: Non-negotiable
- **Rate Limit**: Be courteous to target servers
- **Log Everything**: Maintain audit trail
- **Public Only**: No authentication bypass

Happy (ethical) scraping! 🔍
