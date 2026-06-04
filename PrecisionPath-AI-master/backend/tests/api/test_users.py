import pytest
from fastapi.testclient import TestClient

def test_read_users_admin(client, admin_headers):
    """Test that admin can read all users"""
    response = client.get("/api/v1/users/", headers=admin_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert len(data) >= 2  # At least the admin and regular user
    
    # Check that both test users are in the response
    emails = [user["email"] for user in data]
    assert "admin@example.com" in emails
    assert "user@example.com" in emails

def test_read_users_regular_user(client, user_headers):
    """Test that regular user cannot read all users"""
    response = client.get("/api/v1/users/", headers=user_headers)
    assert response.status_code == 403

def test_read_user_me(client, user_headers):
    """Test reading current user info"""
    response = client.get("/api/v1/users/me", headers=user_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["email"] == "user@example.com"
    assert data["username"] == "user"
    assert data["role"] == "user"

def test_update_user_me(client, user_headers):
    """Test updating current user info"""
    response = client.patch(
        "/api/v1/users/me",
        headers=user_headers,
        json={"full_name": "Updated User Name"}
    )
    assert response.status_code == 200
    
    data = response.json()
    assert data["full_name"] == "Updated User Name"
    
    # Verify the update was persisted
    response = client.get("/api/v1/users/me", headers=user_headers)
    assert response.status_code == 200
    assert response.json()["full_name"] == "Updated User Name"

def test_create_user_admin(client, admin_headers):
    """Test that admin can create a new user"""
    new_user = {
        "email": "newuser@example.com",
        "username": "newuser",
        "password": "password123",
        "full_name": "New Test User",
        "role": "user"
    }
    
    response = client.post(
        "/api/v1/users/",
        headers=admin_headers,
        json=new_user
    )
    assert response.status_code == 201
    
    data = response.json()
    assert data["email"] == new_user["email"]
    assert data["username"] == new_user["username"]
    assert "password" not in data  # Password should not be returned
    
    # Try to login with the new user credentials
    response = client.post(
        "/api/v1/auth/token",
        data={"username": new_user["email"], "password": new_user["password"]}
    )
    assert response.status_code == 200

def test_create_user_regular_user(client, user_headers):
    """Test that regular user cannot create a new user"""
    new_user = {
        "email": "anotheruser@example.com",
        "username": "anotheruser",
        "password": "password123",
        "full_name": "Another Test User",
        "role": "user"
    }
    
    response = client.post(
        "/api/v1/users/",
        headers=user_headers,
        json=new_user
    )
    assert response.status_code == 403

def test_delete_user_admin(client, admin_headers):
    """Test that admin can delete a user"""
    # First, get the user ID for "newuser@example.com"
    response = client.get("/api/v1/users/", headers=admin_headers)
    assert response.status_code == 200
    
    users = response.json()
    user_to_delete = next((u for u in users if u["email"] == "newuser@example.com"), None)
    assert user_to_delete is not None
    
    # Delete the user
    response = client.delete(
        f"/api/v1/users/{user_to_delete['email']}",
        headers=admin_headers
    )
    assert response.status_code == 204
    
    # Verify the user is gone
    response = client.get("/api/v1/users/", headers=admin_headers)
    assert response.status_code == 200
    
    users = response.json()
    deleted_user = next((u for u in users if u["email"] == "newuser@example.com"), None)
    assert deleted_user is None
