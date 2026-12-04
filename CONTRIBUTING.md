# Contributing to Quantum

Thank you for interest in contributing to Quantum! This document provides guidelines for contributing.

## Development Setup

### Prerequisites
- Python 3.12+
- Git
- Docker (optional, for containerized testing)

### Local Development

1. **Clone the repository:**
```bash
git clone https://github.com/dropeo/Quantum.git
cd Quantum
```

2. **Create a virtual environment:**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies:**
```bash
pip install -r requirements-dev.txt
```

4. **Verify setup:**
```bash
pytest --cov=src/quantum  # Should see 72 tests passing, 80%+ coverage
ruff check .              # Should show no warnings
```

## Development Workflow

### 1. Create a Branch
```bash
git checkout -b feature/your-feature-name
```

Branch naming convention:
- `feature/`: New features or enhancements
- `fix/`: Bug fixes
- `docs/`: Documentation updates
- `refactor/`: Code refactoring
- `test/`: Test additions or improvements

### 2. Code Changes

**Style Guide:**
- Follow PEP 8 (enforced by Ruff)
- Use type hints for all functions
- Maximum line length: 100 characters
- Document functions with docstrings

**Example:**
```python
def calculate_wape(actual: list[float], predicted: list[float]) -> float:
    """Calculate Weighted Absolute Percentage Error.
    
    Args:
        actual: Ground truth values
        predicted: Model predictions
        
    Returns:
        WAPE as percentage (0-100)
    """
    if not actual or not predicted:
        raise ValueError("Cannot calculate WAPE for empty sequences")
    
    return sum(abs(a - p) for a, p in zip(actual, predicted)) / sum(actual) * 100
```

### 3. Run Tests Locally

```bash
# All tests
pytest -v

# With coverage
pytest --cov=src/quantum --cov-report=html

# Specific test file
pytest tests/test_models.py -v

# Specific test
pytest tests/test_models.py::test_forecast_accuracy -v
```

### 4. Linting and Formatting

```bash
# Check for style issues
ruff check .

# Auto-fix formatting
ruff format .

# Check format without changing
ruff format --check .
```

### 5. Commit Message Convention

Write clear, descriptive commit messages:

```
<type>: <subject>

<body>

<footer>
```

**Types:**
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation
- `test`: Tests
- `refactor`: Code refactoring
- `perf`: Performance improvement
- `ci`: CI/CD changes
- `chore`: Maintenance

**Example:**
```
feat: Add customer lifetime value calculation

- Implement CLV calculation in segmentation module
- Add CLV to customer segment profiles
- Include CLV metrics in dashboard
- Add tests for CLV edge cases (new customers, single purchase)

Closes #42
```

### 6. Push and Create Pull Request

```bash
git push origin feature/your-feature-name
```

Then create a PR on GitHub with:
- Clear description of changes
- Reference any related issues (#42)
- Screenshots for UI changes
- Test results

## Code Review Process

Before merging, code will be reviewed for:
- **Functionality:** Does it work as intended?
- **Testing:** Are changes covered by tests?
- **Style:** Does it follow the guide above?
- **Documentation:** Are new features documented?
- **Performance:** No unnecessary slowdowns?

## Running the Full Pipeline

To test your changes in the full context:

```bash
# Generate data (if not present)
python -m quantum generate

# Run the entire pipeline
python -m quantum

# View dashboard
streamlit run app/main.py
```

Or with Docker:
```bash
docker compose up --build
```

## Common Development Tasks

### Add a New Data Quality Rule

1. Add rule function to `src/quantum/quality.py`
2. Register in `QUALITY_RULES` dictionary
3. Add test to `tests/test_clean.py`
4. Update `docs/ARCHITECTURE.md` with rule description

### Add a Dashboard View

1. Create new file in `app/views/my_view.py`
2. Import in `app/main.py` and add to router
3. Add tests to `tests/test_app.py`
4. Update README with screenshot

### Add ML Model

1. Create module in `src/quantum/ml/my_model.py`
2. Implement training, prediction, and evaluation
3. Add integration tests to `tests/test_models.py`
4. Add view in `app/views/` to display results

## Documentation

When adding features, please update:
- **Code:** Docstrings and comments
- **README.md:** Add feature to overview/features
- **ARCHITECTURE.md:** Update if affects system design
- **docs/adr/:** Add ADR if major architectural decision

## Testing Standards

- **Unit Tests:** Test individual functions in isolation
- **Integration Tests:** Test multiple components together
- **End-to-End:** Test full pipeline in CI

Target: 80%+ code coverage

```bash
# Check coverage
pytest --cov=src/quantum --cov-report=term-missing
```

## Questions?

- Check [ARCHITECTURE.md](docs/ARCHITECTURE.md) for system overview
- Review [ADRs](docs/adr/) for design decisions
- Open an issue for questions or suggestions

## License

By contributing, you agree your code will be licensed under the MIT License (see LICENSE file).
