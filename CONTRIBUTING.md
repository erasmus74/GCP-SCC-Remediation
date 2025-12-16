# Contributing to SCC Processor

Thank you for your interest in contributing! This document provides guidelines for contributing to the project.

## Code of Conduct

Be respectful, inclusive, and professional in all interactions.

## Getting Started

1. Fork the repository
2. Clone your fork:
   ```bash
   git clone https://github.com/YOUR_USERNAME/scc-processor.git
   cd scc-processor
   ```

3. Set up development environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

4. Create a feature branch:
   ```bash
   git checkout -b feature/amazing-feature
   ```

## Development Guidelines

### Code Style

- Follow PEP 8 style guide
- Use type hints where appropriate
- Write docstrings for functions and classes
- Keep functions focused and small

### Testing

Before submitting:
```bash
# Test basic functionality
python setup_check.py
./scc pull-scc --max-results 5
./scc list
```

### Documentation

- Update README.md if adding features
- Add examples for new functionality
- Update PULL_METHODS.md if modifying pull logic
- Keep QUICKSTART.md current

## Pull Request Process

1. **Update tests** - Ensure your code works
2. **Update documentation** - Document new features
3. **Clean commits** - Use clear, descriptive commit messages
4. **One feature per PR** - Keep changes focused
5. **Reference issues** - Link to related issues

### Commit Messages

Use conventional commits format:
```
feat: add support for AWS Security Hub
fix: correct database schema migration
docs: update installation instructions
refactor: simplify LLM client code
```

## Areas for Contribution

### High Priority
- [ ] Docker containerization
- [ ] GitHub Actions CI/CD
- [ ] Unit tests
- [ ] Integration tests

### Features
- [ ] Web dashboard UI
- [ ] Export reports to PDF/HTML/Markdown
- [ ] Additional LLM providers (Anthropic, Cohere, etc.)
- [ ] Report templates and customization
- [ ] Automated remediation scripts

### Integrations
- [ ] Jira ticket creation
- [ ] GitHub Issues integration
- [ ] Slack/Teams notifications
- [ ] PagerDuty integration
- [ ] Webhook support

### Multi-Cloud
- [ ] AWS Security Hub support
- [ ] Azure Security Center support
- [ ] Multi-cloud unified interface

## Questions?

- Open an issue for bugs
- Use discussions for questions
- Check existing issues/PRs first

Thank you for contributing! 🎉
