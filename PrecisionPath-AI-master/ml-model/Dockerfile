# Dockerfile for ML model service
# Build stage
FROM python:3.9-slim AS builder

# Set working directory
WORKDIR /app

# Install system dependencies for building packages
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better layer caching
COPY requirements.txt .

# Install Python dependencies into a virtual environment
RUN python -m venv /venv
ENV PATH="/venv/bin:$PATH"
RUN pip install --no-cache-dir --timeout 1000 --upgrade pip wheel setuptools

# Configure pip to be more resilient to network issues
RUN pip config set global.timeout 1000 \
    && pip config set global.retries 10 \
    && pip config set global.trusted-host pypi.org \
    && pip config set global.trusted-host files.pythonhosted.org

# Install dependencies with retry mechanism
RUN pip install --no-cache-dir -r requirements.txt || \
    pip install --no-cache-dir --retries 5 --timeout 1000 -r requirements.txt || \
    pip install --no-cache-dir --retries 10 --timeout 1500 -r requirements.txt

# Final stage
FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Install system dependencies for OpenCV
RUN apt-get update && apt-get install -y \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgl1-mesa-glx \
    && rm -rf /var/lib/apt/lists/*

# Copy the virtual environment from the builder stage
COPY --from=builder /venv /venv
ENV PATH="/venv/bin:$PATH"

# Copy the model code
COPY . .

# Create directories for temporary files and results
RUN mkdir -p temp storage/results

# Expose the port
EXPOSE 8001

# Run the API server
CMD ["python", "-m", "uvicorn", "api.ml_api:app", "--host", "0.0.0.0", "--port", "8001"]
