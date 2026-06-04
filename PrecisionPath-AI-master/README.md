# PrecisionPath AI - Medical Imaging Analysis Platform

PrecisionPath AI is a comprehensive medical imaging analysis platform that leverages artificial intelligence to assist healthcare professionals in detecting and analyzing anomalies in medical scans. The system currently supports lung nodule detection in CT scans and brain tumor detection in MRI scans.

## Overview

PrecisionPath AI consists of three main components:

1. **Frontend**: A React-based user interface with Tailwind CSS for styling
2. **Backend**: A FastAPI-based service for handling user authentication, scan management, and business logic
3. **ML Service**: A dedicated service for running machine learning models on medical scans

## Features

- **Secure Authentication**: JWT-based authentication system for secure access
- **Medical Scan Upload**: Support for various medical imaging formats (DICOM, NIfTI, etc.)
- **AI-Powered Analysis**: Advanced deep learning models for detecting:
  - Lung nodules in CT scans
  - Brain tumors in MRI scans
- **Advanced Visualization**: Interactive 2D, multi-slice, and 3D visualization of medical images with AI findings overlay
  - Real-time image enhancement with histogram equalization
  - Adjustable windowing for optimal tissue visibility
  - Interactive pan, zoom, and rotate capabilities
  - Detailed findings highlighting with severity indicators
  - Multi-slice navigation for volumetric data
  - 3D rendering of volumetric scans
- **Scan History**: Tracking of past scans with ability to review findings
- **PDF Report Generation**: Automated creation of detailed reports for medical records
- **User Management**: Administrative capabilities for managing users and roles
- **Billing System**: Infrastructure for handling service usage and billing
- **Storage Abstraction**: Unified storage interface supporting:
  - Local filesystem
  - Amazon S3
  - Azure Blob Storage
- **Database Backup & Recovery**: Comprehensive backup system with:
  - Automated daily backups
  - Multiple storage locations (local and cloud)
  - Point-in-time recovery options
  - Configurable retention policies
- **Data Retention Policies**: Automated enforcement of data lifecycle rules:
  - Category-specific retention periods compliant with medical regulations
  - Organization-customizable policies
  - Automated data archiving and pruning
  - GDPR and HIPAA compliant data handling

## Architecture

The system follows a microservices architecture with clearly defined responsibilities:

```
Frontend (React + Tailwind CSS)
    |
    | HTTP/REST
    v
Backend (FastAPI + MongoDB)
    |
    | HTTP/REST
    v
ML Service (FastAPI + TensorFlow)
```

### Directory Structure

```
├── frontend/               # React-based user interface
│   ├── src/
│   │   ├── components/     # UI components
│   │   ├── hooks/          # Custom React hooks
│   │   ├── services/       # API services
│   │   └── utils/          # Utility functions
│   ├── public/
│   └── package.json
│
├── backend/                # FastAPI backend service
│   ├── app/
│   │   ├── api/            # API endpoints
│   │   ├── core/           # Core configurations
│   │   ├── models/         # Data models
│   │   ├── schemas/        # Pydantic schemas
│   │   └── services/       # Business logic services
│   ├── tests/              # Backend tests
│   └── requirements.txt
│
├── ml-model/               # Machine learning model service
│   ├── api/                # ML API for inference
│   ├── models/             # Model implementations
│   ├── preprocessing/      # Data preprocessing utilities
│   ├── inference/          # Inference pipelines
│   ├── training/           # Model training code
│   ├── configs/            # Configuration files
│   ├── tests/              # ML model tests
│   └── requirements.txt
│
└── docker-compose.yml      # Docker configuration for all services
```

## Getting Started

### Prerequisites

- Docker and Docker Compose
- Node.js 16+ (for local frontend development)
- Python 3.8+ (for local backend/ML development)

### Installation

1. Clone the repository
   ```bash
   git clone https://github.com/yourusername/precisionpath-ai.git
   cd precisionpath-ai
   ```

2. Start all services using Docker Compose
   ```bash
   docker-compose up -d
   ```

3. Access the application
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - ML API: http://localhost:8001

### Local Development

#### Frontend

```bash
cd frontend
npm install
npm start
```

#### Backend

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### ML Service

```bash
cd ml-model
pip install -r requirements.txt
python -m api.ml_api
```

## Training ML Models

The platform includes training scripts for the ML models:

```bash
cd ml-model
python train.py --model lung_nodule --config configs/lung_nodule_config.json
python train.py --model brain_tumor --config configs/brain_tumor_config.json
```

## Testing

Each component has its own testing framework:

```bash
# Backend tests
cd backend
pytest

# ML model tests
cd ml-model
pytest
```

## Deployment

For production deployment, update the configurations in:
- `backend/app/core/config.py`
- Docker environment variables in `docker-compose.yml`

Ensure you set proper security measures:
- Change the JWT secret key
- Set secure database credentials
- Configure proper CORS settings

## Database Backup and Disaster Recovery

PrecisionPath AI features a comprehensive backup and disaster recovery system that ensures data integrity and availability:

### Backup Features

- **Automated Daily Backups**: Scheduled daily full backups and periodic incremental backups
- **Multiple Storage Locations**: Store backups on both local filesystem and cloud storage
- **Retention Policies**: Configurable retention periods for backups:
  - Daily backups for 7 days
  - Weekly backups for 30 days
  - Monthly backups for 365 days
- **On-Demand Backups**: API and CLI interfaces for manual backup creation

### Disaster Recovery

- **Multiple Recovery Options**: Restore from local or cloud storage
- **Point-in-Time Recovery**: Choose specific backup points for restoration
- **Emergency Recovery Documentation**: Detailed procedures for various failure scenarios
- **Regular Testing**: Automated testing of backup integrity and restore procedures

For more information, see the [Database Backup and Recovery Documentation](docs/database_backup_recovery.md).

## Data Retention Policies

PrecisionPath AI implements a sophisticated data retention system that manages data lifecycle according to regulatory requirements:

### Data Retention Features

- **Category-Specific Policies**: Different retention periods based on data types:
  - Medical scan images: 7 years (HIPAA compliant)
  - Reports: 7 years
  - Analysis results: 7 years
  - User data: 5 years after inactivity
  - System logs: 3 years
- **Customizable Policies**: Organizations can customize retention periods within compliance bounds
- **Automated Enforcement**: Daily checking and enforcement of retention policies
- **Compliance Support**: Built-in support for HIPAA, GDPR, and other regulatory requirements

For more information, see the [Data Retention Policy Documentation](docs/data_retention_policy.md).



## Acknowledgments

- [FastAPI](https://fastapi.tiangolo.com/)
- [React](https://reactjs.org/)
- [Tailwind CSS](https://tailwindcss.com/)
- [TensorFlow](https://www.tensorflow.org/)
- [MongoDB](https://www.mongodb.com/)
