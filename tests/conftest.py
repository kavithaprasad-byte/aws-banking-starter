"""
Pytest configuration and shared fixtures for the banking application tests.
"""
import pytest
import requests
import time
import os
import sys


@pytest.fixture(scope="session")
def ensure_services_running():
    """
    Session-scoped fixture to ensure services are running before any tests.
    This runs once at the beginning of the test session.
    """
    base_url = "http://localhost:8080"
    max_retries = 30
    retry_delay = 1
    
    print(f"\nWaiting for services to be ready at {base_url}...")
    
    for attempt in range(max_retries):
        try:
            # Check both services
            accounts_response = requests.get(f"{base_url}/accounts/healthz", timeout=5)
            payments_response = requests.get(f"{base_url}/payments/healthz", timeout=5)
            
            if accounts_response.status_code == 200 and payments_response.status_code == 200:
                print(f"✅ Services are ready after {attempt + 1} attempts")
                return True
                
        except requests.exceptions.RequestException as e:
            if attempt == 0:
                print(f"⏳ Services not ready yet, waiting... (attempt {attempt + 1}/{max_retries})")
            elif attempt % 5 == 0:  # Print every 5 attempts
                print(f"⏳ Still waiting... (attempt {attempt + 1}/{max_retries})")
        
        time.sleep(retry_delay)
    
    pytest.fail(f"❌ Services did not start within {max_retries * retry_delay} seconds")


@pytest.fixture
def unique_ref():
    """Generate a unique reference string for test data."""
    import time
    import threading
    thread_id = threading.current_thread().ident
    timestamp = int(time.time() * 1000000)  # microseconds for uniqueness
    return f"test-{thread_id}-{timestamp}"


@pytest.fixture
def sample_account_data(unique_ref):
    """Provide sample account data for tests."""
    return {
        "ref": f"account-{unique_ref}",
        "amount": 1000.50,
        "currency": "USD"
    }


@pytest.fixture
def sample_payment_data(unique_ref):
    """Provide sample payment data for tests."""
    return {
        "ref": f"payment-{unique_ref}",
        "amount": 250.75,
        "currency": "EUR"
    }


@pytest.fixture
def api_client():
    """Provide a configured API client for tests."""
    class APIClient:
        def __init__(self):
            self.base_url = "http://localhost:8080"
            self.session = requests.Session()
            self.session.headers.update({"Content-Type": "application/json"})
        
        def get(self, endpoint, **kwargs):
            return self.session.get(f"{self.base_url}{endpoint}", **kwargs)
        
        def post(self, endpoint, **kwargs):
            return self.session.post(f"{self.base_url}{endpoint}", **kwargs)
        
        def create_account(self, account_data):
            return self.post("/accounts/create", json=account_data)
        
        def create_payment(self, payment_data):
            return self.post("/payments/create", json=payment_data)
        
        def list_accounts(self, limit=25):
            return self.get(f"/accounts/items?limit={limit}")
        
        def list_payments(self, limit=25):
            return self.get(f"/payments/items?limit={limit}")
        
        def accounts_health(self):
            return self.get("/accounts/healthz")
        
        def payments_health(self):
            return self.get("/payments/healthz")
    
    return APIClient()


@pytest.fixture
def created_account(api_client, sample_account_data):
    """Create an account and return the response data."""
    response = api_client.create_account(sample_account_data)
    assert response.status_code == 200
    return response.json()


@pytest.fixture
def created_payment(api_client, sample_payment_data):
    """Create a payment and return the response data."""
    response = api_client.create_payment(sample_payment_data)
    assert response.status_code == 200
    return response.json()


@pytest.fixture(scope="session", autouse=True)
def setup_test_environment():
    """
    Session-scoped fixture that runs automatically to set up the test environment.
    """
    # Add services to Python path for unit tests
    current_dir = os.path.dirname(__file__)
    accounts_path = os.path.join(current_dir, '..', 'services', 'accounts')
    payments_path = os.path.join(current_dir, '..', 'services', 'payments')
    
    if accounts_path not in sys.path:
        sys.path.insert(0, accounts_path)
    if payments_path not in sys.path:
        sys.path.insert(0, payments_path)
    
    yield
    
    # Cleanup after all tests (if needed)
    pass


# Pytest configuration
def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line(
        "markers", "integration: mark test as integration test"
    )
    config.addinivalue_line(
        "markers", "unit: mark test as unit test"
    )
    config.addinivalue_line(
        "markers", "performance: mark test as performance test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )


def pytest_collection_modifyitems(config, items):
    """Automatically mark tests based on their location."""
    for item in items:
        # Mark tests based on filename
        if "test_integration" in item.nodeid:
            item.add_marker(pytest.mark.integration)
        elif "test_unit" in item.nodeid:
            item.add_marker(pytest.mark.unit)
        elif "test_performance" in item.nodeid:
            item.add_marker(pytest.mark.performance)
            item.add_marker(pytest.mark.slow)


# Custom pytest options
def pytest_addoption(parser):
    """Add custom command line options."""
    parser.addoption(
        "--run-slow",
        action="store_true",
        default=False,
        help="run slow tests"
    )
    parser.addoption(
        "--base-url",
        action="store",
        default="http://localhost:8080",
        help="base URL for the API (default: http://localhost:8080)"
    )


def pytest_runtest_setup(item):
    """Skip slow tests unless --run-slow is given."""
    if "slow" in item.keywords and not item.config.getoption("--run-slow"):
        pytest.skip("need --run-slow option to run")


# Fixtures for different test environments
@pytest.fixture(scope="session")
def base_url(request):
    """Get the base URL from command line or use default."""
    return request.config.getoption("--base-url")


@pytest.fixture
def test_database_cleanup():
    """
    Fixture to clean up test data after tests.
    Note: This is a placeholder - in a real application you might want
    to clean up test data or use a separate test database.
    """
    yield
    # Cleanup code would go here
    # For example, delete test records created during the test
    pass
