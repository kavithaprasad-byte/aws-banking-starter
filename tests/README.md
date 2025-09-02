# Banking Application Test Suite

This directory contains comprehensive tests for the banking application, including unit tests, integration tests, and performance tests.

## Test Structure

```
tests/
├── conftest.py              # Pytest configuration and shared fixtures
├── requirements.txt         # Test dependencies
├── test_integration.py      # Integration tests (full stack)
├── test_unit.py            # Unit tests (isolated components)
├── test_performance.py     # Performance and load tests
└── README.md               # This file
```

## Prerequisites

1. **Docker Compose services must be running:**
   ```bash
   docker compose up --build
   ```

2. **Install test dependencies:**
   ```bash
   # Create and activate virtual environment
   python3 -m venv .venv
   source .venv/bin/activate
   
   # Install test requirements
   pip install -r tests/requirements.txt
   ```

## Running Tests

### Run All Tests
```bash
pytest tests/
```

### Run Specific Test Types
```bash
# Unit tests only (fast, use mocks)
pytest tests/test_unit.py

# Integration tests only (require running services)
pytest tests/test_integration.py

# Performance tests only (slow)
pytest tests/test_performance.py --run-slow
```

### Run Tests by Markers
```bash
# Run only integration tests
pytest -m integration

# Run only unit tests
pytest -m unit

# Run performance tests (requires --run-slow flag)
pytest -m performance --run-slow

# Skip slow tests
pytest -m "not slow"
```

### Verbose Output
```bash
# Show detailed output
pytest -v tests/

# Show print statements
pytest -s tests/

# Both verbose and show prints
pytest -vs tests/
```

## Test Categories

### 1. Integration Tests (`test_integration.py`)
- **Purpose**: Test the complete application stack through the API gateway
- **Requirements**: Running Docker Compose services
- **Coverage**:
  - Health check endpoints
  - Account creation and listing
  - Payment creation and listing
  - Error handling (duplicates, validation)
  - API contract validation

### 2. Unit Tests (`test_unit.py`)
- **Purpose**: Test individual components in isolation using mocks
- **Requirements**: None (uses mocks)
- **Coverage**:
  - Service endpoints with mocked database
  - Input validation
  - Error handling
  - Database connection configuration
  - Business logic

### 3. Performance Tests (`test_performance.py`)
- **Purpose**: Test response times and concurrent request handling
- **Requirements**: Running Docker Compose services
- **Coverage**:
  - Response time benchmarks
  - Concurrent request handling
  - Mixed workload performance
  - Error response performance
  - Scalability with different data sizes

## Test Configuration

### Custom Pytest Options
```bash
# Use different base URL
pytest --base-url=http://localhost:9090 tests/

# Run slow tests (performance tests)
pytest --run-slow tests/
```

### Environment Variables
The tests respect the same environment variables as the application:
- `DB__HOST`, `DB__PORT`, `DB__USER`, `DB__PASSWORD`, `DB__NAME`

## Test Data Management

- Tests use unique references with timestamps to avoid conflicts
- Integration tests create real data in the database
- Unit tests use mocks and don't touch the database
- Test fixtures provide reusable test data

## Fixtures Available

- `ensure_services_running`: Waits for services to be ready
- `unique_ref`: Generates unique reference strings
- `sample_account_data`: Provides sample account data
- `sample_payment_data`: Provides sample payment data
- `api_client`: Configured HTTP client for API calls
- `created_account`: Creates an account and returns the data
- `created_payment`: Creates a payment and returns the data

## Expected Test Results

### Unit Tests
- Should run quickly (< 10 seconds total)
- All tests should pass regardless of external services
- Tests database connection configuration
- Tests input validation and error handling

### Integration Tests
- Require running services
- Test real API endpoints
- Verify database interactions
- Test error scenarios (duplicates, validation)

### Performance Tests
- Test response times (health checks < 500ms, creates < 2s)
- Test concurrent request handling
- Test mixed workloads
- Verify scalability characteristics

## Troubleshooting

### Services Not Ready
If tests fail with connection errors:
```bash
# Check if services are running
docker compose ps

# Check service logs
docker compose logs

# Restart services
docker compose down && docker compose up --build
```

### Import Errors in Unit Tests
If unit tests fail with import errors:
```bash
# Make sure you're in the project root directory
pwd  # Should show .../aws-banking-starter

# Run tests from project root
pytest tests/test_unit.py
```

### Performance Test Failures
Performance tests may fail on slower systems:
- Adjust timeout values in `test_performance.py`
- Use `--run-slow` flag for performance tests
- Consider system load when running performance tests

## Adding New Tests

1. **Integration Tests**: Add to `test_integration.py` for new API endpoints
2. **Unit Tests**: Add to `test_unit.py` for new business logic
3. **Performance Tests**: Add to `test_performance.py` for performance-critical features

Follow the existing patterns and use the provided fixtures for consistency.
