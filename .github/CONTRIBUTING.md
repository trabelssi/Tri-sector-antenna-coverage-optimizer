# Contributing to Tri-Sector Antenna Coverage Optimizer

Thank you for your interest in contributing! We welcome improvements, bug reports, and feature suggestions.

## Code of Conduct

Be respectful, professional, and constructive in all interactions. Discrimination and harassment are not tolerated.

## How to Report Bugs

Found a bug? Please open an issue with:

1. **Clear title** describing the bug
2. **Steps to reproduce** the problem
3. **Expected vs actual behavior**
4. **Environment** (Python version, OS, etc.)
5. **Stack trace** if applicable

**Example:**
```
Title: Haversine calculation incorrect for antipodal points

Steps:
1. Run analyzer with two towers at opposite ends of Earth
2. Calculate distance between antipodal points

Expected: ~20,000 km
Actual: ~10,500 km

Environment: Python 3.9 on Windows 10
```

## Suggesting Enhancements

Have an idea? Open an issue describing:

1. **Use case** - What problem does it solve?
2. **Proposed solution** - How should it work?
3. **Alternatives considered** - Are there other approaches?

## Getting Started with Development

### 1. Fork and Clone

```bash
git clone https://github.com/trabelssi/tri-sector-antenna-coverage-optimizer.git
cd tri-sector-antenna-coverage-optimizer
```

### 2. Set Up Environment

```bash
# Create virtual environment
python -m venv venv

# Activate it
# On Windows:
venv\Scripts\activate
# On Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Create a Branch

```bash
git checkout -b feature/your-feature-name
# or
git checkout -b fix/bug-description
```

## Development Guidelines

### Code Style

- **PEP 8** compliant
- **4 spaces** for indentation
- **Docstrings** for all functions/classes
- **Type hints** where applicable

### Documentation

- Add docstrings in Google style
- Update README if adding features
- Comment complex logic
- Add examples in docstrings

### Testing

- Test your changes thoroughly
- Include edge cases
- Verify with sample data provided

### Commit Messages

Keep messages clear and descriptive:

```
✓ Good:
- "Add terrain elevation to distance calculation"
- "Fix haversine formula for points near poles"
- "Improve performance of DataFrame filtering by 40%"

✗ Avoid:
- "Fix stuff"
- "Update"
- "wip"
```

## Submitting Changes

### Pull Request Process

1. **Update** your branch with latest main
   ```bash
   git fetch origin
   git rebase origin/main
   ```

2. **Push** your changes
   ```bash
   git push origin feature/your-feature-name
   ```

3. **Create Pull Request** with:
   - Clear title and description
   - Link to related issues (#123)
   - Summary of changes
   - Before/after behavior

4. **Address feedback** from reviewers

5. **Merge** once approved

### PR Template

```markdown
## Description
Brief description of changes

## Related Issues
Fixes #123
Related to #456

## Changes Made
- Change 1
- Change 2
- Change 3

## Testing
- [x] Tested with sample data
- [x] Edge cases verified
- [x] No regression issues

## Screenshots (if applicable)
Before/after or new features
```

## Areas for Contribution

### High Priority
- 🐛 Bug fixes
- 📊 Performance optimization
- 📚 Documentation improvements
- 🧪 Test coverage

### Medium Priority
- ✨ UI/UX enhancements
- 🔍 Data validation improvements
- 📈 Logging/debugging features

### Future Features
- 🗺️ Map visualization
- 🌐 Web interface
- 🤖 ML-based optimization
- 📊 Advanced analytics

## File Structure

```
tri-sector-antenna/
├── haversine.py              ← Pure distance calculation
├── coverage_analyzer.py       ← Core analysis logic
├── main.py                   ← User interface
├── requirements.txt          ← Dependencies
├── README.md                 ← Project overview
├── docs/
│   └── report.md            ← Technical documentation
├── data/
│   └── README.md            ← Data format spec
└── .github/
    └── CONTRIBUTING.md      ← This file
```

## Code Review Checklist

When reviewing code, check:

- [ ] Code follows PEP 8 style
- [ ] Docstrings are present and clear
- [ ] No hardcoded paths or credentials
- [ ] Error handling is appropriate
- [ ] Performance is acceptable
- [ ] Tests pass
- [ ] Documentation is updated
- [ ] No unused imports

## Common Issues

### "My pull request is outdated"
```bash
git fetch origin
git rebase origin/main
git push -f origin your-branch
```

### "How do I test my changes?"
```bash
# Use sample data from data/README.md
python main.py --data sample_data.xlsx

# Or interactively:
python main.py --data sample_data.xlsx
# Then follow prompts
```

### "Where should I add a new feature?"

- **Distance calculation** → `haversine.py`
- **Analysis logic** → `coverage_analyzer.py`
- **User interaction** → `main.py`
- **Documentation** → `docs/report.md` or `README.md`

## Questions?

- Check existing issues and pull requests
- Read the technical report in `docs/report.md`
- Open a discussion issue for general questions

## License

By contributing, you agree your code will be licensed under the MIT License.

---

**Thank you for contributing to make this project better!** 🚀
