import jwt
import pytest
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient

from app.config import settings

@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    """
    Verify healthcheck endpoint.
    """
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "service": "telemetry-stream-api"}

@pytest.mark.asyncio
async def test_telemetry_ingestion_success_with_api_key(client: AsyncClient):
    """
    Test successful telemetry ingestion using X-API-Key header authentication.
    """
    headers = {"X-API-Key": settings.API_KEY}
    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service_name": "payment-service",
        "log_level": "INFO",
        "message": "Payment processed successfully.",
        "metadata": {
            "transaction_id": "tx_998811",
            "amount": 150.50,
            "currency": "USD"
        }
    }

    response = await client.post("/api/v1/telemetry", json=payload, headers=headers)
    assert response.status_code == 201
    
    data = response.json()
    assert "id" in data
    assert data["service_name"] == "payment-service"
    assert data["log_level"] == "INFO"
    assert data["message"] == "Payment processed successfully."
    assert data["metadata_dict"]["transaction_id"] == "tx_998811"
    assert data["metadata_dict"]["amount"] == 150.50

@pytest.mark.asyncio
async def test_telemetry_ingestion_success_with_jwt(client: AsyncClient):
    """
    Test successful telemetry ingestion using JWT Bearer authentication.
    """
    # Create valid mock JWT token
    token_payload = {
        "sub": "auth-service",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=10)
    }
    jwt_token = jwt.encode(token_payload, settings.JWT_SECRET, algorithm="HS256")
    
    headers = {"Authorization": f"Bearer {jwt_token}"}
    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service_name": "auth-service",
        "log_level": "WARNING",
        "message": "Failed login attempt from IP 192.168.1.1",
        "metadata": {"attempt_count": 3}
    }

    response = await client.post("/api/v1/telemetry", json=payload, headers=headers)
    assert response.status_code == 201
    assert response.json()["service_name"] == "auth-service"

@pytest.mark.asyncio
async def test_telemetry_ingestion_failure_missing_auth(client: AsyncClient):
    """
    Test that request fails with 401 when no auth header is provided.
    """
    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service_name": "payment-service",
        "log_level": "INFO",
        "message": "No auth test"
    }

    response = await client.post("/api/v1/telemetry", json=payload)
    assert response.status_code == 401
    assert "detail" in response.json()
    assert "Missing" in response.json()["detail"]

@pytest.mark.asyncio
async def test_telemetry_ingestion_failure_invalid_api_key(client: AsyncClient):
    """
    Test that request fails with 401 when an incorrect API key is provided.
    """
    headers = {"X-API-Key": "completely-wrong-key"}
    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service_name": "payment-service",
        "log_level": "INFO",
        "message": "Wrong key test"
    }

    response = await client.post("/api/v1/telemetry", json=payload, headers=headers)
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or unauthorized API key"

@pytest.mark.asyncio
async def test_telemetry_ingestion_failure_invalid_jwt(client: AsyncClient):
    """
    Test that request fails with 401 when a malformed or expired JWT token is provided.
    """
    headers = {"Authorization": "Bearer malformed-token-here"}
    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service_name": "payment-service",
        "log_level": "INFO",
        "message": "Wrong jwt test"
    }

    response = await client.post("/api/v1/telemetry", json=payload, headers=headers)
    assert response.status_code == 401
    assert response.json()["detail"] == "Malformed or invalid JWT token"

@pytest.mark.asyncio
async def test_telemetry_ingestion_failure_invalid_payload(client: AsyncClient):
    """
    Test that Pydantic rejects malformed telemetry JSON schemas.
    """
    headers = {"X-API-Key": settings.API_KEY}

    # Case 1: Missing service_name
    bad_payload_1 = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "log_level": "INFO",
        "message": "Missing service_name test"
    }
    response = await client.post("/api/v1/telemetry", json=bad_payload_1, headers=headers)
    assert response.status_code == 422

    # Case 2: Invalid Log level
    bad_payload_2 = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service_name": "test-service",
        "log_level": "SUPER_WARNING", # Invalid Enum value
        "message": "Invalid level test"
    }
    response = await client.post("/api/v1/telemetry", json=bad_payload_2, headers=headers)
    assert response.status_code == 422

    # Case 3: Invalid timestamp format
    bad_payload_3 = {
        "timestamp": "not-a-timestamp",
        "service_name": "test-service",
        "log_level": "INFO",
        "message": "Invalid timestamp test"
    }
    response = await client.post("/api/v1/telemetry", json=bad_payload_3, headers=headers)
    assert response.status_code == 422

@pytest.mark.asyncio
async def test_telemetry_ingestion_sanitization(client: AsyncClient):
    """
    Verify that incoming HTML/JS strings are successfully escaped.
    """
    headers = {"X-API-Key": settings.API_KEY}
    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service_name": "<script>alert('xss_service')</script>",
        "log_level": "ERROR",
        "message": "Failed: <a href='javascript:void(0)'>Click here</a>",
        "metadata": {
            "nested_injection": "<img src=x onerror=alert(1)>",
            "number_value": 42
        }
    }

    response = await client.post("/api/v1/telemetry", json=payload, headers=headers)
    assert response.status_code == 201

    data = response.json()
    # Confirm strings are properly escaped
    assert "<script>" not in data["service_name"]
    assert "javascript:" not in data["message"]
    assert "<img" not in data["metadata_dict"]["nested_injection"]
    # Check specific escaped representations
    assert "&lt;script&gt;" in data["service_name"]
    assert "&lt;a" in data["message"]
    assert "&lt;img" in data["metadata_dict"]["nested_injection"]
    # Confirm non-strings remain unchanged
    assert data["metadata_dict"]["number_value"] == 42
