import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status


@pytest.fixture
def api_client():
    """Fixture to provide an API client for testing."""
    return APIClient()


class TestHealthEndpoint:
    """
    Integration test for the health endpoint using pytest.

    This test verifies that the health endpoint is accessible and returns
    the expected response format and status code.
    """

    def test_health_endpoint_returns_200(self, api_client):
        """Test that the health endpoint returns HTTP 200 OK."""
        response = api_client.get("/api/experimental/health/")
        assert response.status_code == status.HTTP_200_OK

    def test_health_endpoint_response_structure(self, api_client):
        """Test that the health endpoint returns the expected JSON structure."""
        response = api_client.get("/api/experimental/health/")

        # Check that response is JSON
        assert response["Content-Type"] == "application/json"

        # Check response data structure
        data = response.json()
        assert "message" in data
        assert isinstance(data["message"], str)

        # Check that message contains expected content
        assert "MS is up and running" in data["message"]

    def test_health_endpoint_with_reverse_url(self, api_client):
        """Test health endpoint using Django's reverse URL lookup."""
        url = reverse("health")
        response = api_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "message" in data
