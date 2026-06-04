# PowerShell script for resilient Docker builds
# Helper script to build Docker images with network resilience

Write-Host "Starting resilient build process for PrecisionPath AI..." -ForegroundColor Green

# Try with normal requirements first
Write-Host "Attempt 1: Building with standard requirements" -ForegroundColor Cyan
docker-compose build ml-model

# If first attempt fails, try with minimal requirements
if ($LASTEXITCODE -ne 0) {
    Write-Host "Standard build failed, trying with minimal dependencies..." -ForegroundColor Yellow
    Copy-Item -Path "ml-model/requirements.minimal.txt" -Destination "ml-model/requirements.txt" -Force
    docker-compose build ml-model
}

# If second attempt fails, try with direct package installation
if ($LASTEXITCODE -ne 0) {
    Write-Host "Minimal build failed, trying with direct installation strategy..." -ForegroundColor Yellow
    
    # Create a custom Dockerfile.direct
    @"
# Direct installation Dockerfile
FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgl1-mesa-glx \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install core Python packages one by one
RUN pip install --no-cache-dir --retries 10 --timeout 1000 fastapi==0.68.0
RUN pip install --no-cache-dir --retries 10 --timeout 1000 uvicorn==0.15.0
RUN pip install --no-cache-dir --retries 10 --timeout 1000 numpy==1.21.2
RUN pip install --no-cache-dir --retries 10 --timeout 1000 python-multipart==0.0.5
RUN pip install --no-cache-dir --retries 10 --timeout 1000 aiofiles==0.7.0

# Copy the model code
COPY . .

# Create directories for temporary files and results
RUN mkdir -p temp storage/results

# Expose the port
EXPOSE 8001

# Run the API server with development mode that doesn't require TensorFlow
CMD ["python", "-m", "uvicorn", "api.ml_api:app", "--host", "0.0.0.0", "--port", "8001", "--debug"]
"@ | Out-File -FilePath "ml-model/Dockerfile.direct" -Encoding utf8
    
    # Create a direct docker-compose file
    @"
# Direct Docker Compose configuration
version: '3.8'

services:
  # ML model service with direct Dockerfile
  ml-model:
    build:
      context: ./ml-model
      dockerfile: Dockerfile.direct
    ports:
      - "8001:8001"
    volumes:
      - ./ml-model:/app
      - ml_data:/app/storage
    environment:
      - PYTHONUNBUFFERED=1
      - ML_DEVELOPMENT_MODE=1

volumes:
  ml_data:
"@ | Out-File -FilePath "docker-compose.direct.yml" -Encoding utf8
    
    # Build with the direct Dockerfile
    docker-compose -f docker-compose.direct.yml build ml-model
}

Write-Host "Build process completed." -ForegroundColor Green
