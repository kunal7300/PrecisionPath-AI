# Developer Guide - PrecisionPath AI

This guide provides technical documentation for developers working on the PrecisionPath AI platform.

## Architecture Overview

PrecisionPath AI uses a microservices architecture with three primary components:

1. **Frontend**: React + Tailwind CSS
2. **Backend**: FastAPI + MongoDB
3. **ML Service**: FastAPI + TensorFlow/PyTorch

These services communicate via HTTP/REST APIs and can be deployed independently.

## Frontend Development

### Tech Stack

- React 18+
- Tailwind CSS
- React Router
- Axios for API communication

### Key Directories

```
frontend/
├── src/
│   ├── components/      # React components
│   │   ├── auth/        # Authentication components
│   │   ├── dashboard/   # Dashboard components
│   │   ├── admin/       # Admin components
│   │   └── common/      # Shared UI components
│   ├── hooks/           # Custom React hooks
│   ├── services/        # API services
│   └── utils/           # Utility functions
```

### State Management

The application uses React hooks for state management:
- `useAuth` - Authentication state and functions
- `useApi` - API communication with error handling

### Custom Hooks

#### `useAuth`

```javascript
const { 
  user,                // Current user object
  isAuthenticated,     // Boolean indicating auth state
  login,               // Function to login
  logout,              // Function to logout
  verifyToken          // Function to verify JWT token
} = useAuth();
```

#### `useApi`

```javascript
const {
  get,                 // GET request
  post,                // POST request
  put,                 // PUT request
  del,                 // DELETE request
  upload,              // Upload file(s)
  loading,             // Loading state
  error                // Error state
} = useApi();
```

### Building for Production

```bash
npm run build
```

## Backend Development

### Tech Stack

- FastAPI
- PyMongo (MongoDB driver)
- JWT for authentication
- Pydantic for data validation

### Project Structure

```
backend/
├── app/
│   ├── api/                # API endpoints
│   │   ├── deps.py         # Dependencies (auth, db)
│   │   └── v1/             # v1 API endpoints
│   ├── core/               # Core configuration
│   ├── models/             # Database models
│   ├── schemas/            # Pydantic schemas
│   └── services/           # Business logic services
├── tests/                  # Tests
└── requirements.txt        # Dependencies
```

### API Endpoints

The API is versioned with the following structure:
- `/api/v1/auth/*` - Authentication endpoints
- `/api/v1/users/*` - User management
- `/api/v1/scans/*` - Scan management
- `/api/v1/billing/*` - Billing operations

### Authentication

The system uses JWT tokens for authentication:
- Tokens expire after 30 minutes by default
- Include the token in the `Authorization` header: `Bearer <token>`

### Database Schema

#### Users Collection

```
{
  "email": string,           # Primary key
  "username": string,
  "hashed_password": string,
  "full_name": string,
  "role": string,            # "user" or "admin"
  "is_active": boolean,
  "created_at": datetime,
  "updated_at": datetime
}
```

#### Scans Collection

```
{
  "scan_id": string,         # Primary key
  "user_id": string,         # Reference to user email
  "patient_id": string,
  "scan_type": string,       # "lung" or "brain"
  "scan_date": datetime,
  "status": string,          # "uploading", "processing", "completed", "error"
  "file_paths": array,       # List of uploaded files
  "result_path": string,     # Path to results
  "findings": array,         # List of findings objects
  "created_at": datetime,
  "updated_at": datetime
}
```

### Running Migrations

```bash
python -m app.db.migrations
```

## ML Service Development

### Tech Stack

- FastAPI
- TensorFlow/PyTorch
- OpenCV
- PyDICOM

### Project Structure

```
ml-model/
├── api/                  # API for model inference
├── models/               # Model implementations
├── preprocessing/        # Data preprocessing
├── inference/            # Inference pipelines
├── training/             # Model training code
└── configs/              # Configuration files
```

### ML Models

The platform currently implements two models:
1. **Lung Nodule Detector**: U-Net architecture for lung CT scans
2. **Brain Tumor Detector**: U-Net architecture for brain MRI scans

Both models follow a similar workflow:
1. Preprocessing of medical images
2. Inference using the ML model
3. Postprocessing to extract findings
4. Generation of visualizations

### Inference API

The ML service exposes a REST API:
- `/predict` - Primary endpoint for predictions
- `/models` - List available models

### Training Models

Training scripts are provided for both models:

```bash
python train.py --model lung_nodule --config configs/lung_nodule_config.json
python train.py --model brain_tumor --config configs/brain_tumor_config.json
```

## Integration and Testing

### Integration Testing

The repository includes integration tests for verifying the interaction between components.

### End-to-End Testing

End-to-end tests simulate real user workflows using Cypress.

### Running Tests

```bash
# Backend tests
cd backend
pytest

# ML model tests
cd ml-model
pytest
```

## Deployment

### Docker Deployment

The repository includes Docker configurations for all services:

```bash
docker-compose up -d
```

### Scaling Considerations

- Frontend: Can be scaled horizontally behind a load balancer
- Backend: Can be scaled horizontally with a shared database
- ML Service: Can be scaled with specialized hardware (GPUs)

### Monitoring

Integrate with monitoring solutions:
- Prometheus for metrics
- Grafana for visualization
- Sentry for error tracking
