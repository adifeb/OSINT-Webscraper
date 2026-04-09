# Contributing to OSINT Security Research Tool

Thank you for your interest in contributing to this ethical security research tool. This document provides guidelines for contributing while maintaining the tool's ethical standards.

## Code of Conduct

### Ethical Requirements

All contributors must:

1. **Respect Authorization**: Never add features that bypass authorization requirements
2. **Maintain Ethics**: All contributions must maintain ethical scraping practices
3. **Follow Laws**: Ensure compliance with applicable laws (GDPR, CCPA, CFAA, etc.)
4. **No Weaponization**: Do not add features designed for malicious use
5. **Privacy First**: Respect privacy and data protection principles

### Unacceptable Contributions

The following will NOT be accepted:

- Features that bypass robots.txt
- Authentication bypass mechanisms
- CAPTCHA circumvention
- Rate limit bypass techniques
- Personal data collection without consent
- Stealth/evasion features designed to hide scraping activity
- Features for automated account creation or spam

## Development Guidelines

### Setting Up Development Environment

```bash
# Clone the repository
git clone <repository-url>
cd osint-scraper

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies (including dev dependencies)
pip install -r requirements.txt
pip install pytest pytest-cov black flake8

# Run tests
pytest tests/
```

### Code Style

- Follow PEP 8 style guidelines
- Use type hints where appropriate
- Write docstrings for all public functions and classes
- Keep functions focused and single-purpose
- Maximum line length: 100 characters

```bash
# Format code with black
black .

# Check style with flake8
flake8 --max-line-length=100 .
```

### Testing

All new features must include tests:

```bash
# Run all tests
pytest tests/

# Run with coverage
pytest --cov=. tests/

# Run specific test file
pytest tests/test_validators.py
```

### Documentation

- Update README.md for user-facing changes
- Add docstrings to all new functions/classes
- Include examples for new features
- Document ethical considerations

## Types of Contributions

### Welcome Contributions

We welcome:

- Bug fixes
- Performance improvements
- Additional data sources (with proper authorization checks)
- Enhanced technology detection signatures
- Better error handling
- Improved logging and audit trails
- Privacy enhancements
- Compliance improvements (GDPR, CCPA, etc.)
- Documentation improvements
- Test coverage improvements

### Feature Requests

When proposing new features:

1. Open an issue first to discuss
2. Explain the ethical use case
3. Describe how it maintains security/privacy
4. Provide examples of authorized use

## Pull Request Process

1. **Fork and Branch**: Create a feature branch from `main`
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Develop**: Implement your changes following the guidelines

3. **Test**: Ensure all tests pass and add new tests
   ```bash
   pytest tests/
   ```

4. **Commit**: Use clear, descriptive commit messages
   ```bash
   git commit -m "Add: Feature description"
   ```

5. **Push**: Push to your fork
   ```bash
   git push origin feature/your-feature-name
   ```

6. **Pull Request**: Open a PR with:
   - Clear description of changes
   - Explanation of ethical considerations
   - Test results
   - Documentation updates

7. **Review**: Address reviewer feedback

## Ethical Review Checklist

Before submitting, verify:

- [ ] Feature requires proper authorization
- [ ] Respects robots.txt
- [ ] Includes rate limiting
- [ ] Logs activities for audit
- [ ] Doesn't bypass security controls
- [ ] Complies with privacy laws
- [ ] Includes appropriate warnings
- [ ] Has user confirmation where needed
- [ ] Documentation explains ethical use
- [ ] Tests verify ethical behavior

## Security Vulnerabilities

If you discover a security vulnerability:

1. **DO NOT** open a public issue
2. Email security concerns privately to [security email]
3. Include:
   - Description of vulnerability
   - Steps to reproduce
   - Potential impact
   - Suggested fix (if available)

## Questions?

- Open an issue for questions
- Tag with `question` label
- Be respectful and professional

## License

By contributing, you agree that your contributions will be licensed under the same license as the project.

## Recognition

Contributors will be recognized in:
- CONTRIBUTORS.md file
- Release notes
- Project documentation

Thank you for helping maintain an ethical security research tool!
