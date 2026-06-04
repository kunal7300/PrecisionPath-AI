#!/bin/bash
# Helper script to build Docker images with network resilience

echo "Starting resilient build process for PrecisionPath AI..."

# Try with normal requirements first
echo "Attempt 1: Building with standard requirements"
docker-compose build ml-model

# If first attempt fails, try with minimal requirements
if [ $? -ne 0 ]; then
    echo "Standard build failed, trying with minimal dependencies..."
    cp ml-model/requirements.minimal.txt ml-model/requirements.txt
    docker-compose build ml-model
fi

# If second attempt fails, try with direct package installation
if [ $? -ne 0 ]; then
    echo "Minimal build failed, trying with direct installation strategy..."
    
    # Create a custom Dockerfile.direct
    cat > ml-model/Dockerfile.direct << EOF
# Direct installation Dockerfile
FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \\
    libglib2.0-0 \\
    libsm6 \\
    libxext6 \\
    libxrender-dev \\
    libgl1-mesa-glx \\
    build-essential \\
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
EOF
    
    # Build with the direct Dockerfile
    docker-compose -f docker-compose.direct.yml build ml-model
fi

echo "Build process completed."
