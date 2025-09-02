"""
Performance tests for the banking application.
Tests response times and concurrent request handling.
"""
import pytest
import requests
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import statistics


class TestPerformance:
    """Performance tests for the banking application."""
    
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
    
    def test_health_check_response_time(self):
        """Test that health checks respond quickly."""
        start_time = time.time()
        response = requests.get(f"{self.BASE_URL}/accounts/healthz")
        end_time = time.time()
        
        assert response.status_code == 200
        response_time = end_time - start_time
        assert response_time < 0.5  # Should respond within 500ms
    
    def test_create_account_response_time(self):
        """Test account creation response time."""
        account_data = {
            "ref": f"perf-test-account-{int(time.time() * 1000)}",
            "amount": 1000.00,
            "currency": "USD"
        }
        
        start_time = time.time()
        response = requests.post(f"{self.BASE_URL}/accounts/create", json=account_data)
        end_time = time.time()
        
        assert response.status_code == 200
        response_time = end_time - start_time
        assert response_time < 2.0  # Should respond within 2 seconds
    
    def test_list_items_response_time(self):
        """Test list items response time."""
        start_time = time.time()
        response = requests.get(f"{self.BASE_URL}/accounts/items")
        end_time = time.time()
        
        assert response.status_code == 200
        response_time = end_time - start_time
        assert response_time < 1.0  # Should respond within 1 second
    
    def test_concurrent_health_checks(self):
        """Test concurrent health check requests."""
        def make_health_request():
            response = requests.get(f"{self.BASE_URL}/accounts/healthz")
            return response.status_code == 200, time.time()
        
        num_requests = 20
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(make_health_request) for _ in range(num_requests)]
            results = [future.result() for future in as_completed(futures)]
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # All requests should succeed
        success_count = sum(1 for success, _ in results if success)
        assert success_count == num_requests
        
        # Total time should be reasonable for concurrent requests
        assert total_time < 5.0  # Should complete within 5 seconds
    
    def test_concurrent_account_creation(self):
        """Test concurrent account creation requests."""
        def create_account(index):
            account_data = {
                "ref": f"concurrent-account-{index}-{int(time.time() * 1000)}",
                "amount": 100.00 + index,
                "currency": "USD"
            }
            start = time.time()
            response = requests.post(f"{self.BASE_URL}/accounts/create", json=account_data)
            end = time.time()
            return response.status_code == 200, end - start
        
        num_requests = 10
        
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(create_account, i) for i in range(num_requests)]
            results = [future.result() for future in as_completed(futures)]
        
        # All requests should succeed
        success_count = sum(1 for success, _ in results if success)
        assert success_count == num_requests
        
        # Check individual response times
        response_times = [duration for _, duration in results]
        avg_response_time = statistics.mean(response_times)
        max_response_time = max(response_times)
        
        assert avg_response_time < 3.0  # Average should be under 3 seconds
        assert max_response_time < 5.0  # Max should be under 5 seconds
    
    def test_mixed_workload_performance(self):
        """Test performance under mixed read/write workload."""
        def create_account():
            account_data = {
                "ref": f"mixed-account-{threading.current_thread().ident}-{int(time.time() * 1000)}",
                "amount": 500.00,
                "currency": "USD"
            }
            response = requests.post(f"{self.BASE_URL}/accounts/create", json=account_data)
            return response.status_code == 200
        
        def list_accounts():
            response = requests.get(f"{self.BASE_URL}/accounts/items?limit=10")
            return response.status_code == 200
        
        def health_check():
            response = requests.get(f"{self.BASE_URL}/accounts/healthz")
            return response.status_code == 200
        
        # Mix of operations: 40% reads, 40% health checks, 20% writes
        operations = (
            [list_accounts] * 4 +
            [health_check] * 4 +
            [create_account] * 2
        )
        
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=8) as executor:
            futures = [executor.submit(op) for op in operations]
            results = [future.result() for future in as_completed(futures)]
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # All operations should succeed
        success_count = sum(1 for success in results if success)
        assert success_count == len(operations)
        
        # Should complete within reasonable time
        assert total_time < 10.0
    
    def test_large_list_performance(self):
        """Test performance when listing many items."""
        # First create several accounts to ensure we have data
        for i in range(5):
            account_data = {
                "ref": f"large-list-account-{i}-{int(time.time() * 1000)}",
                "amount": 100.00 + i,
                "currency": "USD"
            }
            requests.post(f"{self.BASE_URL}/accounts/create", json=account_data)
        
        # Test listing with different limits
        limits = [10, 25, 50]
        
        for limit in limits:
            start_time = time.time()
            response = requests.get(f"{self.BASE_URL}/accounts/items?limit={limit}")
            end_time = time.time()
            
            assert response.status_code == 200
            response_time = end_time - start_time
            
            # Response time should scale reasonably with limit
            expected_max_time = 0.5 + (limit * 0.01)  # Base time + linear scaling
            assert response_time < expected_max_time
            
            # Verify we don't get more items than requested
            items = response.json()
            assert len(items) <= limit
    
    def test_error_handling_performance(self):
        """Test that error responses are also fast."""
        # Test duplicate ref error
        ref = f"error-test-{int(time.time() * 1000)}"
        account_data = {
            "ref": ref,
            "amount": 100.00,
            "currency": "USD"
        }
        
        # Create first account
        response1 = requests.post(f"{self.BASE_URL}/accounts/create", json=account_data)
        assert response1.status_code == 200
        
        # Try to create duplicate - should be fast error
        start_time = time.time()
        response2 = requests.post(f"{self.BASE_URL}/accounts/create", json=account_data)
        end_time = time.time()
        
        assert response2.status_code == 409
        error_response_time = end_time - start_time
        assert error_response_time < 1.0  # Error should be fast
        
        # Test validation error
        start_time = time.time()
        response3 = requests.post(f"{self.BASE_URL}/accounts/create", json={
            "amount": 100.00,
            "currency": "USD"
            # Missing required 'ref' field
        })
        end_time = time.time()
        
        assert response3.status_code == 422
        validation_error_time = end_time - start_time
        assert validation_error_time < 0.5  # Validation errors should be very fast
