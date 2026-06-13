# Contributing to Logic Deconstruction Engine

Thank you for considering contributing! We welcome contributions of all kinds: bug fixes, new fallacy patterns, documentation improvements, and feature suggestions.

## How to Contribute

### 1. Reporting Issues

- Check existing issues before creating a new one
- Include a clear description of the problem
- For false positive/negative reports: include the input text and expected behavior

### 2. Adding New Fallacy Patterns

The engine uses regex-based pattern matching. To add a new fallacy:

1. Add the entry to `FALLACY_REGISTRY` in `src/logic_deconstruction/engine.py`
2. Add a counter-example to `COUNTER_EXAMPLES`
3. Add reconstruction suggestions to `RECONSTRUCTIONS`
4. Add a test case to the `test_cases` list in the `__main__` block
5. Run the test suite: `python src/logic_deconstruction/engine.py`

### 3. Code Style

- Pure Python stdlib only (no external dependencies)
- Follow PEP 8
- Include both Chinese and English pattern support
- Document each fallacy with `name`, `name_en`, `description`, `severity`, and `source`

### 4. Pull Request Process

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-fallacy`)
3. Add your changes
4. Run the built-in test suite
5. Update documentation if needed
6. Submit a pull request

## Development Setup

```bash
git clone https://github.com/eluckydog/logic-deconstruction.git
cd logic-deconstruction
python -m pip install -e .
python src/logic_deconstruction/engine.py  # Verify test suite passes
```

## Code of Conduct

Be respectful and constructive. We're building tools for better thinking — let's practice what we preach.
