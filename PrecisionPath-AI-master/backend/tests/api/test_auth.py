import pytest
from fastapi.testclient import TestClient
from jose import jwt

from app.core.config import settings

def test_login_successful(client):
    """Test successful login"""
    response = client.post(
        "/api/v1/auth/token",
        data={"username": "user@example.com", "password": "password"}
    )
    assert response.status_code == 200
    
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    
    # Verify token contents
    token = data["access_token"]
    payload = jwt.decode(
        token,
        settings.SECRET_KEY,
        algorithms=[settings.ALGORITHM]
    )
    assert payload["sub"] == "user@example.com"
    assert payload["role"] == "user"

def test_login_failed(client):
    """Test login with invalid credentials"""
    response = client.post(
        "/api/v1/auth/token",
        data={"username": "user@example.com", "password": "wrongpassword"}
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"

def test_verify_token(client, user_token):
    """Test token verification"""
    response = client.post(
        "/api/v1/auth/verify",
        headers={"Authorization": f"Bearer {user_token}"}
    )
    assert response.status_code == 200
    
    data = response.json()
    assert data["email"] == "user@example.com"
    assert data["role"] == "user"

def test_verify_token_invalid(client):
    """Test token verification with invalid token"""
    response = client.post(
        "/api/v1/auth/verify",
        headers={"Authorization": "Bearer invalidtoken"}
    )
    assert response.status_code == 401
