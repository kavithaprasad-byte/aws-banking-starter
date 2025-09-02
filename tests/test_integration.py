"""
Integration tests for the banking application.
Tests the full application stack including database interactions.
"""
import pytest
import requests
import time
import json
from datetime import datetime


class TestBankingApplication:
    """Integration tests for the banking application via the gateway."""
    
    BASE_URL = "http://localhost:8080"
    
    @classmethod
    def setup_class(cls):
        """Wait for services to be ready before running tests."""
        max_retries = 30
        for i in range(max_retries):
            try:
                response = requests.get(f"{cls.BASE_URL}/accounts/healthz", timeout=5)
                if response.status_code == 200:
                    break
            except requests.exceptions.RequestException:
                pass
            time.sleep(1)
        else:
            pytest.fail("Services did not start within expected time")
    
    def test_accounts_health_check(self):
        """Test accounts service health endpoint."""
        response = requests.get(f"{self.BASE_URL}/accounts/healthz")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["service"] == "accounts"
    
    def test_payments_health_check(self):
        """Test payments service health endpoint."""
        response = requests.get(f"{self.BASE_URL}/payments/healthz")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["service"] == "payments"
    
    def test_create_account(self):
        """Test creating a new account."""
        account_data = {
            "ref": f"test-account-{int(time.time())}",
            "amount": 1000.50,
            "currency": "USD"
        }
        
        response = requests.post(
            f"{self.BASE_URL}/accounts/create",
            json=account_data
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert data["ref"] == account_data["ref"]
        assert "created_at" in data
        
        # Verify the timestamp format
        created_at = datetime.fromisoformat(data["created_at"].replace('Z', '+00:00'))
        assert isinstance(created_at, datetime)
    
    def test_create_payment(self):
        """Test creating a new payment."""
        payment_data = {
            "ref": f"test-payment-{int(time.time())}",
            "amount": 250.75,
            "currency": "EUR"
        }
        
        response = requests.post(
            f"{self.BASE_URL}/payments/create",
            json=payment_data
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert data["ref"] == payment_data["ref"]
        assert "created_at" in data
    
    def test_duplicate_account_ref(self):
        """Test that duplicate account refs are rejected."""
        ref = f"duplicate-account-{int(time.time())}"
        account_data = {
            "ref": ref,
            "amount": 500.00,
            "currency": "USD"
        }
        
        # First creation should succeed
        response1 = requests.post(
            f"{self.BASE_URL}/accounts/create",
            json=account_data
        )
        assert response1.status_code == 200
        
        # Second creation with same ref should fail
        response2 = requests.post(
            f"{self.BASE_URL}/accounts/create",
            json=account_data
        )
        assert response2.status_code == 409
        assert "Duplicate ref" in response2.json()["detail"]
    
    def test_duplicate_payment_ref(self):
        """Test that duplicate payment refs are rejected."""
        ref = f"duplicate-payment-{int(time.time())}"
        payment_data = {
            "ref": ref,
            "amount": 100.00,
            "currency": "GBP"
        }
        
        # First creation should succeed
        response1 = requests.post(
            f"{self.BASE_URL}/payments/create",
            json=payment_data
        )
        assert response1.status_code == 200
        
        # Second creation with same ref should fail
        response2 = requests.post(
            f"{self.BASE_URL}/payments/create",
            json=payment_data
        )
        assert response2.status_code == 409
        assert "Duplicate ref" in response2.json()["detail"]
    
    def test_list_accounts(self):
        """Test listing accounts."""
        # Create a test account first
        account_data = {
            "ref": f"list-test-account-{int(time.time())}",
            "amount": 750.25,
            "currency": "USD"
        }
        
        create_response = requests.post(
            f"{self.BASE_URL}/accounts/create",
            json=account_data
        )
        assert create_response.status_code == 200
        created_account = create_response.json()
        
        # List accounts
        response = requests.get(f"{self.BASE_URL}/accounts/items")
        assert response.status_code == 200
        
        accounts = response.json()
        assert isinstance(accounts, list)
        
        # Find our created account in the list
        found_account = None
        for account in accounts:
            if account["ref"] == account_data["ref"]:
                found_account = account
                break
        
        assert found_account is not None
        assert found_account["id"] == created_account["id"]
        assert found_account["ref"] == account_data["ref"]
    
    def test_list_payments(self):
        """Test listing payments."""
        # Create a test payment first
        payment_data = {
            "ref": f"list-test-payment-{int(time.time())}",
            "amount": 333.33,
            "currency": "CAD"
        }
        
        create_response = requests.post(
            f"{self.BASE_URL}/payments/create",
            json=payment_data
        )
        assert create_response.status_code == 200
        created_payment = create_response.json()
        
        # List payments
        response = requests.get(f"{self.BASE_URL}/payments/items")
        assert response.status_code == 200
        
        payments = response.json()
        assert isinstance(payments, list)
        
        # Find our created payment in the list
        found_payment = None
        for payment in payments:
            if payment["ref"] == payment_data["ref"]:
                found_payment = payment
                break
        
        assert found_payment is not None
        assert found_payment["id"] == created_payment["id"]
        assert found_payment["ref"] == payment_data["ref"]
    
    def test_list_with_limit(self):
        """Test listing with custom limit."""
        response = requests.get(f"{self.BASE_URL}/accounts/items?limit=5")
        assert response.status_code == 200
        
        accounts = response.json()
        assert isinstance(accounts, list)
        assert len(accounts) <= 5
    
    def test_invalid_json_payload(self):
        """Test handling of invalid JSON payloads."""
        response = requests.post(
            f"{self.BASE_URL}/accounts/create",
            data="invalid json",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 422  # Unprocessable Entity
    
    def test_missing_required_field(self):
        """Test handling of missing required fields."""
        incomplete_data = {
            "amount": 100.00,
            "currency": "USD"
            # Missing required 'ref' field
        }
        
        response = requests.post(
            f"{self.BASE_URL}/accounts/create",
            json=incomplete_data
        )
        assert response.status_code == 422
    
    def test_default_currency(self):
        """Test that default currency is USD when not specified."""
        account_data = {
            "ref": f"default-currency-{int(time.time())}",
            "amount": 500.00
            # No currency specified
        }
        
        response = requests.post(
            f"{self.BASE_URL}/accounts/create",
            json=account_data
        )
        assert response.status_code == 200
        # Note: The API doesn't return the payload, so we can't verify the default currency
        # This would require checking the database directly or modifying the API
