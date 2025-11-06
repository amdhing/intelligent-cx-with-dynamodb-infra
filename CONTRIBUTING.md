# Contributing

## Setup

```bash
git clone <repo-url>
cd intelligent-cx-ddb-infrastructure
pip install -r requirements.txt -r requirements-dev.txt
pre-commit install
cp .env.example .env  # Edit with your AWS details
```

## Development

```bash
# Format and lint
black . && isort . && flake8 .

# Test CDK
cdk synth

# Test scripts
python scripts/ingest_user_profiles.py --dry-run
```

## Pull Requests

1. Create feature branch: `git checkout -b feature-name`
2. Make changes and run: `black . && isort . && flake8 . && cdk synth`
3. Commit: `git commit -m "feat: description"`
4. Push and create PR

## Code Style

- 88 character line length
- Use conventional commits (`feat:`, `fix:`, `docs:`)
- Add docstrings to new functions

## 🐛 Bug Reports

When reporting bugs, please include:
- Python version
- AWS CDK version
- Steps to reproduce
- Expected vs actual behavior
- Error messages and stack traces
- Environment details (.env configuration, AWS region, etc.)

## 💡 Feature Requests

For feature requests:
- Describe the use case and problem you're solving
- Provide examples of how the feature would be used
- Consider backward compatibility
- Discuss potential implementation approaches

## 🔒 Security

- Never commit AWS credentials or sensitive information
- Use environment variables for configuration
- Follow AWS security best practices
- Report security vulnerabilities privately

## 📚 Resources

- [AWS CDK Documentation](https://docs.aws.amazon.com/cdk/)
- [Python Type Hints](https://docs.python.org/3/library/typing.html)
- [Black Code Formatter](https://black.readthedocs.io/)
- [isort Import Sorter](https://pycqa.github.io/isort/)
- [flake8 Linter](https://flake8.pycqa.org/)

## 🤝 Community

- Be respectful and inclusive
- Help others learn and grow
- Share knowledge and best practices
- Provide constructive feedback

Thank you for contributing to making this project better! 🎉