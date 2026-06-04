import pytest
import io
from fastapi.testclient import TestClient

def test_get_user_scans(client, user_headers):
    """Test getting scans for current user"""
    response = client.get("/api/v1/scans/", headers=user_headers)
    assert response.status_code == 200
    
    scans = response.json()
    assert len(scans) >= 2  # At least the two test scans
    
    # Verify scan info is correct
    scan_ids = [scan["scan_id"] for scan in scans]
    assert "SCAN001" in scan_ids
    assert "SCAN002" in scan_ids

def test_get_scan_by_id(client, user_headers):
    """Test getting a specific scan by ID"""
    response = client.get("/api/v1/scans/SCAN001", headers=user_headers)
    assert response.status_code == 200
    
    scan = response.json()
    assert scan["scan_id"] == "SCAN001"
    assert scan["patient_id"] == "PAT001"
    assert scan["scan_type"] == "lung"
    assert scan["status"] == "completed"
    assert len(scan["findings"]) == 1
    
    finding = scan["findings"][0]
    assert finding["type"] == "Lung Nodule"
    assert finding["severity"] == "low"

def test_get_scan_unauthorized(client, admin_headers):
    """Test access to a scan by someone who is not the owner"""
    # Admin trying to access a user's scan directly
    response = client.get("/api/v1/scans/SCAN001", headers=admin_headers)
    assert response.status_code == 403

def test_upload_scan_mock(client, user_headers, monkeypatch):
    """Test scan upload endpoint with mocked services"""
    
    # Mock the storage service
    async def mock_store_scan_files(files, scan_id):
        return [f"path/to/{scan_id}/{file.filename}" for file in files]
    
    # Mock the ML service
    async def mock_process_scan(file_paths, scan_type, scan_id):
        return {
            "findings": [
                {
                    "type": "Lung Nodule",
                    "description": "Small nodule detected",
                    "confidence": 0.85,
                    "severity": "low"
                }
            ],
            "visualization_path": f"path/to/results/{scan_id}/visualization.png",
            "report_path": f"path/to/results/{scan_id}/report.pdf"
        }
    
    from app.services import storage_service, ml_service
    monkeypatch.setattr(storage_service, "store_scan_files", mock_store_scan_files)
    monkeypatch.setattr(ml_service, "process_scan", mock_process_scan)
    
    # Create test file
    test_file = io.BytesIO(b"test file content")
    test_file.name = "test.dcm"
    
    # Send upload request
    response = client.post(
        "/api/v1/scans/upload",
        headers=user_headers,
        files={"files": ("test.dcm", test_file, "application/dicom")},
        data={"patientId": "PAT003", "scanType": "lung"}
    )
    
    assert response.status_code == 201
    
    result = response.json()
    assert "scan_id" in result
    assert result["status"] == "processing"
    
    # Get the uploaded scan to verify
    scan_id = result["scan_id"]
    response = client.get(f"/api/v1/scans/{scan_id}", headers=user_headers)
    
    assert response.status_code == 200
    scan = response.json()
    assert scan["patient_id"] == "PAT003"
    assert scan["scan_type"] == "lung"
