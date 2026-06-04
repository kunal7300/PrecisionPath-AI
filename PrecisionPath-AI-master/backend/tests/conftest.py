import sys
import os
import pytest
from fastapi.testclient import TestClient
from mongomock import MongoClient
from datetime import datetime, timedelta

# Add the app directory to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Import the app and dependencies after path setup
from app.main import app
from app.core.config import settings
from app.core.security import create_access_token

# Override the MongoDB connection
@pytest.fixture(scope="session", autouse=True)
def mock_db_connection(monkeypatch):
    """Replace the MongoDB connection with a mock for testing"""
    mongo_client = MongoClient()
    db = mongo_client[settings.MONGO_DB]
    
    # Create test data
    _setup_test_data(db)
    
    # Mock the get_db dependency
    def mock_get_db():
        return db
    
    from app.api.deps import get_db
    monkeypatch.setattr(get_db, "__wrapped__", mock_get_db)
    
    yield db
    
    # Clean up
    mongo_client.close()

def _setup_test_data(db):
    """Set up initial test data in the mock database"""
    # Add a test admin user
    db.users.insert_one({
        "email": "admin@example.com",
        "username": "admin",
        "hashed_password": "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW",  # "password"
        "full_name": "Test Admin",
        "role": "admin",
        "is_active": True,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    })
    
    # Add a test normal user
    db.users.insert_one({
        "email": "user@example.com",
        "username": "user",
        "hashed_password": "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW",  # "password"
        "full_name": "Test User",
        "role": "user",
        "is_active": True,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    })
    
    # Add some test scans
    db.scans.insert_many([
        {
            "user_id": "user@example.com",
            "patient_id": "PAT001",
            "scan_id": "SCAN001",
            "scan_type": "lung",
            "scan_date": datetime.utcnow(),
            "status": "completed",
            "file_paths": ["path/to/file1.dcm", "path/to/file2.dcm"],
            "result_path": "path/to/results/report.pdf",
            "findings": [
                {
                    "type": "Lung Nodule",
                    "description": "Small nodule in right lobe",
                    "confidence": 0.87,
                    "severity": "low"
                }
            ]
        },
        {
            "user_id": "user@example.com",
            "patient_id": "PAT002",
            "scan_id": "SCAN002",
            "scan_type": "brain",
            "scan_date": datetime.utcnow() - timedelta(days=2),
            "status": "completed",
            "file_paths": ["path/to/brain1.dcm", "path/to/brain2.dcm"],
            "result_path": "path/to/results/brain_report.pdf",
            "findings": [
                {
                    "type": "Brain Tumor",
                    "description": "Potential mass in frontal lobe",
                    "confidence": 0.92,
                    "severity": "medium"
                }
            ]
        }
    ])

@pytest.fixture
def client():
    """Create a test client for the FastAPI app"""
    with TestClient(app) as client:
        yield client

@pytest.fixture
def admin_token():
    """Get an admin authentication token"""
    access_token = create_access_token(
        data={"sub": "admin@example.com", "role": "admin"}
    )
    return access_token

@pytest.fixture
def user_token():
    """Get a user authentication token"""
    access_token = create_access_token(
        data={"sub": "user@example.com", "role": "user"}
    )
    return access_token

@pytest.fixture
def admin_headers(admin_token):
    """Get headers for admin authentication"""
    return {"Authorization": f"Bearer {admin_token}"}

@pytest.fixture
def user_headers(user_token):
    """Get headers for user authentication"""
    return {"Authorization": f"Bearer {user_token}"}
