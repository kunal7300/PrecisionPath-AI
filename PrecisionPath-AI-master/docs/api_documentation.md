# API Documentation - PrecisionPath AI

This document provides detailed information about the REST APIs exposed by PrecisionPath AI's backend and ML services.

## Authentication API

### Login

Authenticates a user and returns a JWT token.

**Endpoint**: `POST /api/v1/auth/token`

**Request Body**:
```json
{
  "username": "user@example.com",
  "password": "userpassword"
}
```

**Response**:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

**Status Codes**:
- `200 OK`: Successful authentication
- `401 Unauthorized`: Invalid credentials

### Verify Token

Verifies a JWT token and returns the user information.

**Endpoint**: `POST /api/v1/auth/verify`

**Headers**:
```
Authorization: Bearer {token}
```

**Response**:
```json
{
  "email": "user@example.com",
  "username": "username",
  "role": "user"
}
```

**Status Codes**:
- `200 OK`: Valid token
- `401 Unauthorized`: Invalid token

## User Management API

### Get Current User

Returns information about the currently authenticated user.

**Endpoint**: `GET /api/v1/users/me`

**Headers**:
```
Authorization: Bearer {token}
```

**Response**:
```json
{
  "email": "user@example.com",
  "username": "username",
  "full_name": "User Name",
  "role": "user",
  "is_active": true,
  "created_at": "2023-01-01T12:00:00Z",
  "updated_at": "2023-01-01T12:00:00Z"
}
```

### Update Current User

Updates information for the currently authenticated user.

**Endpoint**: `PATCH /api/v1/users/me`

**Headers**:
```
Authorization: Bearer {token}
```

**Request Body**:
```json
{
  "full_name": "Updated Name",
  "password": "newpassword"  // Optional
}
```

**Response**: Updated user object

### Get All Users (Admin only)

Returns a list of all users.

**Endpoint**: `GET /api/v1/users/`

**Headers**:
```
Authorization: Bearer {token}
```

**Response**:
```json
[
  {
    "email": "user1@example.com",
    "username": "user1",
    "full_name": "User One",
    "role": "user",
    "is_active": true
  },
  {
    "email": "user2@example.com",
    "username": "user2",
    "full_name": "User Two",
    "role": "admin",
    "is_active": true
  }
]
```

**Status Codes**:
- `200 OK`: Successful
- `403 Forbidden`: Not an admin

### Create User (Admin only)

Creates a new user.

**Endpoint**: `POST /api/v1/users/`

**Headers**:
```
Authorization: Bearer {token}
```

**Request Body**:
```json
{
  "email": "newuser@example.com",
  "username": "newuser",
  "password": "password123",
  "full_name": "New User",
  "role": "user"
}
```

**Response**: Created user object with `201 Created` status

### Delete User (Admin only)

Deletes a user.

**Endpoint**: `DELETE /api/v1/users/{email}`

**Headers**:
```
Authorization: Bearer {token}
```

**Status Codes**:
- `204 No Content`: Successful deletion
- `403 Forbidden`: Not an admin
- `404 Not Found`: User not found

## Scan Management API

### Get User Scans

Returns a list of scans for the current user.

**Endpoint**: `GET /api/v1/scans/`

**Headers**:
```
Authorization: Bearer {token}
```

**Query Parameters**:
- `skip`: Number of results to skip (pagination)
- `limit`: Maximum number of results to return
- `scan_type`: Filter by scan type (optional)
- `status`: Filter by status (optional)

**Response**:
```json
[
  {
    "scan_id": "SCAN001",
    "patient_id": "PAT001",
    "scan_type": "lung",
    "scan_date": "2023-01-15T10:30:00Z",
    "status": "completed",
    "findings_count": 2
  },
  {
    "scan_id": "SCAN002",
    "patient_id": "PAT002",
    "scan_type": "brain",
    "scan_date": "2023-01-20T14:15:00Z",
    "status": "completed",
    "findings_count": 1
  }
]
```

### Get Scan by ID

Returns detailed information about a specific scan.

**Endpoint**: `GET /api/v1/scans/{scan_id}`

**Headers**:
```
Authorization: Bearer {token}
```

**Response**:
```json
{
  "scan_id": "SCAN001",
  "patient_id": "PAT001",
  "scan_type": "lung",
  "scan_date": "2023-01-15T10:30:00Z",
  "status": "completed",
  "file_paths": ["path/to/file1.dcm", "path/to/file2.dcm"],
  "result_path": "path/to/results/report.pdf",
  "findings": [
    {
      "type": "Lung Nodule",
      "description": "Small nodule in right lower lobe",
      "coordinates": [245.5, 132.7],
      "confidence": 85.7,
      "severity": "low"
    },
    {
      "type": "Lung Nodule",
      "description": "Potential nodule in left upper lobe",
      "coordinates": [156.2, 89.4],
      "confidence": 62.3,
      "severity": "low"
    }
  ]
}
```

### Upload Scan

Uploads a new scan for processing.

**Endpoint**: `POST /api/v1/scans/upload`

**Headers**:
```
Authorization: Bearer {token}
Content-Type: multipart/form-data
```

**Form Data**:
- `files`: Array of files to upload
- `patientId`: Patient identifier
- `scanType`: Type of scan ("lung" or "brain")

**Response**:
```json
{
  "scan_id": "SCAN003",
  "status": "processing",
  "message": "Scan upload successful, processing started"
}
```

**Status Codes**:
- `201 Created`: Upload successful
- `400 Bad Request`: Invalid parameters
- `413 Payload Too Large`: Files too large

### Check Scan Status

Checks the processing status of a scan.

**Endpoint**: `GET /api/v1/scans/{scan_id}/status`

**Headers**:
```
Authorization: Bearer {token}
```

**Response**:
```json
{
  "scan_id": "SCAN003",
  "status": "processing",
  "progress": 65,
  "message": "Analyzing scan data"
}
```

### Delete Scan

Deletes a scan and associated data.

**Endpoint**: `DELETE /api/v1/scans/{scan_id}`

**Headers**:
```
Authorization: Bearer {token}
```

**Status Codes**:
- `204 No Content`: Deletion successful
- `404 Not Found`: Scan not found

## ML Service API

### Predict

Processes medical images and returns predictions.

**Endpoint**: `POST /predict`

**Form Data**:
- `files`: Array of files to process
- `scan_type`: Type of scan ("lung" or "brain")
- `scan_id`: Unique identifier for the scan

**Response**:
```json
{
  "scan_id": "SCAN003",
  "findings": [
    {
      "type": "Brain Tumor",
      "description": "Potential glioma detected",
      "coordinates": [128.5, 96.2],
      "confidence": 92.4,
      "severity": "medium"
    }
  ],
  "image_url": "/storage/results/SCAN003/visualization.png",
  "result_path": "/storage/results/SCAN003/report.pdf"
}
```

### List Models

Lists available ML models.

**Endpoint**: `GET /models`

**Response**:
```json
{
  "models": ["lung", "brain"]
}
```

## Error Responses

All API endpoints may return the following error responses:

**400 Bad Request**:
```json
{
  "detail": "Invalid request parameters"
}
```

**401 Unauthorized**:
```json
{
  "detail": "Could not validate credentials"
}
```

**403 Forbidden**:
```json
{
  "detail": "Not enough permissions"
}
```

**404 Not Found**:
```json
{
  "detail": "Resource not found"
}
```

**500 Internal Server Error**:
```json
{
  "detail": "Internal server error"
}
```
