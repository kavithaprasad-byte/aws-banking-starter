"""
Unit tests for the banking application services.
Tests individual components in isolation using mocks.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
import sys
import os

# Add the services directory to the path so we can import the modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'services', 'accounts'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'services', 'payments'))

from fastapi.testclient import TestClient


class TestAccountsService:
    """Unit tests for the accounts service."""
    
    @patch('main.db_conn')
    def test_health_endpoint(self, mock_db_conn):
        """Test the health check endpoint."""
        # Import here to avoid database connection during import
        import main as accounts_main
        
        client = TestClient(accounts_main.app)
        response = client.get("/healthz")
        
        assert response.status_code == 200
        assert response.json() == {"status": "ok", "service": "accounts"}
    
    @patch('main.db_conn')
    def test_create_account_success(self, mock_db_conn):
        """Test successful account creation."""
        import main as accounts_main
        
        # Mock database connection and cursor
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_db_conn.return_value.__enter__.return_value = mock_conn
        
        # Mock the database response
        mock_cursor.fetchone.return_value = {
            'id': 1,
            'ref': 'test-account-123',
            'created_at': '2025-09-01T12:00:00Z'
        }
        
        client = TestClient(accounts_main.app)
        response = client.post("/create", json={
            "ref": "test-account-123",
            "amount": 1000.50,
            "currency": "USD"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == 1
        assert data["ref"] == "test-account-123"
        assert "created_at" in data
        
        # Verify database was called correctly
        mock_cursor.execute.assert_called_once()
        mock_conn.commit.assert_called_once()
    
    @patch('main.db_conn')
    def test_create_account_duplicate_ref(self, mock_db_conn):
        """Test account creation with duplicate ref."""
        import main as accounts_main
        import psycopg2.errors
        
        # Mock database connection to raise UniqueViolation
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_db_conn.return_value.__enter__.return_value = mock_conn
        
        mock_cursor.execute.side_effect = psycopg2.errors.UniqueViolation("duplicate key")
        
        client = TestClient(accounts_main.app)
        response = client.post("/create", json={
            "ref": "duplicate-ref",
            "amount": 500.00,
            "currency": "EUR"
        })
        
        assert response.status_code == 409
        assert "Duplicate ref" in response.json()["detail"]
    
    @patch('main.db_conn')
    def test_list_accounts(self, mock_db_conn):
        """Test listing accounts."""
        import main as accounts_main
        
        # Mock database connection and cursor
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_db_conn.return_value.__enter__.return_value = mock_conn
        
        # Mock the database response
        mock_cursor.fetchall.return_value = [
            {'id': 1, 'ref': 'account-1', 'created_at': '2025-09-01T12:00:00Z'},
            {'id': 2, 'ref': 'account-2', 'created_at': '2025-09-01T12:01:00Z'}
        ]
        
        client = TestClient(accounts_main.app)
        response = client.get("/items")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert data[0]["ref"] == "account-1"
        assert data[1]["ref"] == "account-2"
        
        # Verify correct SQL query with default limit
        mock_cursor.execute.assert_called_with(
            "SELECT id, ref, created_at FROM accounts_items ORDER BY id DESC LIMIT %s",
            (25,)
        )
    
    @patch('main.db_conn')
    def test_list_accounts_with_custom_limit(self, mock_db_conn):
        """Test listing accounts with custom limit."""
        import main as accounts_main
        
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_db_conn.return_value.__enter__.return_value = mock_conn
        mock_cursor.fetchall.return_value = []
        
        client = TestClient(accounts_main.app)
        response = client.get("/items?limit=10")
        
        assert response.status_code == 200
        
        # Verify correct SQL query with custom limit
        mock_cursor.execute.assert_called_with(
            "SELECT id, ref, created_at FROM accounts_items ORDER BY id DESC LIMIT %s",
            (10,)
        )
    
    def test_create_account_validation(self):
        """Test input validation for account creation."""
        import main as accounts_main
        
        client = TestClient(accounts_main.app)
        
        # Test missing required field
        response = client.post("/create", json={
            "amount": 100.00,
            "currency": "USD"
            # Missing 'ref' field
        })
        assert response.status_code == 422
        
        # Test invalid data types
        response = client.post("/create", json={
            "ref": "test-account",
            "amount": "not-a-number",  # Should be float
            "currency": "USD"
        })
        assert response.status_code == 422


class TestPaymentsService:
    """Unit tests for the payments service."""
    
    @patch('main.db_conn')
    def test_health_endpoint(self, mock_db_conn):
        """Test the health check endpoint."""
        # Import here to avoid database connection during import
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'services', 'payments'))
        import main as payments_main
        
        client = TestClient(payments_main.app)
        response = client.get("/healthz")
        
        assert response.status_code == 200
        assert response.json() == {"status": "ok", "service": "payments"}
    
    @patch('main.db_conn')
    def test_create_payment_success(self, mock_db_conn):
        """Test successful payment creation."""
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'services', 'payments'))
        import main as payments_main
        
        # Mock database connection and cursor
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_db_conn.return_value.__enter__.return_value = mock_conn
        
        # Mock the database response
        mock_cursor.fetchone.return_value = {
            'id': 1,
            'ref': 'test-payment-456',
            'created_at': '2025-09-01T12:00:00Z'
        }
        
        client = TestClient(payments_main.app)
        response = client.post("/create", json={
            "ref": "test-payment-456",
            "amount": 250.75,
            "currency": "GBP"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == 1
        assert data["ref"] == "test-payment-456"
        assert "created_at" in data
        
        # Verify database was called correctly
        mock_cursor.execute.assert_called_once()
        mock_conn.commit.assert_called_once()
    
    @patch('main.db_conn')
    def test_list_payments(self, mock_db_conn):
        """Test listing payments."""
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'services', 'payments'))
        import main as payments_main
        
        # Mock database connection and cursor
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_db_conn.return_value.__enter__.return_value = mock_conn
        
        # Mock the database response
        mock_cursor.fetchall.return_value = [
            {'id': 1, 'ref': 'payment-1', 'created_at': '2025-09-01T12:00:00Z'},
            {'id': 2, 'ref': 'payment-2', 'created_at': '2025-09-01T12:01:00Z'}
        ]
        
        client = TestClient(payments_main.app)
        response = client.get("/items")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert data[0]["ref"] == "payment-1"
        assert data[1]["ref"] == "payment-2"
        
        # Verify correct SQL query
        mock_cursor.execute.assert_called_with(
            "SELECT id, ref, created_at FROM payments_items ORDER BY id DESC LIMIT %s",
            (25,)
        )


class TestDatabaseHelpers:
    """Test database helper functions."""
    
    @patch.dict(os.environ, {
        'DB__HOST': 'test-host',
        'DB__PORT': '5433',
        'DB__USER': 'test-user',
        'DB__PASSWORD': 'test-pass',
        'DB__NAME': 'test-db'
    })
    @patch('psycopg2.connect')
    def test_db_conn_with_env_vars(self, mock_connect):
        """Test database connection uses environment variables."""
        import main as accounts_main
        
        accounts_main.db_conn()
        
        mock_connect.assert_called_once_with(
            host='test-host',
            port=5433,
            user='test-user',
            password='test-pass',
            dbname='test-db'
        )
    
    @patch('psycopg2.connect')
    def test_db_conn_with_defaults(self, mock_connect):
        """Test database connection uses defaults when env vars not set."""
        # Clear any existing environment variables
        env_vars = ['DB__HOST', 'DB__PORT', 'DB__USER', 'DB__PASSWORD', 'DB__NAME']
        original_values = {}
        for var in env_vars:
            original_values[var] = os.environ.get(var)
            if var in os.environ:
                del os.environ[var]
        
        try:
            import main as accounts_main
            accounts_main.db_conn()
            
            mock_connect.assert_called_once_with(
                host='localhost',
                port=5432,
                user='bank',
                password='bankpw',
                dbname='bankdb'
            )
        finally:
            # Restore original environment variables
            for var, value in original_values.items():
                if value is not None:
                    os.environ[var] = value
